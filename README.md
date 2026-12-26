# feefilediff

**Two fee schedules in. One number out: what this renewal does to your revenue.**

Point it at the contract you have and the one you are being offered. It gives you every code's old and new rate, the change and the percentage, the codes that were added or dropped, and the dollars a year at your own volume. Terminal, JSON, CSV, or a single-file dashboard.

Built by **Codifyre AI**. Python 3.9+, standard library only.

---

## Why

A renewal packet is a spreadsheet with hundreds of rows and one question hiding in it: does this deal pay me more or less than the one I have? Eyeballing a rate column does not answer that, because a 5% rise on a code you bill twice a month is not the same as a 9% cut on the one you bill four thousand times. feefilediff joins the two files on the code, multiplies every change by your volume, and puts the movers in order of dollars.

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-feefilediff.git
cd codifyre-ai-feefilediff

python3 examples/make_example.py
python3 -m feefilediff examples/schedule_2026.csv examples/schedule_2027.csv
```

```
feefilediff 1.0.0
old: examples/schedule_2026.csv
new: examples/schedule_2027.csv
20 codes: 7 up, 5 down, 2 added, 2 dropped, 4 unchanged; net down $15,020.00 a year, -0.72% on volume

code              old        new     change       pct   volume       impact  status
-----------------------------------------------------------------------------------
99214         $130.00    $118.00    -$12.00    -9.23%    3,980  -$47,760.00  down
99213          $92.00     $96.00     +$4.00    +4.35%    5,120  +$20,480.00  up
99203         $112.00    $118.00     +$6.00    +5.36%      980   +$5,880.00  up
99385         $142.00    $148.00     +$6.00    +4.23%      760   +$4,560.00  up
80053          $16.00     $15.00     -$1.00    -6.25%    3,900   -$3,900.00  down
99396         $168.00    $172.00     +$4.00    +2.38%      890   +$3,560.00  up
99204         $168.00    $176.00     +$8.00    +4.76%      410   +$3,280.00  up
36415          $12.00     $11.50     -$0.50    -4.17%    6,400   -$3,200.00  down
... 8 more
```

Dashboard, one self-contained file, light by default with a dark toggle:

```bash
python3 -m feefilediff examples/schedule_2026.csv examples/schedule_2027.csv --html report.html
```

A contract-review gate that fails when anything goes backwards:

```bash
python3 -m feefilediff current.csv renewal.csv --fail-on-drops --min-change 2
```

## The schedules

Both files need `code` and `rate`. Everything else is optional.

| column | required | meaning |
| --- | --- | --- |
| `code` | yes | CPT, HCPCS, revenue code, or your own SKU; matched case-insensitively |
| `rate` | yes | the allowed amount; `$1,234.56` and `(12.00)` both parse |
| `description` | no | carried into the report; the new file wins when both have one |
| `volume` | no | how many you bill a year; without it you get rates, not dollars |

A code that appears in only one file is reported as added or dropped rather than as a change, because a missing row is the change.

## What you get

- **Net a year**: the sum of every rate change times its volume, and the same thing as a percentage of the old paid amount on the codes that moved.
- **The movers**, ordered by the size of the dollar movement in either direction, with old rate, new rate, change, percent, volume, impact and status.
- **Added and dropped** codes, which never hide behind a percentage threshold.
- **Unchanged** codes listed separately, so you can see what the renewal left alone.
- Notes for anything odd in either file: a repeated code (the last rate wins), a row with no code, a rate that will not parse.

## Options

```
feefilediff OLD.csv NEW.csv
  --min-change PCT      only show codes that moved at least this much (added and dropped always show)
  --top N               rows in the text summary (default 20)
  --format text|json|csv
  --html PATH           also write the dashboard
  --fail-on-drops       exit 1 if any code went down or was dropped
  --quiet               no stdout (pair with --html)
  --version
```

Exit codes: `0` fine, `1` drops found with `--fail-on-drops`, `2` bad input.

## Reading the numbers honestly

- Impact is the rate change times the volume on the row. It is a year only if the volume is a year.
- Volume comes from the new file when it is there, then from the old one, so you do not have to repeat it in both.
- A code with no rate on one side has no impact figure, only a status. That is deliberate: an added code has no baseline to be a change from.
- The percentage is blank when the old rate was zero, because there is no honest percentage to give.
- Rates are compared as they are written. If one file is per unit and the other is per case, this will faithfully compare the wrong things; normalise first.

## Layout

```
feefilediff/
  schedule.py   CSV in, rates out, with problems reported not swallowed
  compare.py    the join, the deltas, the impact, the ordering
  render.py     text, JSON, CSV, single-file HTML dashboard
  cli.py        the command line
tests/          82 tests
examples/       make_example.py writes a 2026 contract and a 2027 renewal
```

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

82 tests: rate and volume parsing including parentheses and dollar signs, duplicate codes, missing columns, every status, impact and percentage maths, the volume-weighted figure, ordering by dollar movement, threshold filtering, all three renderers, HTML escaping, and the CLI including each exit code.

## License

MIT, Copyright (c) 2026 Yogesh Ramasubbu.
