"""Command line: feefilediff old.csv new.csv."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__
from .compare import compare
from .render import build_html, render_csv, render_json, render_text
from .schedule import ScheduleError, load_schedule


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="feefilediff",
        description="Diff two fee schedules: rate changes, codes added or dropped, and the dollar impact at your volume.",
    )
    parser.add_argument("old", help="the schedule you have today (CSV with code and rate)")
    parser.add_argument("new", help="the schedule you are moving to (CSV with code and rate)")
    parser.add_argument("--min-change", dest="min_change", type=float, default=0.0,
                        help="only show codes that moved at least this percent (default: 0)")
    parser.add_argument("--top", type=int, default=20, help="rows in the text summary (default: 20)")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text", help="Output format (default: text)")
    parser.add_argument("--html", dest="html_path", help="Also write a single-file HTML dashboard here")
    parser.add_argument("--fail-on-drops", action="store_true",
                        help="Exit 1 if any code's rate went down or was dropped")
    parser.add_argument("--quiet", action="store_true", help="Print nothing on stdout (use with --html)")
    parser.add_argument("--version", action="version", version=f"feefilediff {__version__}")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.top < 0:
        parser.error("--top must not be negative")

    try:
        old = load_schedule(args.old)
        new = load_schedule(args.new)
    except (OSError, ScheduleError) as exc:
        print(f"feefilediff: {exc}", file=sys.stderr)
        return 2

    report = compare(old, new, min_change=args.min_change)

    if not args.quiet:
        if args.format == "json":
            print(render_json(report))
        elif args.format == "csv":
            sys.stdout.write(render_csv(report))
        else:
            print(render_text(report, top=args.top))

    if args.html_path:
        with open(args.html_path, "w", encoding="utf-8") as handle:
            handle.write(build_html(report))
        if not args.quiet:
            print(f"\nwrote {args.html_path}", file=sys.stderr)

    for problem in report.problems:
        print(f"feefilediff: {problem}", file=sys.stderr)

    if args.fail_on_drops:
        drops = [change for change in report.changes if change.status in ("decreased", "removed")]
        if drops:
            print(
                f"feefilediff: {len(drops)} code(s) went down or were dropped: "
                + ", ".join(change.code for change in drops[:10]),
                file=sys.stderr,
            )
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
