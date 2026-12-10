"""Boundary checks for the calendar and air-quality protocol."""
import unittest
import numpy as np
import pandas as pd
from hanoi_pm25 import engine as e


class ProtocolTests(unittest.TestCase):
    def test_historical_bounds_at_calendar_edges(self):
        for date in ('2024-02-29', '2026-01-01', '2026-12-10'):
            day = pd.Timestamp(date, tz=e.TZ)
            for case in e.CASES:
                with self.subTest(date=date, case=case):
                    blocks = e.intervals(case, day)
                    self.assertTrue(blocks)
                    for left, right, _ in blocks:
                        self.assertLess(left, right)
                        self.assertLessEqual(right, day)
                        self.assertGreaterEqual(left, day-pd.DateOffset(years=3))

    def test_selection_excludes_right_boundary(self):
        day = pd.Timestamp('2026-12-10', tz=e.TZ)
        left, right, _ = e.intervals('W1M', day)[0]
        index = pd.DatetimeIndex([left-pd.Timedelta(hours=1), left,
                                 right-pd.Timedelta(hours=1), right])
        self.assertEqual(e.selection('W1M', day, index).tolist(),
                         [False, True, True, False])

    def test_nowcast_requires_two_recent_observations(self):
        self.assertTrue(np.isnan(e.nowcast([10, np.nan, np.nan])))
        self.assertEqual(e.nowcast([10, 10, np.nan]), 10)

    def test_category_boundaries(self):
        for concentration, category in ((25, 0), (50, 1), (80, 2),
                                        (150, 3), (250, 4), (500, 5)):
            self.assertEqual(e.category(concentration), category)


if __name__ == '__main__':
    unittest.main()
