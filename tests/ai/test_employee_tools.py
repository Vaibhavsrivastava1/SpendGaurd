
from datetime import date, timedelta
from decimal import Decimal

import pytest

from ai.tools import employee_tools
from models.user import User
from models.employee import Employee
from models.claim import Claim
from models.claim_line import ClaimLine
from models.flag import Flag


@pytest.fixture
def employee(db_session):
    obj = Employee(
        name="Test Employee",
        grade="G5",
        department="Engineering",
        city_tier="Tier 1",
    )
    db_session.add(obj)
    db_session.flush()
    return obj


@pytest.fixture
def approver(db_session):
    obj = User(
        username="test_approver_employee",
        password_hash="test_hash",
        role="APPROVER",
    )
    db_session.add(obj)
    db_session.flush()
    return obj


@pytest.fixture
def linked_user(db_session, employee):
    obj = User(
        username="test_employee_user",
        password_hash="test_hash",
        role="USER",
        employee_id=employee.employee_id,
    )
    db_session.add(obj)
    db_session.flush()
    return obj


@pytest.fixture
def mock_employee_session(monkeypatch, db_session):
    monkeypatch.setattr(
        employee_tools,
        "SessionLocal",
        lambda: db_session,
    )


def create_claim(db_session, employee_id, claim_date, category="Food"):
    claim = Claim(
        employee_id=employee_id,
        claim_date=claim_date,
        submission_date=claim_date,
        status="SUBMITTED",
    )
    db_session.add(claim)
    db_session.flush()

    line = ClaimLine(
        claim_id=claim.claim_id,
        merchant="Test Merchant",
        category=category,
        amount=Decimal("1500.00"),
        currency="INR",
        receipt_hash=f"receipt-{claim.claim_id}",
    )
    db_session.add(line)
    db_session.flush()

    return claim


def create_flag(db_session, claim_id, status="OPEN"):
    flag = Flag(
        claim_id=claim_id,
        rule_code="TEST_RULE",
        severity="HIGH",
        score=0.95,
        status=status,
        explanation="Test flag",
    )
    db_session.add(flag)
    db_session.flush()
    return flag


def test_invalid_ids():
    result = employee_tools.get_employee_history(0, 1)

    assert result["success"] is False
    assert result["error"] == "Invalid employee or user ID."


def test_missing_user(
    mock_employee_session,
    employee,
):
    result = employee_tools.get_employee_history(
        employee.employee_id,
        999999,
    )

    assert result["success"] is False
    assert result["error"] == "Authenticated user not found."


def test_approver_can_access_employee(
    mock_employee_session,
    employee,
    approver,
):
    result = employee_tools.get_employee_history(
        employee.employee_id,
        approver.user_id,
    )

    assert result["success"] is True
    assert result["employee"]["employee_id"] == employee.employee_id


def test_user_can_access_own_history(
    mock_employee_session,
    employee,
    linked_user,
):
    result = employee_tools.get_employee_history(
        employee.employee_id,
        linked_user.user_id,
    )

    assert result["success"] is True


def test_user_cannot_access_another_employee(
    db_session,
    mock_employee_session,
    employee,
    linked_user,
):
    another = Employee(
        name="Another Employee",
        grade="G4",
        department="Finance",
        city_tier="Tier 2",
    )
    db_session.add(another)
    db_session.flush()

    result = employee_tools.get_employee_history(
        another.employee_id,
        linked_user.user_id,
    )

    assert result["success"] is False
    assert "Not authorized" in result["error"]


def test_user_without_employee_link(
    db_session,
    mock_employee_session,
    employee,
):
    user = User(
        username="unlinked_employee_user",
        password_hash="test_hash",
        role="USER",
        employee_id=None,
    )
    db_session.add(user)
    db_session.flush()

    result = employee_tools.get_employee_history(
        employee.employee_id,
        user.user_id,
    )

    assert result["success"] is False
    assert result["error"] == "User account is not linked to an employee."


def test_employee_not_found(
    mock_employee_session,
    approver,
):
    result = employee_tools.get_employee_history(
        999999,
        approver.user_id,
    )

    assert result["success"] is False
    assert result["error"] == "Employee 999999 not found."


def test_empty_employee_history(
    mock_employee_session,
    employee,
    approver,
):
    result = employee_tools.get_employee_history(
        employee.employee_id,
        approver.user_id,
    )

    assert result["success"] is True
    assert result["statistics"]["total_claims"] == 0
    assert result["statistics"]["flagged_claims"] == 0
    assert result["statistics"]["unflagged_claims"] == 0
    assert result["statistics"]["total_flags"] == 0
    assert result["history_returned"] == 0


def test_history_and_flag_statistics(
    db_session,
    mock_employee_session,
    employee,
    approver,
):
    today = date.today()

    first = create_claim(
        db_session, employee.employee_id, today
    )
    second = create_claim(
        db_session,
        employee.employee_id,
        today - timedelta(days=1),
    )
    create_claim(
        db_session,
        employee.employee_id,
        today - timedelta(days=2),
    )

    create_flag(db_session, first.claim_id, "OPEN")
    create_flag(db_session, first.claim_id, "RESOLVED")
    create_flag(db_session, second.claim_id, "OPEN")

    result = employee_tools.get_employee_history(
        employee.employee_id,
        approver.user_id,
    )

    assert result["success"] is True

    stats = result["statistics"]
    assert stats["total_claims"] == 3
    assert stats["flagged_claims"] == 2
    assert stats["unflagged_claims"] == 1
    assert stats["total_flags"] == 3
    assert stats["flag_status_counts"] == {
        "OPEN": 2,
        "RESOLVED": 1,
    }


def test_category_relevance_ranking(
    db_session,
    mock_employee_session,
    employee,
    approver,
):
    today = date.today()

    food_claim = create_claim(
        db_session,
        employee.employee_id,
        today - timedelta(days=5),
        category="Food",
    )

    hotel_claim = create_claim(
        db_session,
        employee.employee_id,
        today - timedelta(days=10),
        category="Hotel",
    )

    result = employee_tools.get_employee_history(
        employee.employee_id,
        approver.user_id,
        relevant_category="hotel",
    )

    assert result["success"] is True
    assert result["claim_history"][0]["claim_id"] == hotel_claim.claim_id


def test_history_limit_cannot_exceed_five(
    db_session,
    mock_employee_session,
    employee,
    approver,
):
    today = date.today()

    for i in range(7):
        create_claim(
            db_session,
            employee.employee_id,
            today - timedelta(days=i),
        )

    result = employee_tools.get_employee_history(
        employee.employee_id,
        approver.user_id,
        limit=100,
    )

    assert result["success"] is True
    assert result["history_returned"] == 5
    assert len(result["claim_history"]) == 5


def test_history_limit_minimum_is_one(
    db_session,
    mock_employee_session,
    employee,
    approver,
):
    today = date.today()

    for i in range(3):
        create_claim(
            db_session,
            employee.employee_id,
            today - timedelta(days=i),
        )

    result = employee_tools.get_employee_history(
        employee.employee_id,
        approver.user_id,
        limit=0,
    )

    assert result["success"] is True
    assert result["history_returned"] == 1
