import argparse
import json
from datetime import date, timedelta
from zoneinfo import ZoneInfoNotFoundError
from . import Method, prayer_times

def main():
    parser = argparse.ArgumentParser(description="Calculate approximate local prayer times offline.")
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--latitude", type=float, required=True)
    parser.add_argument("--longitude", type=float, required=True)
    parser.add_argument("--timezone", required=True, help="IANA time zone (e.g. Europe/London)")
    parser.add_argument("--fajr-angle", type=float, default=18)
    parser.add_argument("--isha-angle", type=float, default=17)
    parser.add_argument("--asr-factor", type=int, choices=[1, 2], default=1)
    parser.add_argument("--days", type=int, default=1, help="Number of days, 1–366")
    args = parser.parse_args()
    if not 1 <= args.days <= 366:
        parser.error("--days must be from 1 to 366")
    try:
        method = Method(args.fajr_angle, args.isha_angle, args.asr_factor)
        rows = [prayer_times(args.date + timedelta(days=i), args.latitude, args.longitude,
                            args.timezone, method).to_dict() for i in range(args.days)]
    except (ValueError, ZoneInfoNotFoundError, OverflowError) as err:
        parser.error(str(err))
    print(json.dumps({"method":{"fajr_angle":method.fajr_angle,"isha_angle":method.isha_angle,
                               "asr_factor":method.asr_factor}, "days":rows}, indent=2))

if __name__ == "__main__":
    main()
