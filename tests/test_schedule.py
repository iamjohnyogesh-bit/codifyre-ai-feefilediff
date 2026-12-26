import os
import tempfile
import unittest

from feefilediff.schedule import (
    Entry,
    Schedule,
    ScheduleError,
    load_schedule,
    normalise_code,
    parse_rate,
    parse_volume,
    read_rows,
)


class RateTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_rate("92"), 92.0)

    def test_money_with_symbol_and_commas(self):
        self.assertEqual(parse_rate("$1,234.56"), 1234.56)

    def test_parentheses_is_negative(self):
        self.assertEqual(parse_rate("(12.00)"), -12.0)

    def test_blank_is_zero(self):
        self.assertEqual(parse_rate(""), 0.0)

    def test_rounds_to_four_places(self):
        self.assertEqual(parse_rate("12.3456789"), 12.3457)

    def test_nonsense_raises(self):
        with self.assertRaises(ValueError):
            parse_rate("ninety two")

    def test_volume_with_commas(self):
        self.assertEqual(parse_volume("1,200"), 1200.0)

    def test_blank_volume(self):
        self.assertEqual(parse_volume(""), 0.0)

    def test_bad_volume_raises(self):
        with self.assertRaises(ValueError):
            parse_volume("lots")

    def test_code_normalising(self):
        self.assertEqual(normalise_code(" 99213 "), "99213")
        self.assertEqual(normalise_code("j1234"), "J1234")


class LoadTests(unittest.TestCase):
    def _write(self, text):
        handle, path = tempfile.mkstemp(suffix=".csv")
        os.close(handle)
        with open(path, "w", encoding="utf-8") as stream:
            stream.write(text)
        self.addCleanup(os.unlink, path)
        return path

    def test_basic_load(self):
        path = self._write("code,description,rate,volume\n99213,Office visit,92.00,1200\n")
        schedule = load_schedule(path)
        self.assertEqual(len(schedule), 1)
        entry = schedule.get("99213")
        self.assertEqual(entry.rate, 92.0)
        self.assertEqual(entry.volume, 1200.0)
        self.assertEqual(entry.description, "Office visit")

    def test_headers_are_case_insensitive(self):
        path = self._write("Code,Rate\n99213,92\n")
        self.assertEqual(load_schedule(path).get("99213").rate, 92.0)

    def test_lookup_ignores_case_and_spaces(self):
        path = self._write("code,rate\nj1234,10\n")
        self.assertIsNotNone(load_schedule(path).get(" J1234 "))

    def test_blank_rows_skipped(self):
        path = self._write("code,rate\n99213,92\n,\n")
        self.assertEqual(len(load_schedule(path)), 1)

    def test_missing_code_column(self):
        path = self._write("description,rate\nOffice visit,92\n")
        with self.assertRaises(ScheduleError) as caught:
            load_schedule(path)
        self.assertIn("code", str(caught.exception))

    def test_missing_rate_column(self):
        path = self._write("code,description\n99213,Office visit\n")
        with self.assertRaises(ScheduleError):
            load_schedule(path)

    def test_empty_file(self):
        with self.assertRaises(ScheduleError):
            load_schedule(self._write(""))

    def test_row_without_code_is_reported(self):
        path = self._write("code,rate\n,92\n99213,92\n")
        schedule = load_schedule(path)
        self.assertEqual(len(schedule), 1)
        self.assertEqual(len(schedule.problems), 1)

    def test_bad_rate_row_is_reported_not_fatal(self):
        path = self._write("code,rate\n99213,abc\n99214,130\n")
        schedule = load_schedule(path)
        self.assertEqual(len(schedule), 1)
        self.assertIn("99213", schedule.problems[0])

    def test_duplicate_code_keeps_the_last_and_is_reported(self):
        path = self._write("code,rate\n99213,92\n99213,96\n")
        schedule = load_schedule(path)
        self.assertEqual(schedule.get("99213").rate, 96.0)
        self.assertEqual(schedule.duplicates, ["99213"])

    def test_name_defaults_to_the_path(self):
        path = self._write("code,rate\n99213,92\n")
        self.assertEqual(load_schedule(path).name, path)

    def test_schedule_get_is_none_for_unknown(self):
        self.assertIsNone(Schedule(name="x").get("99999"))

    def test_rates_map(self):
        schedule = Schedule(name="x", entries={"99213": Entry("99213", 92.0)})
        self.assertEqual(schedule.rates(), {"99213": 92.0})


if __name__ == "__main__":
    unittest.main()
