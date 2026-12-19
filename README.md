# Japan Trip Expense Tracker

A command-line program that reads my Japan trip expenses from a CSV file in yen, converts each one to US dollars using that day's exchange rate from the [Frankfurter API](https://frankfurter.dev), totals them by category and by day, and saves a JSON report. It can also check the total against a dollar budget. I pay with an American card, so my statement is in dollars, and I wanted to know what the trip costs in the currency I'm actually charged in.

## Usage

With uv:

```
uv run project.py expenses.csv
uv run project.py expenses.csv -o trip.json
uv run project.py expenses.csv --rate 0.0062
uv run project.py expenses.csv --budget 400
uv run project.py --help
uv run pytest
```

With pip:

```
pip install -r requirements.txt
python project.py expenses.csv
```

`-o` chooses where the report is saved (`report.json` if left out). `--rate` uses one fixed yen-to-dollar rate for every date instead of the live rates, so the program runs without internet. `--budget` sets a budget in dollars: the program says how much is left or how far over the trip went, and adds the budget to the report. The options can be combined in any order, and each one needs its value right after it.

Running it prints a short summary and writes the full report:

```
Grand total: $344.01
Biggest category: food
Report saved to report.json
```

With `--budget 400`, one more line follows:

```
Under budget: $55.99 left of $400.00
```

The input CSV needs exactly this header, with one expense per row. The date is `YYYY-MM-DD`, and yen is a positive whole number. Amounts can be written the way they appear on Japanese receipts: `1180`, `1,180`, `¥1,180`, `￥1,180`, `1,180円` and `¥1,180円` all mean the same thing.

```
date,category,description,yen
2026-12-10,food,Gyukatsu Motomura,2110
2026-12-10,food,Sushi Komurasaki,"¥13,200"
```

An amount that contains a comma has to be in double quotes, as in the second row. Otherwise the comma splits it into two columns, and the program stops with a "too many columns" error instead of reading `1,180` as ¥1.

## Files

**project.py** holds the program. Three constants sit at the top: `EXPECTED_COLUMNS`, the header the CSV must have, `URL`, the Frankfurter endpoint, and `CENT`, the `Decimal("0.01")` that dollar amounts are rounded to.

- `Expense` is a class for one row of the CSV. Each attribute is a property whose setter cleans and checks the value: it strips whitespace, lowercases the category, and refuses an empty date or category, or a yen amount that isn't a whole number greater than 0. Because the checks live in the setters, they apply both when an expense is created and whenever an attribute is changed later.
- `main()` reads the command-line options, loads the expenses, gets a rate for each date, builds the report, writes the JSON file, and prints the summary, plus the budget line when `--budget` is given. It's also the only place that handles errors and exits.
- `parse_args(argv=None)` defines the command-line options with `argparse` and returns them. With no list given it reads the real command line; tests pass a list instead.
- `positive_decimal(text)` is the type function for both `--rate` and `--budget`: it turns the typed text into a `Decimal` and rejects anything that isn't a finite number greater than 0. Its messages don't name an option, because argparse puts the option's name in front of them.
- `budget_message(total, budget)` returns the line printed for `--budget`: how much is left, how far over the total went, or that it landed exactly on the budget. It returns the text instead of printing it, so the test can compare strings.
- `load_expenses(path)` opens the CSV, checks the header, and runs every row through `parse_expense`. If a row is bad, it raises a `ValueError` whose message starts with the row's line number in the file, so the problem is easy to find in an editor.
- `parse_expense(row)` takes one row from `csv.DictReader`, where every value is a string. It checks the yen amount with a regular expression, removes any yen sign, 円 and commas, converts it to an `int`, and returns an `Expense`.
- `to_usd(yen, rate)` converts a yen amount to dollars as a `Decimal`, rounded to the cent with half-cents rounded up. It raises `ValueError` if the rate is 0 or below.
- `total_by(expenses, attribute)` adds up the yen for each value of one `Expense` attribute, such as `"category"` or `"date"`, using `getattr`. It only groups and adds; it doesn't sort.
- `total_by_category(expenses)` uses `total_by` and sorts the categories biggest first. Categories with equal totals stay in the order they first appear.
- `total_by_date(expenses)` uses `total_by` and sorts the days oldest first.
- `fetch_rate(date=None)` makes one request to Frankfurter and returns the yen-to-dollar rate, as a `Decimal`, along with the date that rate belongs to. With no date it gets the latest rate.
- `fetch_rates(dates)` calls `fetch_rate` once for each date, in date order, and returns a dict of `{date: rate}`.
- `build_report(expenses, rates)` converts each expense with its own date's rate and returns a dict in the same shape as `report.json`: the rate for each date, the grand total, the totals per category with each category's percent of the total, the totals per day, and every expense, all in both currencies. Percents are calculated from the exact yen amounts and rounded to one decimal place, so they can add up to 99.9 or 100.1.

