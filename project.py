import requests
import json
import sys
import csv
import re


EXPECTED_COLUMNS = ["date", "category", "description", "yen"]
URL = "https://api.frankfurter.dev/v2/rates"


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
    if len(sys.argv) != 3:
        sys.exit("Usage: project.py expenses.csv report.json")

    try:
        expenses = load_expenses(sys.argv[1])
    except FileNotFoundError:
        sys.exit(f"file not found: {sys.argv[1]}")
    except UnicodeDecodeError:
        sys.exit("save the CSV as UTF-8")
    except ValueError as e:
        sys.exit(str(e))

    if not expenses:
        sys.exit(f"no expenses found in {sys.argv[1]}")

    dates = {e.date for e in expenses}
    try:
        rates = fetch_rates(dates)
    except requests.RequestException:
        sys.exit("check your internet connection")

    try:
        report = build_report(expenses, rates)
    except ValueError:
        sys.exit("received an invalid exchange rate")

    try:
        with open(sys.argv[2], "w", encoding="utf-8") as json_file:
            json.dump(report, json_file, indent=4, ensure_ascii=False)
    except OSError:
        sys.exit(f"could not write {sys.argv[2]}")

    print(
        f"Grand total: ${report['total']['usd']:,.2f}\nBiggest category: {list(report['by_category'])[0]}\nReport saved to {sys.argv[2]}"
    )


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
    return round(yen * rate, 2)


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
    return result[0]["rate"], result[0]["date"]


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
        item["usd"] = round(item["usd"], 2)

    for item in by_date.values():
        item["usd"] = round(item["usd"], 2)

    return {
        "rates": {"base": "JPY", "quote": "USD", "by_date": rates},
        "total": {"yen": total_yen, "usd": round(total_usd, 2)},
        "by_category": by_category,
        "by_date": by_date,
        "expenses": expenses_list,
    }


if __name__ == "__main__":
    main()
