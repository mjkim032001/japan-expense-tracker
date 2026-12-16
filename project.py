import requests
import json

class Expense:
    def __init__(self, date, category, description, yen):
        category = category.lower().strip()
        date = date.strip()

        if not date:
            raise ValueError(f"date cannot be empty, got {date!r}")
        if not category:
            raise ValueError(f"category cannot be empty, got {category!r}")
        
        if not isinstance(yen, int):
            raise TypeError(f"yen must be an int, got {yen!r}")
        elif yen <= 0:
            raise ValueError(f"yen must be greater than 0, got {yen!r}")
        
        self.date = date
        self.category = category
        self.description = description.strip()
        self.yen = yen


    def __str__(self):
        amount = f"¥{self.yen:,}"
        return f"{self.date} {self.category:<10} {self.description:<34} {amount:>7}"



def main():
    print("Hello from japan-expense-tracker!") 
    fetch_rate("2026-12-14")


def parse_expense(row):
    date = row["date"]
    category = row["category"]
    description = row["description"]
    yen = row["yen"]

    # checking yen is enough because a short row loses columns from the right, so yen is always the first to be None
    if yen is None:
        raise ValueError(f"yen is missing, got {yen!r}")

    try:
        yen = int(yen)
    except ValueError:
        raise ValueError(f"yen must be a whole number, got {yen!r}")

    return Expense(date, category, description, yen)


def to_usd(yen, rate):
    return round(yen * rate, 2)


def total_by_category(expenses):
    totals = {}
    for expense in expenses:
        totals[expense.category] = totals.get(expense.category, 0) + expense.yen

    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def fetch_rate(date=None):
    params = {"base": "jpy", "quotes": "usd"}
    if date:
        params["date"] = date
    response = requests.get("https://api.frankfurter.dev/v2/rates", params=params, timeout=5)
    response.raise_for_status()
    result = response.json()
    rate = result[0]['rate']
    rate_date = result[0]['date']
    return rate, rate_date


def build_report(expenses, rate, rate_date):
    total_yen = 0
    totals = total_by_category(expenses)
    by_category = {}
    expenses_list = []
    for name, yen in totals.items():
        total_yen += yen
        by_category[name] = {"yen": yen, "usd": to_usd(yen, rate)}

    for expense in expenses:
        expenses_list.append({
            "date": expense.date, 
            "category": expense.category, 
            "description": expense.description, 
            "yen": expense.yen, 
            "usd": to_usd(expense.yen, rate)
            })

    return {
        "rate": {"base": "JPY", "quote": "USD", "date": rate_date, "value": rate},
        "total": {"yen": total_yen, "usd": to_usd(total_yen, rate)},
        "by_category": by_category,
        "expenses": expenses_list
    }


if __name__ == "__main__":
    main()
