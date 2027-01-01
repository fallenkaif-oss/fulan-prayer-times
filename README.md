# Fulan Prayer Times

A small, new open-source library for calculating approximate prayer times from coordinates and an IANA time zone, without sending a location or requiring a network service. It can generate JSON schedules for Muslim companion applications, including a future Fulan iOS integration.

## Features

- Fajr, sunrise, Dhuhr (solar transit), Asr, Maghrib, Isha.
- Configurable twilight depression angles and Asr shadow factors (1 or 2).
- Time zone-aware timestamps, daylight saving time, and date-line handling.
- Missing astronomical events are represented as `null`, not invented times.
- Initial great-circle qibla bearing relative to **true north** (not magnetic north).
- Python 3.10+ and standard library only at runtime. Requires IANA time-zone data installed by the operating system; on systems without it, install Python's `tzdata` package.
- JSON output for importing into other applications. No user tracking.

## Use

From the repository root:

```bash
python -m fulan_prayer_times --date 2027-01-01 --latitude 51.5074 \
  --longitude -0.1278 --timezone Europe/London --days 7 --fajr-angle 18 --isha-angle 17
```

With a Python package installation, run `python -m pip install .` or use the library directly:

```python
from datetime import date
from fulan_prayer_times import Method, prayer_times, qibla_bearing

times = prayer_times(date(2027, 1, 1), 51.5074, -0.1278,
                     "Europe/London", Method(fajr_angle=18, isha_angle=17, asr_factor=1))
print(times.to_dict())
print(qibla_bearing(51.5074, -0.1278))
```

Dates use a civil local calendar; coordinates north/east are positive, south/west negative. The output preserves seconds for machine interchange, not as a claim of second-level accuracy. A multi-day JSON schedule can be saved into an app's local bundle:

```bash
python -m fulan_prayer_times --date 2027-01-01 --latitude 51.5074 \
  --longitude -0.1278 --timezone Europe/London --days 31 > schedule.json
```

See [iOS decoding example](examples/PrayerSchedule.swift). This example reads a generated JSON schedule; the Python engine is not an embedded iOS runtime.

## Calculation details and limitations

The solar position implementation is derived from the published [NOAA general solar equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) and the [NOAA calculation details](https://gml.noaa.gov/grad/solcalc/calcdetails.html). The implementation solves crossings of solar altitude by searching around local solar transit. Sunrise and sunset use an approximate apparent horizon of −0.833 degrees; Asr uses the specified shadow factor plus the meridian shadow. The twilight parameters are supplied explicitly by the caller; see [prayer calculation conventions](https://praytimes.org/docs/methods) for context.

This library is an astronomical estimate, not a religious authority or official mosque timetable. Local methods differ; choose angles, Asr convention, any prayer-time buffers, rounding and high-latitude rules in consultation with your local mosque. Dhuhr is calculated at solar transit, so callers should apply their community's post-transit precaution where appropriate. Neither terrain, altitude, atmospheric variability, nor local legal changes in time zones are modeled. At high latitudes some crossings may not occur; the library intentionally returns null instead of prescribing a substitute. Times can fall outside the named civil day (e.g. Isha after midnight). Always validate before adopting for religious practice. The first release is not independently validated against mosque timetables.

Supported year range: 1900–2100. Coordinates at exact poles are not supported. The library rejects mismatches where local solar transit falls outside the supplied civil date.

## Test

```bash
python -m unittest discover -s tests -v
```

The test suite covers approximate equinox sunrise/sunset, event order, twilight choices, different Asr methods, daylight-saving transition, high-latitude missing crossings, date line, invalid input, qibla bearing and multi-day JSON output.

## Contributing

This is an initial implementation, not an established project. Contributions and reproducible bug reports are welcome: include the coordinates (approximate public coordinates are sufficient), civil date, time zone, method and expected event. Do not include your private address or location. Useful future work: comparisons to published mosque timetables, explicit community-selected high-latitude policies, and a native Swift implementation with the same tested algorithm.

Released under the MIT license.
