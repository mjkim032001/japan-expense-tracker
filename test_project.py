from project import (
    parse_expense,
    to_usd,
    total_by_category,
    Expense,
    build_report,
    fetch_rate,
    load_expenses,
    total_by_date,
    fetch_rates,
    positive_decimal,
    parse_args,
    budget_message,
)
import pytest
import requests
import argparse
from decimal import Decimal


def test_parse_expense():
    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": "abc",
            }
        )

    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": "0",
            }
        )

    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": "-500",
            }
        )

    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": "",
            }
        )

    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": None,
            }
        )

    e = parse_expense(
        {
            "date": "2026-12-15",
            "category": "Food   ",
            "description": "mcdonalds",
            "yen": "1300",
        }
    )
    assert e.yen == 1300
    assert e.category == "food"
    assert e.date == "2026-12-15"
    assert e.description == "mcdonalds"

    e = parse_expense(
        {
            "date": "2026-12-15",
            "category": "Food   ",
            "description": "mcdonalds",
            "yen": "¥1,180",
        }
    )
    assert e.yen == 1180

    e = parse_expense(
        {
            "date": "2026-12-15",
            "category": "Food   ",
            "description": "mcdonalds",
            "yen": "￥1,180",
        }
    )
    assert e.yen == 1180

    e = parse_expense(
        {
            "date": "2026-12-15",
            "category": "Food   ",
            "description": "mcdonalds",
            "yen": "1,180円",
        }
    )
    assert e.yen == 1180

    e = parse_expense(
        {
            "date": "2026-12-15",
            "category": "Food   ",
            "description": "mcdonalds",
            "yen": "¥1,180円",
        }
    )
    assert e.yen == 1180

    e = parse_expense(
        {
            "date": "2026-12-15",
            "category": "Food   ",
            "description": "mcdonalds",
            "yen": "1,000,000",
        }
    )
    assert e.yen == 1000000

    e = parse_expense(
        {
            "date": "2026-12-15",
            "category": "Food   ",
            "description": "mcdonalds",
            "yen": " 1,180 ",
        }
    )
    assert e.yen == 1180

    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": "1,0",
            }
        )

    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": "12abc",
            }
        )

    with pytest.raises(ValueError):
        parse_expense(
            {
                "date": "2026-12-15",
                "category": "food",
                "description": "mcdonalds",
                "yen": "10",
                None: ["000"],
            }
        )


def test_to_usd():
    assert to_usd(1000, Decimal("0.01")) == Decimal("10.0")
    assert to_usd(1, Decimal("0.125")) == Decimal("0.13")
    assert to_usd(1180, Decimal("0.006188")) == Decimal("7.3")
    with pytest.raises(ValueError):
        to_usd(100, 0)
    with pytest.raises(ValueError):
        to_usd(100, -0.01)


def test_total_by_category():
    a = Expense("2026-12-13", "food", "", 300)
    b = Expense("2026-12-13", "food", "", 200)
    c = Expense("2026-12-13", "transport", "", 700)
    d = Expense("2026-12-13", "transport", "", 300)
    e = Expense("2026-12-13", "activity", "", 200)

    result = total_by_category([a, d, e])
    assert list(result.items()) == [
        ("food", 300),
        ("transport", 300),
        ("activity", 200),
    ]
    result = total_by_category([a, b, c, d, e])
    assert list(result.items()) == [
        ("transport", 1000),
        ("food", 500),
        ("activity", 200),
    ]
    assert total_by_category([]) == {}


