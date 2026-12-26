"""Read a fee schedule CSV: code, rate, and whatever else the file carries."""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

REQUIRED_COLUMNS = ("code", "rate")
KNOWN_COLUMNS = ("code", "description", "rate", "volume")


class ScheduleError(ValueError):
    """Raised when a schedule cannot be read."""


def parse_rate(value: str) -> float:
    """Money out of a spreadsheet cell: $1,234.56, 1234.56, (12.00), blank is zero."""
    text = (value or "").strip().replace(",", "").replace("$", "").replace(" ", "")
    if not text:
        return 0.0
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]
    try:
        return round(float(text), 4)
    except ValueError as exc:
        raise ValueError(f"not a rate: {value!r}") from exc


def parse_volume(value: str) -> float:
    text = (value or "").strip().replace(",", "")
    if not text:
        return 0.0
    try:
        return float(text)
    except ValueError as exc:
        raise ValueError(f"not a volume: {value!r}") from exc


def normalise_code(value: str) -> str:
    return (value or "").strip().upper()


@dataclass
class Entry:
    code: str
    rate: float
    description: str = ""
    volume: float = 0.0
    row_number: int = 0


@dataclass
class Schedule:
    name: str
    entries: Dict[str, Entry] = field(default_factory=dict)
    problems: List[str] = field(default_factory=list)
    duplicates: List[str] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.entries)

    def get(self, code: str) -> Optional[Entry]:
        return self.entries.get(normalise_code(code))

    def rates(self) -> Dict[str, float]:
        return {code: entry.rate for code, entry in self.entries.items()}


def read_rows(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ScheduleError(f"{path} is empty")
        fields = [name.strip().lower() for name in reader.fieldnames]
        missing = [name for name in REQUIRED_COLUMNS if name not in fields]
        if missing:
            raise ScheduleError(
                f"{path} is missing column(s): {', '.join(missing)}. "
                f"Needed at least: code and rate. Useful: {', '.join(KNOWN_COLUMNS)}"
            )
        rows = []
        for raw in reader:
            row = {(key or "").strip().lower(): (value or "") for key, value in raw.items()}
            if not any(value.strip() for value in row.values()):
                continue
            rows.append(row)
        return rows


def load_schedule(path: str, name: Optional[str] = None) -> Schedule:
    """Read a schedule file. A repeated code keeps the last rate and is reported."""
    schedule = Schedule(name=name or path)
    seen: Counter = Counter()
    for index, row in enumerate(read_rows(path), start=2):
        code = normalise_code(row.get("code", ""))
        if not code:
            schedule.problems.append(f"row {index}: no code")
            continue
        try:
            rate = parse_rate(row.get("rate", ""))
        except ValueError as exc:
            schedule.problems.append(f"row {index} ({code}): {exc}")
            continue
        try:
            volume = parse_volume(row.get("volume", ""))
        except ValueError as exc:
            schedule.problems.append(f"row {index} ({code}): {exc}")
            volume = 0.0
        seen[code] += 1
        if seen[code] == 2:
            schedule.duplicates.append(code)
        schedule.entries[code] = Entry(
            code=code,
            rate=rate,
            description=(row.get("description") or "").strip(),
            volume=volume,
            row_number=index,
        )
    return schedule


def load_schedules(*paths: str) -> List[Schedule]:
    return [load_schedule(path) for path in paths]


def to_rows(schedule: Schedule) -> List[Dict[str, object]]:
    return [
        {
            "code": entry.code,
            "description": entry.description,
            "rate": entry.rate,
            "volume": entry.volume,
        }
        for entry in schedule.entries.values()
    ]
