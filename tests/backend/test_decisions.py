
from datetime import date

from auth import create_access_token, hash_password
from models import User, Employee, Claim, Flag, Resolution


def create_user(db_session, username, role):
    user = User(
        username=username,
        password_hash=hash_password("TestPass123!"),
        role=role
    )
    db_session.add(user)
    db_session.flush()
    return user


def create_flag(db_session):
    employee = Employee(
        name="Resolution Test Employee",
        grade="G5",
        department="Engineering",
        city_tier="TIER_1"
    )
    db_session.add(employee)
    db_session.flush()

    claim = Claim(
        employee_id=employee.employee_id,
        claim_date=date(2026, 12, 20),
        submission_date=date(2026, 12, 21),
        status="SUBMITTED"
    )
    db_session.add(claim)
    db_session.flush()

    flag = Flag(
        claim_id=claim.claim_id,
        rule_code="DUPLICATE_RECEIPT",
        severity="HIGH",
        score=0.95,
        status="OPEN",
        explanation="Duplicate receipt detected"
    )
    db_session.add(flag)
    db_session.flush()

    return flag


def auth_headers(user):
    token = create_access_token({
        "sub": str(user.user_id),
        "role": user.role
    })
    return {"Authorization": f"Bearer {token}"}


def test_approver_can_create_recommendation(client, db_session):
    approver = create_user(db_session, "recommend_approver", "APPROVER")
    flag = create_flag(db_session)

    response = client.post(
        f"/flags/{flag.flag_id}/recommend",
        headers=auth_headers(approver),
        json={
            "recommended_action": "REJECT",
            "draft_reason": "Duplicate receipt requires rejection."
        }
    )

    assert response.status_code == 201
    assert response.json()["status"] == "PENDING"
    assert response.json()["recommended_action"] == "REJECT"


def test_user_cannot_create_recommendation(client, db_session):
    user = create_user(db_session, "recommend_user", "USER")
    flag = create_flag(db_session)

    response = client.post(
        f"/flags/{flag.flag_id}/recommend",
        headers=auth_headers(user),
        json={
            "recommended_action": "REJECT",
            "draft_reason": "Duplicate receipt requires rejection."
        }
    )

    assert response.status_code == 403


def test_approver_can_resolve_recommendation(client, db_session):
    approver = create_user(db_session, "resolve_approver", "APPROVER")
    flag = create_flag(db_session)

    resolution = Resolution(
        flag_id=flag.flag_id,
        recommended_action="REJECT",
        status="PENDING",
        draft_reason="Duplicate receipt requires rejection.",
        created_by=approver.user_id
    )
    db_session.add(resolution)
    db_session.flush()

    response = client.post(
        f"/flags/{flag.flag_id}/resolve",
        headers=auth_headers(approver),
        json={"decision": "REJECTED"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "REJECTED"


def test_cannot_resolve_flag_without_pending_recommendation(
    client, db_session
):
    approver = create_user(db_session, "no_pending_approver", "APPROVER")
    flag = create_flag(db_session)

    response = client.post(
        f"/flags/{flag.flag_id}/resolve",
        headers=auth_headers(approver),
        json={"decision": "REJECTED"}
    )

    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Pending resolution not found"
