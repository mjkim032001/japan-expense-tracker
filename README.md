# Japan Trip Expense Tracker

A command-line program that reads my Japan trip expenses from a CSV file in yen, converts them to US dollars using the live exchange rate from the [Frankfurter API](https://frankfurter.dev), totals them by category, and saves a JSON report. I'm paying with an American card, so my statement will be in dollars, and I wanted to know what the trip costs in the currency I'm actually charged in.

## Usage

With uv:

```
uv run project.py expenses.csv report.json
uv run pytest
```

With pip:

```
pip install -r requirements.txt
python project.py expenses.csv report.json
```

Running it prints a short summary and writes the full report:

```
Grand total: $342.83
Biggest category: food
Report saved to report.json
```

The input CSV needs exactly this header, with one expense per row. The date is `YYYY-MM-DD`, and yen is a positive whole number with no commas:

```
date,category,description,yen
2026-12-21,food,Gyukatsu Motomura,2110
```

## Files

**project.py** holds the program. Two constants sit at the top: `EXPECTED_COLUMNS`, the header the CSV must have, and `URL`, the Frankfurter endpoint.

- `Expense` is a class for one row of the CSV. It strips whitespace, lowercases the category, and refuses bad data when it's created: an empty date or category, or a yen amount that isn't a whole number greater than 0.
- `main()` checks the command-line arguments, reads and checks the CSV, gets the rate, builds the report, writes the JSON file, and prints the summary. It's also the only place that handles errors and exits.
- `parse_expense(row)` takes one row from `csv.DictReader`, where every value is a string, converts yen to an `int`, and returns an `Expense`.
- `to_usd(yen, rate)` converts a yen amount to dollars, rounded to the cent.
- `total_by_category(expenses)` adds up the yen for each category and returns them biggest first. Categories with equal totals stay in the order they first appear.
- `fetch_rate(date=None)` makes one request to Frankfurter and returns the yen-to-dollar rate along with the date that rate belongs to. With no date it gets the latest rate.
- `build_report(expenses, rate, rate_date)` returns a dict in the same shape as `report.json`: the rate used, the grand total, the totals per category, and every expense, all in both currencies.

**test_project.py** tests `parse_expense`, `to_usd` and `total_by_category` with pytest. Every test builds its own data, so they run offline.

**expenses.csv** is the sample input: my planned expenses for a Tokyo and Hakone trip, December 21 to 28, 2026.

**report.json** is the output from running the program on that file on December 16, 2026.

**requirements.txt** lists `requests`, the only package `project.py` needs. `json`, `csv` and `sys` are part of Python's standard library, so they aren't listed. pytest is only needed for the tests, so install it separately if you want to run them.

**pyproject.toml** and **uv.lock** are uv's project files.

## Design decisions

**Only `fetch_rate` talks to the internet.** Every other function takes plain values and returns plain values, so the tests run offline in under a second. It also keeps API changes in one place: Frankfurter's v1 and v2 return rates in different shapes, and only `fetch_rate` needs to know which one it's reading.

**Frankfurter as the rate source.** It's free, needs no API key (so there's no secret to leak in a public repo, and nobody has to sign up to run this), and it covers JPY and USD.

**`Expense` stores only what's in the file.** It has no dollar amount and no rate, because the rate changes. Dollars are calculated separately, so the class never has to change when the rate logic does.

**Parsing and validating are separate jobs.** `parse_expense` turns text into values (`"2110"` becomes `2110`). `Expense` decides whether those values are allowed. `Expense` raises `TypeError` if it gets the wrong type, which would mean a bug in my code, and `ValueError` for a bad value, which means bad data in the file.

**Functions raise errors; only `main()` exits.** A function that calls `sys.exit` is hard to test. Raising an exception lets the tests check it and lets `main()` choose the message the user sees.

**Yen stays whole; dollars are rounded once, straight from yen.** Yen has no smaller unit, so it's always an `int`. Each dollar figure is one yen amount times the rate, rounded to the cent once. I never add up rounded dollar amounts, because the rounding errors add up too. In my own data, the 12 rounded lines add up to $342.82, but the yen total (55,510) converted once gives $342.83. The report treats the converted yen total as correct, because it's rounded only once. Python's `round()` also rounds exact halves to the even cent (`to_usd(1, 0.125)` gives `0.12`), which is at most one cent off.

**One rate for the whole trip.** It's one API call and simple to test. The trade-off is that real rates move during a trip; a rate per date is planned as a next step.

**A bad row stops the program.** It exits with the line number and the reason, such as `line 3: yen must be greater than 0, got -500`. A report that quietly skips an expense would be wrong without anyone noticing.

**Categories can be any word; the description is optional.** The program checks that the header has the right columns, but it doesn't limit which categories you use. The description isn't used in any calculation, so it may be empty.

**Both currencies on every line of the report**, so any conversion can be checked by hand.

**Explicit UTF-8 everywhere.** One expense, 茶のちもと, is in Japanese. Windows in Korea reads files as cp949 unless told otherwise, so both files are opened with `encoding="utf-8"`, and `json.dump` uses `ensure_ascii=False` so the Japanese text stays readable instead of turning into `\u` escape codes.

**A timeout on the request**, so a stuck connection ends with an error message instead of waiting forever.

**Check what you can, catch what you can't.** The header and an empty file are checked with `if` before they can cause trouble. Exceptions are only caught for things that can't be checked in advance, like a missing file, bad bytes, or the network.

## Error handling

Every failure ends with one line instead of a traceback:

| Problem | Message |
| --- | --- |
| Wrong number of arguments | `Usage: project.py expenses.csv report.json` |
| Input file missing | `file not found: expenses.csv` |
| Wrong header | `expected: [...], received: [...]` |
| A bad row | `line 3: yen must be greater than 0, got -500` |
| CSV not saved as UTF-8 | `save the CSV as UTF-8` |
| Only a header, no expenses | `no expenses found in expenses.csv` |
| No internet or API error | `check your internet connection` |
| Can't write the output | `could not write report.json` |

## Limitations and next steps

- Frankfurter gives official reference rates. Card networks use their own rate, and some cards add a foreign transaction fee, so the report is a close estimate of the statement, not an exact match.
- Every expense uses today's rate. For dates in the future, Frankfurter returns the latest rate it has, under that rate's own date.
- Planned improvements: a rate for each expense's own date, an optional card fee percentage, accepting amounts written like `¥1,180`, using `Decimal` for exact rounding, and an offline test for `fetch_rate`.