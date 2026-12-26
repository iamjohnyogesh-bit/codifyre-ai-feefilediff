import contextlib
import io
import json
import os
import tempfile
import unittest

from feefilediff.cli import main

OLD = "code,description,rate,volume\n99213,Office visit,92.00,1200\n99214,Office visit lvl4,130.00,800\n93000,EKG,25.00,300\n"
NEW = "code,description,rate,volume\n99213,Office visit,96.00,1200\n99214,Office visit lvl4,118.00,800\n97110,Exercise,45.00,500\n"


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = os.path.join(self.tmp, "old.csv")
        self.new = os.path.join(self.tmp, "new.csv")
        with open(self.old, "w", encoding="utf-8") as handle:
            handle.write(OLD)
        with open(self.new, "w", encoding="utf-8") as handle:
            handle.write(NEW)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_text_output(self):
        code, out, _ = self.run_cli(self.old, self.new)
        self.assertEqual(code, 0)
        self.assertIn("4 codes", out)
        self.assertIn("99214", out)

    def test_json_output(self):
        code, out, _ = self.run_cli(self.old, self.new, "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["counts"]["decreased"], 1)

    def test_csv_output(self):
        code, out, _ = self.run_cli(self.old, self.new, "--format", "csv")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("code,description,old_rate"))

    def test_html_written(self):
        target = os.path.join(self.tmp, "report.html")
        code, _, err = self.run_cli(self.old, self.new, "--html", target)
        self.assertEqual(code, 0)
        self.assertIn("Codifyre AI", open(target, encoding="utf-8").read())
        self.assertIn("wrote", err)

    def test_quiet_writes_html_only(self):
        target = os.path.join(self.tmp, "quiet.html")
        code, out, _ = self.run_cli(self.old, self.new, "--html", target, "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertTrue(os.path.exists(target))

    def test_fail_on_drops(self):
        code, _, err = self.run_cli(self.old, self.new, "--fail-on-drops")
        self.assertEqual(code, 1)
        self.assertIn("went down or were dropped", err)

    def test_fail_on_drops_passes_when_everything_holds_or_rises(self):
        flat = os.path.join(self.tmp, "flat.csv")
        with open(flat, "w", encoding="utf-8") as handle:
            handle.write("code,rate\n99213,92\n")
        up = os.path.join(self.tmp, "up.csv")
        with open(up, "w", encoding="utf-8") as handle:
            handle.write("code,rate\n99213,96\n")
        code, _, _ = self.run_cli(flat, up, "--fail-on-drops")
        self.assertEqual(code, 0)

    def test_min_change_filters_the_summary(self):
        _, out, _ = self.run_cli(self.old, self.new, "--min-change", "5")
        self.assertNotIn("99213", out)
        self.assertIn("99214", out)

    def test_top_limits_rows(self):
        _, out, _ = self.run_cli(self.old, self.new, "--top", "1")
        self.assertIn("... 3 more", out)

    def test_missing_file_exits_two(self):
        code, _, err = self.run_cli(os.path.join(self.tmp, "nope.csv"), self.new)
        self.assertEqual(code, 2)
        self.assertIn("feefilediff:", err)

    def test_missing_rate_column_exits_two(self):
        thin = os.path.join(self.tmp, "thin.csv")
        with open(thin, "w", encoding="utf-8") as handle:
            handle.write("code,description\n99213,Office visit\n")
        code, _, err = self.run_cli(thin, self.new)
        self.assertEqual(code, 2)
        self.assertIn("rate", err)

    def test_duplicate_code_note_goes_to_stderr(self):
        dup = os.path.join(self.tmp, "dup.csv")
        with open(dup, "w", encoding="utf-8") as handle:
            handle.write("code,rate\n99213,92\n99213,96\n")
        code, _, err = self.run_cli(dup, self.new)
        self.assertEqual(code, 0)
        self.assertIn("repeated", err)

    def test_bad_top_exits_two(self):
        with self.assertRaises(SystemExit) as caught:
            main([self.old, self.new, "--top", "-1"])
        self.assertEqual(caught.exception.code, 2)

    def test_missing_argument_errors(self):
        with self.assertRaises(SystemExit) as caught:
            main([self.old])
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
