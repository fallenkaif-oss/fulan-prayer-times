"""Offline astronomical prayer-time estimation for Fulan."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from math import asin, atan, atan2, cos, degrees, isfinite, radians, sin, tan
from zoneinfo import ZoneInfo

__version__ = "0.1.0"
UTC = timezone.utc

@dataclass(frozen=True)
class Method:
    """Twilight depression angles in degrees; Asr shadow factor is 1 or 2."""
    fajr_angle: float = 18.0
    isha_angle: float = 17.0
    asr_factor: int = 1

    def __post_init__(self):
        if not (isfinite(self.fajr_angle) and 0 < self.fajr_angle < 30):
            raise ValueError("fajr_angle must be between 0 and 30 degrees")
        if not (isfinite(self.isha_angle) and 0 < self.isha_angle < 30):
            raise ValueError("isha_angle must be between 0 and 30 degrees")
        if self.asr_factor not in (1, 2):
            raise ValueError("asr_factor must be 1 or 2")

@dataclass(frozen=True)
class PrayerTimes:
    local_date: date
    timezone: str
    fajr: datetime | None
    sunrise: datetime | None
    dhuhr: datetime | None
    asr: datetime | None
    maghrib: datetime | None
    isha: datetime | None

    def to_dict(self) -> dict[str, str | None]:
        result = {"date": self.local_date.isoformat(), "timezone": self.timezone}
        for name in ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"):
            value = getattr(self, name)
            result[name] = value.isoformat(timespec="seconds") if value else None
        return result

def _solar(instant: datetime) -> tuple[float, float]:
    """Return equation of time in minutes and declination in radians.

    Solar elements use the NOAA/Meeus approximate solar equations.
    """
    t = ((instant.timestamp() / 86400 + 2440587.5) - 2451545.0) / 36525
    mean_lon = (280.46646 + t * (36000.76983 + t * .0003032)) % 360
    anomaly = radians(357.52911 + t * (35999.05029 - .0001537 * t))
    eccentricity = .016708634 - t * (.000042037 + .0000001267 * t)
    center = (sin(anomaly) * (1.914602 - t * (.004817 + .000014 * t))
              + sin(2 * anomaly) * (.019993 - .000101 * t)
              + sin(3 * anomaly) * .000289)
    omega = radians(125.04 - 1934.136 * t)
    apparent_lon = radians(mean_lon + center - .00569 - .00478 * sin(omega))
    mean_obliquity = 23 + (26 + (21.448 - t * (46.815 + t * (.00059 - .001813 * t))) / 60) / 60
    eps = radians(mean_obliquity + .00256 * cos(omega))
    decl = asin(sin(eps) * sin(apparent_lon))
    y = tan(eps / 2) ** 2
    l0 = radians(mean_lon)
    eq = 4 * degrees(y * sin(2*l0) - 2*eccentricity*sin(anomaly)
        + 4*eccentricity*y*sin(anomaly)*cos(2*l0)
        - .5*y*y*sin(4*l0) - 1.25*eccentricity**2*sin(2*anomaly))
    return eq, decl

def _hour_angle(instant: datetime, longitude: float, equation: float) -> float:
    utc = instant.astimezone(UTC)
    minutes = utc.hour*60 + utc.minute + utc.second/60 + utc.microsecond/60_000_000
    return radians(((minutes + equation + longitude*4) / 4) % 360 - 180)

def _elevation(instant: datetime, latitude: float, longitude: float) -> tuple[float, float]:
    equation, decl = _solar(instant)
    ha = _hour_angle(instant, longitude, equation)
    x = sin(latitude)*sin(decl) + cos(latitude)*cos(decl)*cos(ha)
    return degrees(asin(max(-1., min(1., x)))), decl

def _transit(day: date, tz: ZoneInfo, lon: float) -> datetime:
    local_noon = datetime(day.year, day.month, day.day, 12, tzinfo=tz)
    instant = local_noon.astimezone(UTC)
    for _ in range(5):
        e, _ = _solar(instant)
        instant -= timedelta(minutes=degrees(_hour_angle(instant, lon, e))*4)
    if instant.astimezone(tz).date() != day:
        raise ValueError("solar midday does not occur on the supplied local date; check timezone and longitude")
    return instant

def _crossing(fn, start: datetime, end: datetime, rising: bool) -> datetime | None:
    """Find a directional crossing with a 10-minute scan and subsecond refinement."""
    step = timedelta(minutes=10)
    a, fa = start, fn(start)
    while a < end:
        b = min(a + step, end)
        fb = fn(b)
        if (fa <= 0 < fb if rising else fa >= 0 > fb):
            lo, hi = a, b
            while (hi-lo).total_seconds() > .5:
                mid = lo + (hi-lo)/2
                fm = fn(mid)
                if (fm <= 0 if rising else fm >= 0):
                    lo = mid
                else:
                    hi = mid
            return lo + (hi-lo)/2
        a, fa = b, fb
    return None

def prayer_times(day: date, latitude: float, longitude: float, timezone_name: str,
                 method: Method = Method()) -> PrayerTimes:
    """Compute approximate prayer times; unavailable astronomical events return None.

    Latitude north and longitude east are positive. Choose the twilight angles and
    Asr convention used by the local community. Returned datetimes are timezone-aware.
    """
    if not isinstance(day, date) or isinstance(day, datetime):
        raise TypeError("day must be a datetime.date")
    if not 1900 <= day.year <= 2100:
        raise ValueError("supported years are 1900–2100")
    if not isfinite(latitude) or not -90 < latitude < 90:
        raise ValueError("latitude must be strictly between -90 and 90")
    if not isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError("longitude must be between -180 and 180")
    tz = ZoneInfo(timezone_name)
    lat = radians(latitude)
    noon = _transit(day, tz, longitude)
    before, after = noon-timedelta(hours=12), noon+timedelta(hours=12)
    def elevation_at(instant):
        return _elevation(instant, lat, longitude)[0]
    def event(angle, rising):
        return _crossing(lambda x: elevation_at(x) - angle,
                         before if rising else noon, noon if rising else after, rising)
    sun_up = event(-.833, True)
    sun_down = event(-.833, False)
    fajr = event(-method.fajr_angle, True)
    isha = event(-method.isha_angle, False)
    def asr_threshold(instant):
        elevation, dec = _elevation(instant, lat, longitude)
        distance = abs(lat - dec)
        if distance >= radians(90):
            return -1.0
        target = degrees(atan(1./(method.asr_factor + tan(distance))))
        return elevation - target
    asr = _crossing(asr_threshold, noon, after, False)
    def local(value):
        return value.astimezone(tz) if value is not None else None
    return PrayerTimes(day, timezone_name, local(fajr), local(sun_up),
                       local(noon if elevation_at(noon) > 0 else None),
                       local(asr), local(sun_down), local(isha))

def qibla_bearing(latitude: float, longitude: float) -> float:
    """Initial great-circle true-north bearing to the Kaaba in degrees."""
    if not (isfinite(latitude) and -90 < latitude < 90 and
            isfinite(longitude) and -180 <= longitude <= 180):
        raise ValueError("invalid coordinates")
    p, dest = radians(latitude), radians(21.4225)
    delta = radians(39.8262-longitude)
    x = cos(p)*sin(dest) - sin(p)*cos(dest)*cos(delta)
    y = sin(delta)*cos(dest)
    if abs(x) + abs(y) < 1e-10:
        raise ValueError("bearing is undefined at destination or its antipode")
    return degrees(atan2(y, x)) % 360

__all__ = ["Method", "PrayerTimes", "prayer_times", "qibla_bearing"]
