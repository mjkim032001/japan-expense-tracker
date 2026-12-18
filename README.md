# Japan Trip Expense Tracker

A command-line program that reads my Japan trip expenses from a CSV file in yen, converts them to US dollars using the live exchange rate from the [Frankfurter API](https://frankfurter.dev), totals them by category, and saves a JSON report. I pay with an American card, so my statement is in dollars, and I wanted to know what the trip costs in the currency I'm actually charged in.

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

The input CSV needs exactly this header, with one expense per row. The date is `YYYY-MM-DD`, and yen is a positive whole number. Amounts can be written the way they appear on Japanese receipts: `1180`, `1,180`, `¥1,180`, `￥1,180`, `1,180円` and `¥1,180円` all mean the same thing.

```
date,category,description,yen
2026-12-10,food,Gyukatsu Motomura,2110
2026-12-10,food,Sushi Komurasaki,"¥13,200"
```

An amount that contains a comma has to be in double quotes, as in the second row. Otherwise the comma splits it into two columns, and the program stops with a "too many columns" error instead of reading `1,180` as ¥1.

## Files

**project.py** holds the program. Two constants sit at the top: `EXPECTED_COLUMNS`, the header the CSV must have, and `URL`, the Frankfurter endpoint.

- `Expense` is a class for one row of the CSV. Each attribute is a property whose setter cleans and checks the value: it strips whitespace, lowercases the category, and refuses an empty date or category, or a yen amount that isn't a whole number greater than 0. Because the checks live in the setters, they apply both when an expense is created and whenever an attribute is changed later.
- `main()` checks the command-line arguments, loads the expenses, gets the rate, builds the report, writes the JSON file, and prints the summary. It's also the only place that handles errors and exits.
- `load_expenses(path)` opens the CSV, checks the header, and runs every row through `parse_expense`. If a row is bad, it raises a `ValueError` whose message starts with the row's line number in the file, so the problem is easy to find in an editor.
- `parse_expense(row)` takes one row from `csv.DictReader`, where every value is a string. It checks the yen amount with a regular expression, removes any yen sign, 円 and commas, converts it to an `int`, and returns an `Expense`.
- `to_usd(yen, rate)` converts a yen amount to dollars, rounded to the cent. It raises `ValueError` if the rate is 0 or below.
- `total_by(expenses, attribute)` adds up the yen for each value of one `Expense` attribute, such as `"category"` or `"date"`, using `getattr`. It only groups and adds; it doesn't sort.
- `total_by_category(expenses)` uses `total_by` and sorts the categories biggest first. Categories with equal totals stay in the order they first appear.
- `total_by_date(expenses)` uses `total_by` and sorts the days oldest first.
- `fetch_rate(date=None)` makes one request to Frankfurter and returns the yen-to-dollar rate along with the date that rate belongs to. With no date it gets the latest rate.
- `build_report(expenses, rate, rate_date)` returns a dict in the same shape as `report.json`: the rate used, the grand total, the totals per category with each category's percent of the total, the totals per day, and every expense, all in both currencies. Percents are calculated from the exact yen amounts and rounded to one decimal place, so they can add up to 99.9 or 100.1.

**test_project.py** tests the `Expense` class and `parse_expense`, `to_usd`, `total_by_category`, `total_by_date`, `build_report`, `fetch_rate` and `load_expenses` with pytest. Every test builds its own data, so they run offline. The `load_expenses` test writes small CSV files into pytest's `tmp_path`, a temporary folder made for each test, so it never touches the real `expenses.csv`. The `fetch_rate` test uses pytest's `monkeypatch` to replace `requests.get` with a fake that returns a fixed response and records what was sent, which checks that a date is only sent when one is given and that HTTP errors pass through to `main()`.

**expenses.csv** is the sample input: 12 expenses from a Tokyo and Hakone trip, dated December 10 to 16, 2026.

**report.json** is the output from running the program on that file on December 16, 2026.

**requirements.txt** lists `requests`, the only package `project.py` needs. `json`, `csv` and `sys` are part of Python's standard library, so they aren't listed. pytest is only needed for the tests, so install it separately if you want to run them.

**pyproject.toml** and **uv.lock** are uv's project files.

## Design decisions

**Only `fetch_rate` talks to the internet.** Every other function takes plain values and returns plain values, so the tests run offline in under a second. It also keeps API changes in one place: Frankfurter's v1 and v2 return rates in different shapes, and only `fetch_rate` needs to know which one it's reading.

**Frankfurter as the rate source.** It's free, needs no API key (so there's no secret to leak in a public repo, and nobody has to sign up to run this), and it covers JPY and USD.