**test_project.py** tests the `Expense` class and `parse_args`, `positive_decimal`, `budget_message`, `parse_expense`, `to_usd`, `total_by_category`, `total_by_date`, `build_report`, `fetch_rate`, `fetch_rates` and `load_expenses` with pytest. Every test builds its own data, so they run offline. The `load_expenses` test writes small CSV files into pytest's `tmp_path`, a temporary folder made for each test, so it never touches the real `expenses.csv`. The `fetch_rate` test uses pytest's `monkeypatch` to replace `requests.get` with a fake that returns a fixed response and records what was sent, which checks that a date is only sent when one is given and that HTTP errors pass through to `main()`. The `fetch_rates` test uses the same fake to check that each date is requested exactly once, in date order.

**expenses.csv** is the sample input: 12 expenses from a Tokyo and Hakone trip, dated December 10 to 16, 2026.

**report.json** is the output from running the program on that file. When `--budget` is given, the report also ends with a `budget` key.

**requirements.txt** lists `requests`, the only package `project.py` needs. `json`, `csv`, `sys`, `re`, `decimal` and `argparse` are part of Python's standard library, so they aren't listed. pytest is only needed for the tests, so install it separately if you want to run them.

**pyproject.toml** and **uv.lock** are uv's project files.

## Design decisions

**Only `fetch_rate` calls the API.** Every other function takes plain values and returns plain values, so the tests run offline in under a second. It also keeps API changes in one place: Frankfurter's v1 and v2 return rates in different shapes, and only `fetch_rate` needs to know which one it's reading.

**Frankfurter as the rate source.** It's free, needs no API key (so there's no secret to leak in a public repo, and nobody has to sign up to run this), and it covers JPY and USD.

**`Expense` stores only what's in the file.** It has no dollar amount and no rate, because the rate changes. Dollars are calculated separately, so the class never has to change when the rate logic does.

**Parsing and validating are separate jobs.** `parse_expense` turns text into values (`"¥2,110"` becomes `2110`). `Expense` decides whether those values are allowed. `Expense` raises `TypeError` if it gets the wrong type, which would mean a bug in my code, and `ValueError` for a bad value, which means bad data in the file.

**Amounts can be written the way receipts write them.** A regular expression accepts a whole number with or without thousands commas, with an optional `¥` or full-width `￥` before it and an optional 円 after it. Both together, as in `¥1,180円`, are allowed: the yen is written twice, but the amount is still clear. Only malformed numbers are rejected, such as `1,0`, `10,0000` or `12abc`, because there's no way to be sure what they were meant to be. Once the regex has matched, the text is guaranteed to be digits, so converting it with `int()` can't fail. Accepting commas creates one trap: an unquoted `1,180` in a CSV is read as two columns, `1` and `180`, and `1` is a valid amount. `csv.DictReader` stores leftover columns under the key `None`, so `parse_expense` rejects any row that has one, instead of quietly recording ¥1.

**A rate of 0 or below is rejected.** A rate like that can only come from a broken API response, and it would turn every amount into $0.00. `to_usd` refuses it, and `main()` reports `received an invalid exchange rate` instead of saving a wrong report.

**Functions raise errors; only `main()` exits.** A function that calls `sys.exit` is hard to test. Raising an exception lets the tests check it and lets `main()` choose the message the user sees.

**Each expense is converted once, and the totals are sums of those lines.** Yen has no smaller unit, so it's always an `int`. Each expense's dollar amount is its yen times its own day's rate, rounded to the cent once. The totals per category, per day and overall add up those rounded lines and are rounded to the cent at the end, so the report's total always matches its lines. This replaced an earlier design: with one rate for the whole trip, the program added up the yen and converted that total once, which avoided rounding drift. In my data at a single rate of 0.006176, the 12 rounded lines added up to $342.82 while the converted yen total was $342.83. With a different rate on each day there's no single rate to convert a total with, so adding up the lines is the only consistent option, and a cent of drift is the accepted cost. Exact half-cents round up (`to_usd(1, Decimal("0.125"))` gives `0.13`), the usual rule for money.

