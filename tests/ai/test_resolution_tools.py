
from types import SimpleNamespace

from ai.tools import resolution_tools


class FakeSession:
    def __init__(self, user=None):
        self.user = user
        self.rollback_called = False
        self.closed = False

    def get(self, model, record_id):
        return self.user

    def rollback(self):
        self.rollback_called = True

    def close(self):
        self.closed = True


def make_user(role="APPROVER"):
    return SimpleNamespace(user_id=1, role=role)


def test_draft_resolution_rejects_invalid_ids():
    result = resolution_tools.draft_resolution(
        0, "APPROVE", "Valid justification for testing.", 1
    )

    assert result["success"] is False
    assert result["error"] == "Invalid flag or user ID."


def test_draft_resolution_rejects_invalid_action():
    result = resolution_tools.draft_resolution(
        1, "PENDING", "Valid justification for testing.", 1
    )

    assert result["success"] is False
    assert result["error"] == (
        "Invalid recommendation action. Use APPROVE, REJECT, or INFO_REQUESTED."
    )


def test_draft_resolution_rejects_short_reason():
    result = resolution_tools.draft_resolution(
        1, "APPROVE", "Too short", 1
    )

    assert result["success"] is False
    assert result["error"] == (
        "Justification must contain between 10 and 2000 characters."
    )


def test_draft_resolution_rejects_missing_user(monkeypatch):
    monkeypatch.setattr(
        resolution_tools, "SessionLocal",
        lambda: FakeSession(user=None)
    )

    result = resolution_tools.draft_resolution(
        1, "APPROVE", "Valid justification for testing.", 99
    )

    assert result["success"] is False
    assert result["error"] == "Authenticated user not found."


def test_draft_resolution_denies_non_approver(monkeypatch):
    monkeypatch.setattr(
        resolution_tools, "SessionLocal",
        lambda: FakeSession(user=make_user("USER"))
    )

    result = resolution_tools.draft_resolution(
        1, "APPROVE", "Valid justification for testing.", 1
    )

    assert result["success"] is False
    assert result["error"] == (
        "Only approvers can create resolution recommendations."
    )


def test_draft_resolution_creates_recommendation(monkeypatch):
    fake_session = FakeSession(user=make_user("APPROVER"))

    monkeypatch.setattr(
        resolution_tools, "SessionLocal",
        lambda: fake_session
    )

    expected_resolution = SimpleNamespace(
        resolution_id=10,
        flag_id=5,
        recommended_action="APPROVE",
        status="PENDING",
        draft_reason="Expense follows the company policy.",
    )

    def mock_create_recommendation(**kwargs):
        assert kwargs["flag_id"] == 5
        assert kwargs["recommended_action"] == "APPROVE"
        assert kwargs["user_id"] == 1
        return expected_resolution

    monkeypatch.setattr(
        resolution_tools,
        "create_recommendation",
        mock_create_recommendation
    )

    result = resolution_tools.draft_resolution(
        5,
        " approve ",
        "Expense follows the company policy.",
        1,
    )

    assert result["success"] is True
    assert result["resolution"]["resolution_id"] == 10
    assert result["resolution"]["recommended_action"] == "APPROVE"
    assert result["message"] == (
        "Recommendation created. Controller approval required."
    )
    assert fake_session.closed is True
