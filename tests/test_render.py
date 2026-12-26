import datetime as dt
import json
import unittest

from feefilediff.compare import compare
from feefilediff.render import (
    build_html,
    money,
    pct_text,
    render_csv,
    render_json,
    render_text,
    signed_money,
)
from feefilediff.schedule import Entry, Schedule


def schedule(name, rows):
    return Schedule(name=name, entries={c: Entry(c, r, d, v) for c, r, d, v in rows})


REPORT = compare(
    schedule("old.csv", [("99213", 92.0, "Office visit", 1200), ("93000", 25.0, "EKG", 300)]),
    schedule("new.csv", [("99213", 96.0, "Office visit", 1200), ("97110", 45.0, "Exercise", 500)]),
)


class FormatTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(money(1234.5), "$1,234.50")
        self.assertEqual(money(None), "-")

    def test_signed_money(self):
        self.assertEqual(signed_money(4.0), "+$4.00")
        self.assertEqual(signed_money(-12.0), "-$12.00")
        self.assertEqual(signed_money(0.0), "$0.00")
        self.assertEqual(signed_money(None), "-")

    def test_pct_text(self):
        self.assertEqual(pct_text(4.347), "+4.35%")
        self.assertEqual(pct_text(-9.2), "-9.20%")
        self.assertEqual(pct_text(None), "-")


class TextTests(unittest.TestCase):
    def test_header_and_files(self):
        text = render_text(REPORT)
        self.assertIn("feefilediff 1.0.0", text)
        self.assertIn("old: old.csv", text)
        self.assertIn("new: new.csv", text)

    def test_summary_line_present(self):
        self.assertIn("3 codes", render_text(REPORT))

    def test_rows_and_status(self):
        text = render_text(REPORT)
        self.assertIn("99213", text)
        self.assertIn("up", text)
        self.assertIn("dropped", text)

    def test_top_limit(self):
        self.assertIn("... 1 more", render_text(REPORT, top=2))

    def test_problems_section(self):
        old = schedule("old.csv", [])
        old.problems.append("row 2: bad rate")
        report = compare(old, schedule("new.csv", []))
        self.assertIn("problems (1)", render_text(report))


class JsonTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(render_json(REPORT))

    def test_shape(self):
        self.assertEqual(self.payload["tool"], "feefilediff")
        self.assertEqual(len(self.payload["changes"]), 3)

    def test_totals(self):
        self.assertEqual(self.payload["counts"]["increased"], 1)
        self.assertEqual(self.payload["net_impact"], 4800.0)

    def test_change_fields(self):
        change = [c for c in self.payload["changes"] if c["code"] == "99213"][0]
        self.assertEqual(change["status"], "increased")
        self.assertEqual(change["impact"], 4800.0)

    def test_volume_weighted_pct(self):
        self.assertEqual(self.payload["volume_weighted_pct"], 4.35)


class CsvTests(unittest.TestCase):
    def test_header_and_rows(self):
        lines = render_csv(REPORT).strip().splitlines()
        self.assertEqual(lines[0].split(",")[0], "code")
        self.assertEqual(len(lines), 4)

    def test_missing_side_is_blank(self):
        text = render_csv(REPORT)
        row = [line for line in text.splitlines() if line.startswith("93000")][0]
        self.assertIn("25.00,,", row)


class HtmlTests(unittest.TestCase):
    def test_self_contained_and_light_first(self):
        page = build_html(REPORT, generated_at=dt.datetime(2026, 12, 26, 21, 0))
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("Codifyre AI", page)
        self.assertIn("theme-toggle", page)
        self.assertIn("codifyre-feefilediff-theme", page)
        self.assertNotIn('<body class="dark"', page)

    def test_cards_and_panels(self):
        page = build_html(REPORT)
        self.assertIn("Net a year", page)
        self.assertIn("What moved", page)

    def test_up_and_down_colours(self):
        page = build_html(REPORT)
        self.assertIn('class="up"', page)
        down = compare(schedule("a", [("99214", 130.0, "", 800)]), schedule("b", [("99214", 118.0, "", 800)]))
        self.assertIn('class="down"', build_html(down))

    def test_escapes_data(self):
        old = schedule("<script>x</script>", [])
        page = build_html(compare(old, schedule("new", [])))
        self.assertNotIn("<script>x</script>", page)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", page)

    def test_only_external_assets_are_fonts(self):
        page = build_html(REPORT)
        self.assertNotIn("<img", page)
        self.assertEqual(page.count("https://"), 3)

    def test_unchanged_panel_appears_only_when_something_is_unchanged(self):
        page = build_html(REPORT)
        self.assertNotIn(">Unchanged<", page)
        same = compare(schedule("a", [("99213", 92.0, "", 0)]), schedule("b", [("99213", 92.0, "", 0)]))
        self.assertIn(">Unchanged<", build_html(same))


if __name__ == "__main__":
    unittest.main()
