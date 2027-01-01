import json
import subprocess
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from fulan_prayer_times import Method, prayer_times, qibla_bearing

class CalculationTests(unittest.TestCase):
    def test_order_and_time_zone(self):
        r = prayer_times(date(2027, 1, 1), 51.5074, -.1278, "Europe/London")
        events = [r.fajr, r.sunrise, r.dhuhr, r.asr, r.maghrib, r.isha]
        self.assertTrue(all(events))
        self.assertEqual(events, sorted(events))
        self.assertTrue(all(x.utcoffset() == timedelta(0) for x in events))

    def test_equinox_greenwich(self):
        r = prayer_times(date(2026, 3, 20), 0, 0, "UTC")
        self.assertLess(abs((r.sunrise - datetime(2026,3,20,6,4,tzinfo=timezone.utc)).total_seconds()), 600)
        self.assertLess(abs((r.maghrib - datetime(2026,3,20,18,11,tzinfo=timezone.utc)).total_seconds()), 600)

    def test_asr_factor(self):
        args=(date(2027, 1, 1), 21.4225, 39.8262, "Asia/Riyadh")
        self.assertLess(prayer_times(*args,Method(asr_factor=1)).asr,
                        prayer_times(*args,Method(asr_factor=2)).asr)

    def test_twilight_angles(self):
        args=(date(2027, 1, 1), 21.4225, 39.8262, "Asia/Riyadh")
        shallow=prayer_times(*args,Method(15,15)); deep=prayer_times(*args,Method(18,18))
        self.assertLess(deep.fajr,shallow.fajr)
        self.assertGreater(deep.isha,shallow.isha)

    def test_dst(self):
        args=(51.5074,-.1278,"Europe/London")
        a=prayer_times(date(2026,3,28),*args)
        b=prayer_times(date(2026,3,29),*args)
        self.assertEqual(a.dhuhr.utcoffset(), timedelta(0))
        self.assertEqual(b.dhuhr.utcoffset(), timedelta(hours=1))
        self.assertLess(abs((b.dhuhr.astimezone(timezone.utc)-a.dhuhr.astimezone(timezone.utc)).total_seconds()-86400),120)

    def test_polar_unavailable(self):
        a=prayer_times(date(2026,6,21), 80, 16, "Europe/Oslo")
        b=prayer_times(date(2026,12,21),80,16,"Europe/Oslo")
        self.assertIsNone(a.sunrise)
        self.assertIsNone(a.maghrib)
        self.assertIsNone(a.fajr)
        self.assertIsNone(b.sunrise)
        self.assertIsNone(b.asr)

    def test_dateline(self):
        r=prayer_times(date(2026,12,31),1.87,-157.4,"Pacific/Kiritimati")
        self.assertEqual(r.dhuhr.date(),date(2026,12,31))
        self.assertLess(r.fajr,r.maghrib)

    def test_validation(self):
        with self.assertRaises(ValueError): prayer_times(date.today(),90,0,"UTC")
        with self.assertRaises(ValueError): prayer_times(date.today(),float("nan"),0,"UTC")
        with self.assertRaises(ValueError): Method(fajr_angle=-1)
        with self.assertRaises(ValueError): Method(asr_factor=3)

    def test_qibla(self):
        self.assertAlmostEqual(qibla_bearing(51.5074,-.1278), 118.99, delta=1)
        with self.assertRaises(ValueError): qibla_bearing(21.4225,39.8262)

    def test_cli_json(self):
        raw=subprocess.check_output([sys.executable,"-m","fulan_prayer_times","--date","2027-01-01",
          "--latitude","21.4225","--longitude","39.8262","--timezone","Asia/Riyadh","--days","2"])
        out=json.loads(raw)
        self.assertEqual(len(out["days"]),2)
        self.assertTrue(out["days"][0]["fajr"].endswith("+03:00"))

if __name__ == "__main__":
    unittest.main()
