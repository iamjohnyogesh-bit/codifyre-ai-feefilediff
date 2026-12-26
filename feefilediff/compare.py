"""Compare two fee schedules and put a dollar figure on every change."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .schedule import Schedule

ADDED = "added"
REMOVED = "removed"
INCREASED = "increased"
DECREASED = "decreased"
UNCHANGED = "unchanged"

STATUS_ORDER = {DECREASED: 0, INCREASED: 1, ADDED: 2, REMOVED: 3, UNCHANGED: 4}


@dataclass
class Change:
    code: str
    description: str
    old_rate: Optional[float]
    new_rate: Optional[float]
    volume: float = 0.0

    @property
    def delta(self) -> Optional[float]:
        if self.old_rate is None or self.new_rate is None:
            return None
        return round(self.new_rate - self.old_rate, 4)

    @property
    def pct(self) -> Optional[float]:
        if self.old_rate in (None, 0) or self.new_rate is None:
            return None
        return round((self.new_rate - self.old_rate) / self.old_rate * 100, 2)

    @property
    def impact(self) -> Optional[float]:
        """Dollars a year at the volume given, or None when a side is missing."""
        if self.delta is None:
            return None
        return round(self.delta * self.volume, 2)

    @property
    def status(self) -> str:
        if self.old_rate is None:
            return ADDED
        if self.new_rate is None:
            return REMOVED
        if self.new_rate > self.old_rate:
            return INCREASED
        if self.new_rate < self.old_rate:
            return DECREASED
        return UNCHANGED

    @property
    def moved(self) -> bool:
        return self.status in (INCREASED, DECREASED, ADDED, REMOVED)


@dataclass
class Report:
    old_name: str
    new_name: str
    changes: List[Change] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)
    min_change: float = 0.0

    def counts(self) -> Dict[str, int]:
        counts = {ADDED: 0, REMOVED: 0, INCREASED: 0, DECREASED: 0, UNCHANGED: 0}
        for change in self.changes:
            counts[change.status] += 1
        return counts

    def net_impact(self) -> float:
        return round(sum(change.impact for change in self.changes if change.impact is not None), 2)

    def volume_weighted_pct(self) -> Optional[float]:
        old_value = 0.0
        delta_value = 0.0
        for change in self.changes:
            if change.delta is None or change.volume <= 0:
                continue
            old_value += (change.old_rate or 0.0) * change.volume
            delta_value += change.delta * change.volume
        if old_value == 0:
            return None
        return round(delta_value / old_value * 100, 2)

    def movers(self, min_change: float = 0.0) -> List[Change]:
        """Codes that moved by at least min_change percent, or that were added or dropped."""
        out = []
        for change in self.changes:
            if not change.moved:
                continue
            if change.status in (ADDED, REMOVED):
                out.append(change)
                continue
            pct = change.pct
            if pct is None or abs(pct) >= min_change:
                out.append(change)
        return out

    def by_impact(self) -> List[Change]:
        """Biggest dollar movement first, either direction, with no-volume rows last."""
        return sorted(
            self.changes,
            key=lambda c: (
                c.impact is None,
                -abs(c.impact or 0.0),
                c.code,
            ),
        )

    def total_rate_change(self) -> float:
        return round(sum(abs(change.delta) for change in self.changes if change.delta is not None), 2)


def compare(old: Schedule, new: Schedule, min_change: float = 0.0) -> Report:
    """Every code in either schedule, with its rate on both sides."""
    report = Report(old_name=old.name, new_name=new.name, min_change=min_change)
    report.problems = [f"{old.name}: {problem}" for problem in old.problems]
    report.problems += [f"{new.name}: {problem}" for problem in new.problems]
    report.problems += [f"{old.name}: code {code} repeated, the last rate wins" for code in old.duplicates]
    report.problems += [f"{new.name}: code {code} repeated, the last rate wins" for code in new.duplicates]

    for code in sorted(set(old.entries) | set(new.entries)):
        old_entry = old.get(code)
        new_entry = new.get(code)
        description = ""
        for entry in (new_entry, old_entry):
            if entry is not None and entry.description:
                description = entry.description
                break
        volume = 0.0
        for entry in (new_entry, old_entry):
            if entry is not None and entry.volume:
                volume = entry.volume
                break
        report.changes.append(
            Change(
                code=code,
                description=description,
                old_rate=old_entry.rate if old_entry else None,
                new_rate=new_entry.rate if new_entry else None,
                volume=volume,
            )
        )
    return report


def summary_line(report: Report) -> str:
    counts = report.counts()
    net = report.net_impact()
    direction = "up" if net > 0 else ("down" if net < 0 else "flat")
    weighted = report.volume_weighted_pct()
    weighted_text = f"{weighted:+.2f}% on volume" if weighted is not None else "no volume given"
    return (
        f"{len(report.changes)} codes: {counts[INCREASED]} up, {counts[DECREASED]} down, "
        f"{counts[ADDED]} added, {counts[REMOVED]} dropped, {counts[UNCHANGED]} unchanged; "
        f"net {direction} ${abs(net):,.2f} a year, {weighted_text}"
    )