**`Expense` stores only what's in the file.** It has no dollar amount and no rate, because the rate changes. Dollars are calculated separately, so the class never has to change when the rate logic does.

**Parsing and validating are separate jobs.** `parse_expense` turns text into values (`"¥2,110"` becomes `2110`). `Expense` decides whether those values are allowed. `Expense` raises `TypeError` if it gets the wrong type, which would mean a bug in my code, and `ValueError` for a bad value, which means bad data in the file.

**Amounts can be written the way receipts write them.** A regular expression accepts a whole number with or without thousands commas, with an optional `¥` or full-width `￥` before it and an optional 円 after it. Both together, as in `¥1,180円`, are allowed: the yen is written twice, but the amount is still clear. Only malformed numbers are rejected, such as `1,0`, `10,0000` or `12abc`, because there's no way to be sure what they were meant to be. Once the regex has matched, the text is guaranteed to be digits, so converting it with `int()` can't fail. Accepting commas creates one trap: an unquoted `1,180` in a CSV is read as two columns, `1` and `180`, and `1` is a valid amount. `csv.DictReader` stores leftover columns under the key `None`, so `parse_expense` rejects any row that has one, instead of quietly recording ¥1.

**A rate of 0 or below is rejected.** A rate like that can only come from a broken API response, and it would turn every amount into $0.00. `to_usd` refuses it, and `main()` reports `received an invalid exchange rate` instead of saving a wrong report.

**Functions raise errors; only `main()` exits.** A function that calls `sys.exit` is hard to test. Raising an exception lets the tests check it and lets `main()` choose the message the user sees.

**Yen stays whole; dollars are rounded once, straight from yen.** Yen has no smaller unit, so it's always an `int`. Each dollar figure is one yen amount times the rate, rounded to the cent once. I never add up rounded dollar amounts, because the rounding errors add up too. In my own data, at the December 16, 2026 rate of 0.006176, the 12 rounded lines add up to $342.82, but the yen total (55,510) converted once gives $342.83. The report treats the converted yen total as correct, because it's rounded only once. Python's `round()` also rounds exact halves to the even cent (`to_usd(1, 0.125)` gives `0.12`), which is at most one cent off.

**One function groups; separate functions sort.** Totals per category and totals per day use the same loop, so `total_by` does the grouping for both. It has no `if` for particular attributes, so a new grouping needs no changes to it. The sorting differs (biggest first for categories, oldest first for days), so each has its own small function, and `total_by_category` kept its name and its test. Dates sort correctly as plain text because they're in `YYYY-MM-DD` format.

**One rate for the whole trip.** It's one API call and simple to test. The trade-off is that real rates move during a trip; a rate per date is planned as a next step.

**A bad row stops the program.** It exits with the line number and the reason, such as `line 3: yen must be greater than 0, got 0`. A report that quietly skips an expense would be wrong without anyone noticing.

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
| An amount of 0 | `line 3: yen must be greater than 0, got 0` |
| An amount that isn't a number | `line 3: yen must be a whole number like 1180 or ¥1,180, got '12abc'` |
| An unquoted comma, so too many columns | `line 3: too many columns (amounts with commas need double quotes), got extra ['180']` |
| CSV not saved as UTF-8 | `save the CSV as UTF-8` |
| Only a header, no expenses | `no expenses found in expenses.csv` |
| No internet or API error | `check your internet connection` |
| The API returns a rate of 0 or below | `received an invalid exchange rate` |
| Can't write the output | `could not write report.json` |

## Limitations and next steps

- Frankfurter gives official reference rates. The card network converts at its own rate, so the report is a close estimate of the statement, not an exact match.
- Every expense uses the latest rate, not the rate on the day it was spent.
- Planned improvements: a rate for each expense's own date, using `Decimal` for exact rounding, and command-line options with `argparse`.