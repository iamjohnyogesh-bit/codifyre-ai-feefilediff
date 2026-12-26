"""Write the two sample fee schedules used in the README.

The 2026 file is the contract in force, the 2027 file is the renewal offer.
Volumes are last year's, so the impact column is a year in dollars.

    python3 examples/make_example.py
"""

from __future__ import annotations

import csv
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# code, description, 2026 rate, 2027 rate, annual volume
ROWS = [
    ("99202", "Office visit, new patient, 15 min", 78.00, 82.00, 640),
    ("99203", "Office visit, new patient, 30 min", 112.00, 118.00, 980),
    ("99204", "Office visit, new patient, 45 min", 168.00, 176.00, 410),
    ("99212", "Office visit, established, 10 min", 58.00, 58.00, 1240),
    ("99213", "Office visit, established, 20 min", 92.00, 96.00, 5120),
    ("99214", "Office visit, established, 30 min", 130.00, 118.00, 3980),
    ("99215", "Office visit, established, 40 min", 186.00, 186.00, 1210),
    ("99385", "Preventive visit, 18-39 years", 142.00, 148.00, 760),
    ("99396", "Preventive visit, 40-64 years", 168.00, 172.00, 890),
    ("20610", "Joint injection, large joint", 74.00, 71.00, 540),
    ("36415", "Venipuncture", 12.00, 11.50, 6400),
    ("81002", "Urinalysis, dipstick", 8.00, 7.50, 2200),
    ("85025", "Complete blood count with differential", 14.00, 14.00, 3400),
    ("80053", "Comprehensive metabolic panel", 16.00, 15.00, 3900),
    ("93000", "Electrocardiogram, 12 lead", 25.00, 0.00, 860),
    ("96372", "Therapeutic injection, subcutaneous", 28.00, 30.00, 1120),
    ("97110", "Therapeutic exercise, 15 min", 0.00, 45.00, 480),
    ("97140", "Manual therapy, 15 min", 0.00, 42.00, 300),
    ("90471", "Immunization administration", 22.00, 22.00, 1650),
    ("99072", "PPE and infection control supplies", 18.00, 0.00, 2400),
]


def write(path: pathlib.Path, column: int, include_zeros: bool) -> int:
    count = 0
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["code", "description", "rate", "volume"])
        for code, description, old_rate, new_rate, volume in ROWS:
            rate = old_rate if column == 2 else new_rate
            # a zero on this side means the code is not in this file at all
            if not include_zeros and rate == 0:
                continue
            writer.writerow([code, description, f"{rate:.2f}", volume])
            count += 1
    return count


def main() -> None:
    old = HERE / "schedule_2026.csv"
    new = HERE / "schedule_2027.csv"
    old_count = write(old, 2, include_zeros=False)
    new_count = write(new, 3, include_zeros=False)
    print(f"wrote {old} ({old_count} codes)")
    print(f"wrote {new} ({new_count} codes)")


if __name__ == "__main__":
    main()
