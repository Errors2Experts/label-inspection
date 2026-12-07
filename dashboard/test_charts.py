"""Tests for the pure chart helpers (no database needed)."""
import unittest
from datetime import date

from .charts import GREY, add_bars, daily_series, donut_gradient, pct


class ChartHelperTests(unittest.TestCase):
    def test_pct_handles_zero_total(self):
        self.assertEqual(pct(1, 0), 0)
        self.assertEqual(pct(1, 3), 33)
        self.assertEqual(pct(2, 3), 67)

    def test_donut_empty_is_grey_ring(self):
        self.assertIn(GREY, donut_gradient([(0, '#111'), (0, '#222')]))

    def test_donut_splits_360_degrees(self):
        css = donut_gradient([(1, '#aaa'), (3, '#bbb'), (0, '#ccc')])
        self.assertIn('#aaa 0.00deg 90.00deg', css)
        self.assertIn('#bbb 90.00deg 360.00deg', css)
        self.assertNotIn('#ccc', css)  # zero-sized slices are left out

    def test_daily_series_fills_missing_days_with_zero(self):
        series = daily_series({date(2026, 12, 3): 4, date(2026, 12, 1): 2}, date(2026, 12, 3), 3)
        self.assertEqual([s['count'] for s in series], [2, 0, 4])
        self.assertEqual([s['height'] for s in series], [50, 0, 100])

    def test_daily_series_no_data_has_zero_heights(self):
        series = daily_series({}, date(2026, 12, 3), 7)
        self.assertEqual(len(series), 7)
        self.assertTrue(all(s['height'] == 0 and s['count'] == 0 for s in series))

    def test_daily_series_labels_every_fifth_day_for_long_ranges(self):
        series = daily_series({}, date(2026, 12, 30), 30)
        labelled = [s['label'] for s in series if s['label']]
        self.assertEqual(len(series), 30)
        self.assertEqual(len(labelled), 6)
        self.assertEqual(series[-1]['label'], '30 Dec')  # the latest day is always labelled

    def test_add_bars_scales_to_the_biggest(self):
        rows = add_bars([{'count': 5}, {'count': 10}, {'count': 0}])
        self.assertEqual([r['bar'] for r in rows], [50, 100, 0])
        self.assertEqual(add_bars([]), [])


if __name__ == '__main__':
    unittest.main()
