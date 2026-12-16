from project import parse_expense, to_usd, total_by_category, Expense, build_report
import pytest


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
                None: ["000"]
            }
        )



def test_to_usd():
    assert to_usd(1000, 0.01) == 10.0
    assert to_usd(1, 0.125) == 0.12
    assert to_usd(1180, 0.006188) == 7.3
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

    ...