"""Tests for nmea_wind_filter.py's WindFilter.

Run from this directory (stdlib unittest, no new deps):
    python3 -m unittest test_nmea_wind_filter
"""
import unittest

from nmea_wind_filter import WindFilter, checksum


def mwv_line(speed_kn):
    body = "WIMWV,0.0,R,%.1f,N,A" % speed_kn
    return "$%s*%s" % (body, checksum(body))


class WindFilterGapScaleTest(unittest.TestCase):
    """A single sentence arriving after a gap in that sentence type's normal
    rhythm used to be allowed to jump by up to 4x --jump (48 kn by default)
    and be accepted outright as truth, completely bypassing --hard-jump --
    which was only ever consulted after a reading had already been rejected.
    Seen for real: a post-storm dropout let one spurious reading straight
    through as a 70+ kn "gust" while true wind stayed near dead air.
    """

    def test_single_reading_after_a_gap_cannot_exceed_hard_jump(self):
        f = WindFilter(jump_kn=12.0, mode="ramp", hard_jump=15.0, base_dt=1.0)
        now = 1000.0
        out, _ = f.process(mwv_line(2.0), now)
        self.assertFalse(_)

        # A 4-cadence gap used to scale the acceptance window to 4x jump (48
        # kn) -- more than enough to wave through a single glitchy reading.
        now += 4.0
        out, _ = f.process(mwv_line(45.0), now)
        self.assertEqual(f.st["MWVR"]["out"], 2.0,
                          "a gap must not let a single reading jump past hard_jump")

    def test_normal_short_gap_still_allows_a_jump_up_to_hard_jump(self):
        f = WindFilter(jump_kn=12.0, mode="ramp", hard_jump=15.0, base_dt=1.0)
        now = 1000.0
        f.process(mwv_line(2.0), now)
        now += 1.0
        f.process(mwv_line(14.0), now)
        self.assertEqual(f.st["MWVR"]["out"], 14.0)


if __name__ == "__main__":
    unittest.main()
