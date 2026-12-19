import requests
import json
import sys
import csv
import re
import argparse

from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

EXPECTED_COLUMNS = ["date", "category", "description", "yen"]
URL = "https://api.frankfurter.dev/v2/rates"
CENT = Decimal("0.01")


class Expense:
    def __init__(self, date, category, description, yen):
        self.date = date
        self.category = category
        self.description = description
        self.yen = yen

    @property
    def date(self):
        return self._date

    @date.setter
    def date(self, value):
        value = value.strip()
        if not value:
            raise ValueError(f"date cannot be empty, got {value!r}")
        self._date = value

    @property
    def category(self):
        return self._category

    @category.setter
    def category(self, value):
        value = value.lower().strip()
        if not value:
            raise ValueError(f"category cannot be empty, got {value!r}")
        self._category = value

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = value.strip()

    @property
    def yen(self):
        return self._yen

    @yen.setter
    def yen(self, value):
        if not isinstance(value, int):
            raise TypeError(f"yen must be an int, got {value!r}")
        elif value <= 0:
            raise ValueError(f"yen must be greater than 0, got {value!r}")
        self._yen = value


def main():
    args = parse_args()
    try:
        expenses = load_expenses(args.csv)
    except FileNotFoundError:
        sys.exit(f"file not found: {args.csv}")
    except UnicodeDecodeError:
        sys.exit("save the CSV as UTF-8")
    except ValueError as e:
        sys.exit(str(e))

    if not expenses:
        sys.exit(f"no expenses found in {args.csv}")

    dates = {e.date for e in expenses}
    if args.rate is not None:
        rates = {date: args.rate for date in sorted(dates)}
    else:
        try:
            rates = fetch_rates(dates)
        except requests.RequestException:
            sys.exit("check your internet connection")

    try:
        report = build_report(expenses, rates)
    except ValueError:
        sys.exit("received an invalid exchange rate")

    if args.budget is not None:
        report["budget"] = args.budget

    try:
        with open(args.output, "w", encoding="utf-8") as json_file:
            json.dump(report, json_file, indent=4, ensure_ascii=False, default=float)
    except OSError:
        sys.exit(f"could not write {args.output}")

    print(
        f"Grand total: ${report['total']['usd']:,.2f}\nBiggest category: {list(report['by_category'])[0]}\nReport saved to {args.output}"
    )

    if args.budget is not None:
        print(budget_message(report["total"]["usd"], args.budget))


def budget_message(total, budget):
    if total < budget:
        return f"Under budget: ${budget - total:,.2f} left of ${budget:,.2f}"
    elif total > budget:
        return f"Over budget by ${total - budget:,.2f} (budget ${budget:,.2f})"
    else:
        return f"Spent ${total:,.2f} of ${budget:,.2f}"


def positive_decimal(text):
    try:
        result = Decimal(text)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"must be a number, got {text!r}")

    if not result.is_finite() or result <= 0:
        raise argparse.ArgumentTypeError(f"must be a positive number, got {text!r}")
    return result


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="A command-line program that converts my Japan trip expenses from yen to US dollars"
    )
    parser.add_argument("csv", help="CSV file of expenses in yen")
    parser.add_argument(
        "-o",
        "--output",
        default="report.json",
        help="JSON file to write the report to (default: %(default)s)",
    )
    parser.add_argument(
        "--rate",
        type=positive_decimal,
        help="use this fixed JPY-to-USD rate for every date instead of fetching live rates (works offline)",
    )
    parser.add_argument(
        "--budget",
        type=positive_decimal,
        help="warn if the dollar total goes over this amount",
    )
    return parser.parse_args(argv)


def load_expenses(path):
    expenses = []
    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(
                f"expected: {EXPECTED_COLUMNS}, received: {reader.fieldnames}"
            )
        for n, row in enumerate(reader, start=2):
            try:
                expenses.append(parse_expense(row))
            except ValueError as e:
                raise ValueError(f"line {n}: {e}")
    return expenses


def parse_expense(row):
    date = row["date"]
    category = row["category"]
    description = row["description"]
    yen = row["yen"]

    if None in row:
        raise ValueError(
            f"too many columns (amounts with commas need double quotes), got extra {row[None]!r}"
        )

    # checking yen is enough because a short row loses columns from the right,
    # so yen is always the first to be None
    if yen is None:
        raise ValueError(f"yen is missing, got {yen!r}")

    if matches := re.fullmatch(r"[¥￥]?(\d+|\d{1,3}(?:,\d{3})+)円?", yen.strip()):
        yen = int(matches.group(1).replace(",", ""))
    else:
        raise ValueError(f"yen must be a whole number like 1180 or ¥1,180, got {yen!r}")

    return Expense(date, category, description, yen)


def to_usd(yen, rate):
    if rate <= 0:
        raise ValueError(f"rate must be greater than 0, got {rate!r}")
    return (yen * rate).quantize(CENT, rounding=ROUND_HALF_UP)


def total_by(expenses, attribute):
    totals = {}
    for expense in expenses:
        attr = getattr(expense, attribute)
        totals[attr] = totals.get(attr, 0) + expense.yen
    return totals


def total_by_category(expenses):
    totals = total_by(expenses, "category")
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def total_by_date(expenses):
    totals = total_by(expenses, "date")
    return dict(sorted(totals.items(), key=lambda item: item[0]))


def fetch_rates(dates):
    rates = {}
    for date in sorted(dates):
        rate, _ = fetch_rate(date)
        rates[date] = rate
    return rates


def fetch_rate(date=None):
    params = {"base": "jpy", "quotes": "usd"}
    if date:
        params["date"] = date
    response = requests.get(URL, params=params, timeout=5)
    response.raise_for_status()
    result = response.json()
    return Decimal(str(result[0]["rate"])), result[0]["date"]


def build_report(expenses, rates):
    total_yen = 0
    total_usd = 0
    totals_category = total_by_category(expenses)
    totals_date = total_by_date(expenses)
    by_category = {}
    by_date = {}
    expenses_list = []

    for expense in expenses:
        expenses_list.append(
            {
                "date": expense.date,
                "category": expense.category,
                "description": expense.description,
                "yen": expense.yen,
                "usd": to_usd(expense.yen, rates[expense.date]),
            }
        )

    for name, yen in totals_category.items():
        by_category[name] = {"yen": yen, "usd": 0}

    for date, yen in totals_date.items():
        by_date[date] = {"yen": yen, "usd": 0}

    for e in expenses_list:
        category = e["category"]
        by_category[category]["usd"] += e["usd"]
        date = e["date"]
        by_date[date]["usd"] += e["usd"]
        total_usd += e["usd"]
        total_yen += e["yen"]

    for item in by_category.values():
        item["percent"] = round(item["yen"] / total_yen * 100, 1)

    return {
        "rates": {"base": "JPY", "quote": "USD", "by_date": rates},
        "total": {"yen": total_yen, "usd": total_usd},
        "by_category": by_category,
        "by_date": by_date,
        "expenses": expenses_list,
    }


if __name__ == "__main__":
    main()
