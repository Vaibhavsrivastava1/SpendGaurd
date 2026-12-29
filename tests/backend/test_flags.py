
from auth import create_access_token
from models import User, Employee, Claim, Flag
from datetime import date


def create_test_user(db_session):
    user = User(
        username="flags_test_user",
        password_hash="test_hash",
        role="USER"
    )
    db_session.add(user)
    db_session.flush()
    return user


def create_test_flag(db_session):
    employee = Employee(
        name="Flag Test Employee",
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


def get_auth_headers(user):
    token = create_access_token({
        "sub": str(user.user_id),
        "role": user.role
    })
    return {"Authorization": f"Bearer {token}"}


def test_get_flags(client, db_session):
    user = create_test_user(db_session)
    flag = create_test_flag(db_session)

    response = client.get(
        "/flags/",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert any(item["flag_id"] == flag.flag_id for item in response.json())


def test_get_flag_detail(client, db_session):
    user = create_test_user(db_session)
    flag = create_test_flag(db_session)

    response = client.get(
        f"/flags/{flag.flag_id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["rule_code"] == "DUPLICATE_RECEIPT"
    assert response.json()["claim"]["employee_id"] == flag.claim.employee_id


def test_get_nonexistent_flag(client, db_session):
    user = create_test_user(db_session)

    response = client.get(
        "/flags/999999",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Flag not found"


def test_get_flags_without_authentication(client):
    response = client.get("/flags/")

    assert response.status_code == 401


def test_filter_flags_by_severity(client, db_session):
    user = create_test_user(db_session)
    create_test_flag(db_session)

    response = client.get(
        "/flags/?severity=HIGH",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert all(item["severity"] == "HIGH" for item in response.json())


def test_count_flags(client, db_session):
    user = create_test_user(db_session)
    create_test_flag(db_session)

    response = client.get(
        "/flags/count",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["total"] >= 1