def test_build_report():
    expenses = [
        Expense("2026-12-10", "transport", "Airport limousine bus NRT to hotel", 3600),
        Expense("2026-12-10", "food", "Gyukatsu Motomura", 2110),
        Expense("2026-12-10", "food", "Sushi Komurasaki", 13200),
        Expense("2026-12-11", "food", "Ginza Oborodzuki", 1400),
        Expense("2026-12-11", "activity", "teamLab Planets", 5200),
        Expense("2026-12-11", "activity", "Tokyo DisneySea after 5", 6600),
        Expense("2026-12-12", "food", "Butagumi", 2900),
        Expense("2026-12-12", "food", "Yoroniku", 13300),
        Expense("2026-12-13", "transport", "Romancecar Shinjuku to Hakone", 1150),
        Expense("2026-12-14", "food", "茶のちもと", 1300),
        Expense("2026-12-15", "transport", "Romancecar Hakone to Shinjuku", 1150),
        Expense("2026-12-16", "transport", "Airport limousine bus hotel to NRT", 3600),
    ]

    report = build_report(
        expenses,
        {
            "2026-12-10": Decimal("0.006176"),
            "2026-12-11": Decimal("0.006176"),
            "2026-12-12": Decimal("0.006176"),
            "2026-12-13": Decimal("0.006176"),
            "2026-12-14": Decimal("0.006176"),
            "2026-12-15": Decimal("0.006176"),
            "2026-12-16": Decimal("0.006176"),
        },
    )

    assert report["rates"] == {
        "base": "JPY",
        "quote": "USD",
        "by_date": {
            "2026-12-10": Decimal("0.006176"),
            "2026-12-11": Decimal("0.006176"),
            "2026-12-12": Decimal("0.006176"),
            "2026-12-13": Decimal("0.006176"),
            "2026-12-14": Decimal("0.006176"),
            "2026-12-15": Decimal("0.006176"),
            "2026-12-16": Decimal("0.006176"),
        },
    }
    assert report["total"] == {"yen": 55510, "usd": Decimal("342.82")}
    assert list(report["by_category"].items()) == [
        ("food", {"yen": 34210, "usd": Decimal("211.28"), "percent": 61.6}),
        ("activity", {"yen": 11800, "usd": Decimal("72.88"), "percent": 21.3}),
        ("transport", {"yen": 9500, "usd": Decimal("58.66"), "percent": 17.1}),
    ]
    assert len(report["expenses"]) == 12
    assert report["expenses"][0] == {
        "date": "2026-12-10",
        "category": "transport",
        "description": "Airport limousine bus NRT to hotel",
        "yen": 3600,
        "usd": Decimal("22.23"),
    }
    assert list(report["by_date"].items()) == [
        ("2026-12-10", {"yen": 18910, "usd": Decimal("116.78")}),
        ("2026-12-11", {"yen": 13200, "usd": Decimal("81.53")}),
        ("2026-12-12", {"yen": 16200, "usd": Decimal("100.05")}),
        ("2026-12-13", {"yen": 1150, "usd": Decimal("7.1")}),
        ("2026-12-14", {"yen": 1300, "usd": Decimal("8.03")}),
        ("2026-12-15", {"yen": 1150, "usd": Decimal("7.1")}),
        ("2026-12-16", {"yen": 3600, "usd": Decimal("22.23")}),
    ]

    # with a rate per date, the total is the sum of the rounded lines
    assert sum(e["usd"] for e in report["expenses"]) == report["total"]["usd"]

    with pytest.raises(ValueError):
        build_report(
            expenses,
            {
                "2026-12-10": Decimal("0"),
                "2026-12-11": Decimal("0.006176"),
                "2026-12-12": Decimal("0.006176"),
                "2026-12-13": Decimal("0.006176"),
                "2026-12-14": Decimal("0.006176"),
                "2026-12-15": Decimal("0.006176"),
                "2026-12-16": Decimal("0.006176"),
            },
        )


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return [{"date": "2026-12-16", "base": "JPY", "quote": "USD", "rate": 0.006176}]


class FakeResponse1:
    def raise_for_status(self):
        raise requests.HTTPError

    def json(self):
        return [{"date": "2026-12-16", "base": "JPY", "quote": "USD", "rate": 0.006176}]


def fake_get(url, **kwargs):
    return FakeResponse()


def another_get(url, **kwargs):
    return FakeResponse1()


def test_fetch_rate(monkeypatch):
    monkeypatch.setattr(requests, "get", fake_get)
    assert fetch_rate() == (Decimal("0.006176"), "2026-12-16")

    sent = []

    def recording_get(url, **kwargs):
        sent.append(kwargs["params"])
        return FakeResponse()

    monkeypatch.setattr(requests, "get", recording_get)
    fetch_rate("2026-12-12")
    assert sent[0]["date"] == "2026-12-12"
    fetch_rate()
    assert "date" not in sent[1]

    monkeypatch.setattr(requests, "get", another_get)
    with pytest.raises(requests.HTTPError):
        fetch_rate()


