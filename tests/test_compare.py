import unittest

from feefilediff.compare import (
    ADDED,
    DECREASED,
    INCREASED,
    REMOVED,
    UNCHANGED,
    Change,
    compare,
    summary_line,
)
from feefilediff.schedule import Entry, Schedule


def schedule(name, rows):
    return Schedule(
        name=name,
        entries={code: Entry(code, rate, description, volume) for code, rate, description, volume in rows},
    )


OLD = schedule("old", [
    ("99213", 92.0, "Office visit", 1200),
    ("99214", 130.0, "Office visit lvl4", 800),
    ("93000", 25.0, "EKG", 300),
    ("85025", 14.0, "CBC", 1000),
])
NEW = schedule("new", [
    ("99213", 96.0, "Office visit", 1200),
    ("99214", 118.0, "Office visit lvl4", 800),
    ("97110", 45.0, "Therapeutic exercise", 500),
    ("85025", 14.0, "CBC", 1000),
])


class ChangeTests(unittest.TestCase):
    def test_increase(self):
        change = Change("99213", "", 92.0, 96.0, 1200)
        self.assertEqual(change.status, INCREASED)
        self.assertEqual(change.delta, 4.0)
        self.assertEqual(change.pct, 4.35)
        self.assertEqual(change.impact, 4800.0)

    def test_decrease(self):
        change = Change("99214", "", 130.0, 118.0, 800)
        self.assertEqual(change.status, DECREASED)
        self.assertEqual(change.impact, -9600.0)

    def test_unchanged(self):
        self.assertEqual(Change("85025", "", 14.0, 14.0).status, UNCHANGED)

    def test_added(self):
        change = Change("97110", "", None, 45.0, 500)
        self.assertEqual(change.status, ADDED)
        self.assertIsNone(change.delta)
        self.assertIsNone(change.impact)

    def test_removed(self):
        change = Change("93000", "", 25.0, None, 300)
        self.assertEqual(change.status, REMOVED)
        self.assertIsNone(change.pct)

    def test_pct_is_none_when_the_old_rate_is_zero(self):
        change = Change("97110", "", 0.0, 45.0)
        self.assertIsNone(change.pct)
        self.assertEqual(change.delta, 45.0)

    def test_impact_is_zero_without_volume(self):
        self.assertEqual(Change("99213", "", 92.0, 96.0).impact, 0.0)

    def test_moved(self):
        self.assertTrue(Change("99213", "", 92.0, 96.0).moved)
        self.assertFalse(Change("85025", "", 14.0, 14.0).moved)


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.report = compare(OLD, NEW)

    def test_every_code_in_either_file_appears_once(self):
        codes = [change.code for change in self.report.changes]
        self.assertEqual(sorted(codes), ["85025", "93000", "97110", "99213", "99214"])

    def test_counts(self):
        counts = self.report.counts()
        self.assertEqual(counts[INCREASED], 1)
        self.assertEqual(counts[DECREASED], 1)
        self.assertEqual(counts[ADDED], 1)
        self.assertEqual(counts[REMOVED], 1)
        self.assertEqual(counts[UNCHANGED], 1)

    def test_net_impact(self):
        self.assertEqual(self.report.net_impact(), 4800.0 - 9600.0)

    def test_volume_weighted_pct(self):
        # compared old value: 92*1200 + 130*800 + 14*1000 = 228400
        # change:            4*1200 + -12*800 = -4800
        self.assertEqual(self.report.volume_weighted_pct(), -2.1)

    def test_volume_weighted_pct_is_none_without_volume(self):
        report = compare(schedule("a", [("99213", 92.0, "", 0)]), schedule("b", [("99213", 96.0, "", 0)]))
        self.assertIsNone(report.volume_weighted_pct())

    def test_by_impact_puts_the_biggest_movement_first(self):
        self.assertEqual(self.report.by_impact()[0].code, "99214")

    def test_by_impact_puts_no_impact_rows_last(self):
        last_two = {change.code for change in self.report.by_impact()[-2:]}
        self.assertEqual(last_two, {"93000", "97110"})

    def test_movers_at_zero_includes_everything_that_moved(self):
        self.assertEqual(len(self.report.movers(0)), 4)

    def test_movers_threshold_filters_small_changes(self):
        # added and dropped codes always show, whatever the threshold
        self.assertEqual([c.code for c in self.report.movers(5)], ["93000", "97110", "99214"])

    def test_added_and_removed_survive_any_threshold(self):
        self.assertEqual({c.code for c in self.report.movers(99)}, {"93000", "97110"})

    def test_description_prefers_the_new_file(self):
        old = schedule("old", [("99213", 92.0, "Old wording", 0)])
        new = schedule("new", [("99213", 96.0, "New wording", 0)])
        self.assertEqual(compare(old, new).changes[0].description, "New wording")

    def test_description_falls_back_to_the_old_file(self):
        old = schedule("old", [("99213", 92.0, "Old wording", 0)])
        new = schedule("new", [("99213", 96.0, "", 0)])
        self.assertEqual(compare(old, new).changes[0].description, "Old wording")

    def test_volume_falls_back_to_the_old_file(self):
        old = schedule("old", [("99213", 92.0, "", 1200)])
        new = schedule("new", [("99213", 96.0, "", 0)])
        self.assertEqual(compare(old, new).changes[0].volume, 1200.0)

    def test_total_rate_change_counts_both_directions(self):
        self.assertEqual(self.report.total_rate_change(), 4.0 + 12.0)

    def test_problems_from_both_files_are_carried(self):
        old = schedule("old", [])
        old.problems.append("row 2: bad rate")
        new = schedule("new", [])
        new.duplicates.append("99213")
        report = compare(old, new)
        self.assertEqual(len(report.problems), 2)

    def test_empty_schedules(self):
        report = compare(schedule("a", []), schedule("b", []))
        self.assertEqual(report.changes, [])
        self.assertEqual(report.net_impact(), 0.0)

    def test_summary_line_reads_sensibly(self):
        text = summary_line(self.report)
        self.assertIn("5 codes", text)
        self.assertIn("net down", text)
        self.assertIn("on volume", text)


if __name__ == "__main__":
    unittest.main()