**Money is a `Decimal`, not a `float`.** A float stores numbers in binary, where values like 0.1 can't be written exactly, so adding many dollar amounts drifts: an earlier version produced a raw total of `342.82000000000005`. A `Decimal` stores decimal digits, so cents add up exactly and the rounding rule can be chosen. Money is converted at the edges only: the API's rate becomes a `Decimal` as soon as it arrives, through `str()` (a `Decimal` built straight from a float copies the float's error), and the report's `Decimal` values become plain JSON numbers only when the file is written, through `json.dump`'s `default=float`. Percents aren't money, so they stay floats.

**One function groups; separate functions sort.** Totals per category and totals per day use the same loop, so `total_by` does the grouping for both. It has no `if` for particular attributes, so a new grouping needs no changes to it. The sorting differs (biggest first for categories, oldest first for days), so each has its own small function, and `total_by_category` kept its name and its test. Dates sort correctly as plain text because they're in `YYYY-MM-DD` format.

**A rate for each day.** Real rates move during a trip, so each expense uses the rate for its own date. `fetch_rates` requests each unique date only once (12 expenses on 7 dates means 7 calls) and in sorted order. A set of dates has no fixed order in Python, so without sorting, the report's rates, and the test that checks them, would change order from run to run.

**Command-line options with `argparse`.** It generates `--help` and the usage line, and handles a missing or invalid argument with a one-line error, so the program has no hand-written argument checks. The output file is optional, with `report.json` as the default. `--rate` replaces the live rates with one fixed rate, which lets the program run offline and makes the math easy to check by hand (`--rate 0.01` turns yen into dollars by moving the decimal point). Its type function builds the `Decimal` from the typed text, so the rate is exact. A custom function is needed because argparse only turns `ValueError`, `TypeError` and `ArgumentTypeError` into clean error messages, and `Decimal` raises `InvalidOperation` for text like `abc`. It also rejects `inf` and `NaN`, which `Decimal` accepts but which aren't usable rates.

**The budget is a warning, not an error.** Going over budget isn't a problem with the data, so the program still saves the report and exits normally; it only says how far over the total went. The budget is compared with the rounded grand total, the same number printed on the line above, so the two lines always agree. It's added to the report only when one is given, so a report without a budget has no empty `budget` field. `--budget` reuses `positive_decimal`, so a budget of 0, a negative number or text gets the same one-line error as a bad `--rate`.

**A bad row stops the program.** It exits with the line number and the reason, such as `line 3: yen must be greater than 0, got 0`. A report that quietly skips an expense would be wrong without anyone noticing.

**Categories can be any word; the description is optional.** The program checks that the header has the right columns, but it doesn't limit which categories you use. The description isn't used in any calculation, so it may be empty.

**Both currencies on every line of the report**, so any conversion can be checked by hand.

**Explicit UTF-8 everywhere.** One expense, 茶のちもと, is in Japanese. Windows in Korea reads files as cp949 unless told otherwise, so both files are opened with `encoding="utf-8"`, and `json.dump` uses `ensure_ascii=False` so the Japanese text stays readable instead of turning into `\u` escape codes.

**A timeout on the request**, so a stuck connection ends with an error message instead of waiting forever.

**Check what you can, catch what you can't.** The header and an empty file are checked with `if` before they can cause trouble. Exceptions are only caught for things that can't be checked in advance, like a missing file, bad bytes, or the network.

## Error handling

Every failure ends with a short message instead of a traceback. For the command-line errors, argparse also prints the usage line above the message.

| Problem | Message |
| --- | --- |
| No CSV file given | `project.py: error: the following arguments are required: csv` |
| A `--rate` or `--budget` that isn't a number | `project.py: error: argument --rate: must be a number, got 'abc'` |
| A `--rate` or `--budget` of 0 or below | `project.py: error: argument --budget: must be a positive number, got '-5'` |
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

## Limitations

- Frankfurter gives official reference rates. The card network converts at its own rate, so the report is a close estimate of the statement, not an exact match.
- Frankfurter has no rates for future dates. If you ask for one, it returns its latest rate instead, under that rate's own date. The program doesn't warn about this, so it's only meant for days that have already passed.