def test_load_expenses(tmp_path):
    file = tmp_path / "expenses.csv"
    file.write_text(
        "date,category,description,yen\n2026-12-10,transport,Airport limousine bus NRT to hotel,3600\n2026-12-10,food,Gyukatsu Motomura,2110",
        encoding="utf-8",
    )
    expenses = load_expenses(file)
    assert len(expenses) == 2
    assert expenses[0].date == "2026-12-10"
    assert expenses[0].category == "transport"
    assert expenses[0].description == "Airport limousine bus NRT to hotel"
    assert expenses[0].yen == 3600

    file.write_text(
        "date,category,description,yen\n2026-12-10,transport,Airport limousine bus NRT to hotel,3600\n2026-12-10,food,Gyukatsu Motomura,",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="line 3"):
        load_expenses(file)

    file.write_text(
        "date,cat,description,yen\n2026-12-10,transport,Airport limousine bus NRT to hotel,3600\n2026-12-10,food,Gyukatsu Motomura,",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="expected"):
        load_expenses(file)

    file.write_text(
        'date,category,description,yen\n2026-12-10,transport,Airport limousine bus NRT to hotel,"¥13,200"',
        encoding="utf-8",
    )
    expenses = load_expenses(file)
    assert expenses[0].yen == 13200


def test_total_by_date():
    a = Expense("2026-12-11", "food", "", 300)
    b = Expense("2026-12-11", "food", "", 200)
    c = Expense("2026-12-12", "transport", "", 700)
    d = Expense("2026-12-14", "transport", "", 300)
    e = Expense("2026-12-15", "activity", "", 200)

    result = total_by_date([a, c, d])
    assert list(result.items()) == [
        ("2026-12-11", 300),
        ("2026-12-12", 700),
        ("2026-12-14", 300),
    ]
    result = total_by_date([a, b, c])
    assert list(result.items()) == [("2026-12-11", 500), ("2026-12-12", 700)]
    result = total_by_date([e, d, c])
    assert list(result.items()) == [
        ("2026-12-12", 700),
        ("2026-12-14", 300),
        ("2026-12-15", 200),
    ]
    result = total_by_date([c, b, a])
    assert list(result.items()) == [("2026-12-11", 500), ("2026-12-12", 700)]
    assert total_by_date([]) == {}


def test_expense():
    a = Expense("2026-12-11", " Food ", "", 300)
    with pytest.raises(ValueError):
        a.yen = -5
    assert a.category == "food"

    a.category = " Drinks "
    assert a.category == "drinks"


def test_fetch_rates(monkeypatch):
    sent = []

    def recording_get(url, **kwargs):
        sent.append(kwargs["params"])
        return FakeResponse()

    monkeypatch.setattr(requests, "get", recording_get)
    by_date = fetch_rates({"2026-12-11", "2026-12-12", "2026-12-13"})

    assert len(sent) == 3
    assert by_date == {
        "2026-12-11": Decimal("0.006176"),
        "2026-12-12": Decimal("0.006176"),
        "2026-12-13": Decimal("0.006176"),
    }
    assert list(by_date) == ["2026-12-11", "2026-12-12", "2026-12-13"]
    assert list(by_date) == [item["date"] for item in sent]


def test_positive_decimal():
    assert positive_decimal("0.0062") == Decimal("0.0062")

    with pytest.raises(argparse.ArgumentTypeError):
        positive_decimal("abc")

    with pytest.raises(argparse.ArgumentTypeError):
        positive_decimal("0")

    with pytest.raises(argparse.ArgumentTypeError):
        positive_decimal("-1")

    with pytest.raises(argparse.ArgumentTypeError):
        positive_decimal("inf")

    with pytest.raises(argparse.ArgumentTypeError):
        positive_decimal("NaN")


def test_parse_args():
    args = parse_args(["expenses.csv"])
    assert args.csv == "expenses.csv"
    assert args.output == "report.json"
    assert args.rate is None
    assert args.budget is None

    args = parse_args(
        ["expenses.csv", "-o", "trip.json", "--rate", "0.0062", "--budget", "400"]
    )
    assert args.output == "trip.json"
    assert args.rate == Decimal("0.0062")
    assert args.budget == Decimal("400")

    with pytest.raises(SystemExit):
        parse_args([])

    with pytest.raises(SystemExit):
        parse_args(["expenses.csv", "--rate", "abc"])


def test_budget_message():
    assert (
        budget_message(Decimal("342.82"), Decimal("400"))
        == "Under budget: $57.18 left of $400.00"
    )
    assert (
        budget_message(Decimal("342.82"), Decimal("300"))
        == "Over budget by $42.82 (budget $300.00)"
    )
    assert (
        budget_message(Decimal("342.82"), Decimal("342.82"))
        == "Spent $342.82 of $342.82"
    )
    assert (
        budget_message(Decimal("342.82"), Decimal("1500"))
        == "Under budget: $1,157.18 left of $1,500.00"
    )
