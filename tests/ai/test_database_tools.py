
from types import SimpleNamespace

from ai.tools import claim_tools, employee_tools


class FakeSession:
    def __init__(self, records):
        self.records = records

    def get(self, model, record_id):
        return self.records.get((model.__name__, record_id))

    def close(self):
        pass


def make_user(user_id=1, role="USER", employee_id=10):
    return SimpleNamespace(
        user_id=user_id,
        role=role,
        employee_id=employee_id,
    )


def make_claim(claim_id=1, employee_id=10):
    return SimpleNamespace(
        claim_id=claim_id,
        employee_id=employee_id,
    )


def test_get_claim_rejects_invalid_ids():
    result = claim_tools.get_claim(0, 1)

    assert result["success"] is False
    assert result["error"] == "Invalid claim or user ID."


def test_get_claim_rejects_missing_user(monkeypatch):
    monkeypatch.setattr(
        claim_tools,
        "SessionLocal",
        lambda: FakeSession({})
    )

    result = claim_tools.get_claim(1, 99)

    assert result["success"] is False
    assert result["error"] == "Authenticated user not found."


def test_get_claim_rejects_user_accessing_another_employee(monkeypatch):
    from models.user import User
    from models.claim import Claim

    records = {
        ("User", 1): make_user(1, "USER", 10),
        ("Claim", 5): make_claim(5, 20),
    }

    monkeypatch.setattr(
        claim_tools,
        "SessionLocal",
        lambda: FakeSession(records)
    )

    result = claim_tools.get_claim(5, 1)

    assert result["success"] is False
    assert result["error"] == (
        "You are not authorized to access this claim."
    )


def test_get_employee_history_rejects_invalid_ids():
    result = employee_tools.get_employee_history(0, 1)

    assert result["success"] is False
    assert result["error"] == "Invalid employee or user ID."


def test_get_employee_history_rejects_missing_user(monkeypatch):
    monkeypatch.setattr(
        employee_tools,
        "SessionLocal",
        lambda: FakeSession({})
    )

    result = employee_tools.get_employee_history(10, 99)

    assert result["success"] is False
    assert result["error"] == "Authenticated user not found."


def test_employee_cannot_access_another_employee_history(monkeypatch):
    records = {
        ("User", 1): make_user(1, "USER", 10),
    }

    monkeypatch.setattr(
        employee_tools,
        "SessionLocal",
        lambda: FakeSession(records)
    )

    result = employee_tools.get_employee_history(20, 1)

    assert result["success"] is False
    assert "not authorized" in result["error"].lower()
