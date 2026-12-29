from unittest.mock import MagicMock

import pytest

from ai.rag import structured_retriever


def test_get_per_diem_returns_formatted_record(monkeypatch):
    metadata = {
        "grade": "G3",
        "city_tier": "TIER_2",
        "meal_limit_inr": "800",
        "hotel_limit_inr": "4000",
        "document": "per_diem_table.csv",
        "record_id": "PD_001",
    }

    record = MagicMock()
    record.metadata_json = metadata

    db = MagicMock()
    db.execute.return_value.scalar_one_or_none.return_value = record

    monkeypatch.setattr(structured_retriever, "SessionLocal", lambda: db)

    result = structured_retriever.get_per_diem("G3", "TIER_2")

    assert result == {
        "grade": "G3",
        "city_tier": "TIER_2",
        "meal_limit_inr": 800.0,
        "hotel_limit_inr": 4000.0,
        "source": "per_diem_table.csv",
        "record_id": "PD_001",
    }

    db.close.assert_called_once()


def test_get_per_diem_returns_none_when_record_missing(monkeypatch):
    db = MagicMock()
    db.execute.return_value.scalar_one_or_none.return_value = None

    monkeypatch.setattr(structured_retriever, "SessionLocal", lambda: db)

    assert structured_retriever.get_per_diem("G99", "TIER_3") is None

    db.close.assert_called_once()


def test_get_approval_authority_returns_matching_record(monkeypatch):
    metadata = {
        "minimum_amount_inr": "10000",
        "maximum_amount_inr": "50000",
        "approver_role": "MANAGER",
        "approval_authority": "Department Manager",
        "additional_requirement": "Receipt required",
        "document": "approval_matrix.csv",
        "record_id": "AP_001",
    }

    record = MagicMock()
    record.metadata_json = metadata

    db = MagicMock()
    db.execute.return_value.scalar_one_or_none.return_value = record

    monkeypatch.setattr(structured_retriever, "SessionLocal", lambda: db)

    result = structured_retriever.get_approval_authority(30000)

    assert result == {
        "minimum_amount_inr": 10000.0,
        "maximum_amount_inr": 50000.0,
        "approver_role": "MANAGER",
        "approval_authority": "Department Manager",
        "additional_requirement": "Receipt required",
        "source": "approval_matrix.csv",
        "record_id": "AP_001",
    }

    db.close.assert_called_once()


def test_get_approval_authority_returns_none_when_no_record(monkeypatch):
    db = MagicMock()
    db.execute.return_value.scalar_one_or_none.return_value = None

    monkeypatch.setattr(structured_retriever, "SessionLocal", lambda: db)

    assert structured_retriever.get_approval_authority(1000000) is None

    db.close.assert_called_once()


@pytest.mark.parametrize("amount", [-1, -100, -5000])
def test_get_approval_authority_rejects_negative_amount(amount):
    with pytest.raises(
        ValueError,
        match="Expense amount cannot be negative",
    ):
        structured_retriever.get_approval_authority(amount)


def test_per_diem_database_closes_on_error(monkeypatch):
    db = MagicMock()
    db.execute.side_effect = RuntimeError("Database error")

    monkeypatch.setattr(structured_retriever, "SessionLocal", lambda: db)

    with pytest.raises(RuntimeError, match="Database error"):
        structured_retriever.get_per_diem("G3", "TIER_2")

    db.close.assert_called_once()


def test_approval_database_closes_on_error(monkeypatch):
    db = MagicMock()
    db.execute.side_effect = RuntimeError("Database error")

    monkeypatch.setattr(structured_retriever, "SessionLocal", lambda: db)

    with pytest.raises(RuntimeError, match="Database error"):
        structured_retriever.get_approval_authority(30000)

    db.close.assert_called_once()
    