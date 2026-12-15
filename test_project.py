from project import parse_expense
import pytest

def test_parse_expense():
    with pytest.raises(ValueError):
        parse_expense({"date": "2026-12-15", "category": "food", "description": "mcdonalds", "yen": "abc"})

    with pytest.raises(ValueError):
        parse_expense({"date": "2026-12-15", "category": "food", "description": "mcdonalds", "yen": "0"})

    with pytest.raises(ValueError):
        parse_expense({"date": "2026-12-15", "category": "food", "description": "mcdonalds", "yen": "-500"})

    with pytest.raises(ValueError):
        parse_expense({"date": "2026-12-15", "category": "food", "description": "mcdonalds", "yen": ""})

    with pytest.raises(ValueError):
        parse_expense({"date": "2026-12-15", "category": "food", "description": "mcdonalds", "yen": None})

    e = parse_expense({"date": "2026-12-15", "category": "Food   ", "description": "mcdonalds", "yen": "1300"})
    assert e.yen == 1300
    assert e.category == "food"
    assert e.date == "2026-12-15"
    assert e.description == "mcdonalds"

