
from datetime import date
from decimal import Decimal
import csv
from io import StringIO

import pytest

from auth import create_access_token, hash_password
from models import User, Employee, Claim, ClaimLine
from services.claim_service import (
    import_claims_from_csv,
    get_claim_by_id,
    get_claims,
)


def create_test_user(db_session):
    user = User(
        username="claims_test_user",
        password_hash=hash_password("TestPass123!"),
        role="USER"
    )
    db_session.add(user)
    db_session.flush()
    return user


def create_test_employee(db_session):
    employee = Employee(
        name="Test Employee",
        grade="G5",
        department="Engineering",
        city_tier="TIER_1"
    )
    db_session.add(employee)
    db_session.flush()
    return employee


def create_test_claim(db_session):
    employee = create_test_employee(db_session)

    claim = Claim(
        employee_id=employee.employee_id,
        claim_date=date(2026, 12, 20),
        submission_date=date(2026, 12, 21),
        status="SUBMITTED"
    )
    db_session.add(claim)
    db_session.flush()

    line = ClaimLine(
        claim_id=claim.claim_id,
        merchant="Test Merchant",
        category="Travel",
        amount=Decimal("1500.00"),
        currency="INR",
        receipt_hash="test_receipt_hash"
    )
    db_session.add(line)
    db_session.flush()

    return claim


def get_auth_headers(user):
    token = create_access_token({
        "sub": str(user.user_id),
        "role": user.role
    })
    return {"Authorization": f"Bearer {token}"}


CSV_COLUMNS = [
    "claim_id",
    "employee_id",
    "claim_date",
    "submission_date",
    "merchant",
    "category",
    "original_amount",
    "original_currency",
    "receipt_hash",
]


def make_csv(rows, columns=None):
    output = StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=columns or CSV_COLUMNS
    )
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def make_csv_row(
    claim_id,
    employee_id,
    **overrides
):
    row = {
        "claim_id": claim_id,
        "employee_id": employee_id,
        "claim_date": "2026-12-20",
        "submission_date": "2026-12-21",
        "merchant": "Test Merchant",
        "category": "Travel",
        "original_amount": "1500.00",
        "original_currency": "INR",
        "receipt_hash": f"receipt_{claim_id}",
    }
    row.update(overrides)
    return row


# ---------------------------------------------------------
# Existing API tests
# ---------------------------------------------------------

def test_get_existing_claim(client, db_session):
    user = create_test_user(db_session)
    claim = create_test_claim(db_session)

    response = client.get(
        f"/claims/{claim.claim_id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["claim_id"] == claim.claim_id
    assert response.json()["employee"]["name"] == "Test Employee"
    assert len(response.json()["lines"]) == 1


def test_get_nonexistent_claim(client, db_session):
    user = create_test_user(db_session)

    response = client.get(
        "/claims/999999",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Claim not found"


def test_get_claim_without_authentication(client, db_session):
    claim = create_test_claim(db_session)

    response = client.get(f"/claims/{claim.claim_id}")

    assert response.status_code == 401


# ---------------------------------------------------------
# CSV import tests
# ---------------------------------------------------------

def test_import_claims_successfully(db_session):
    employee = create_test_employee(db_session)

    content = make_csv([
        make_csv_row(700001, employee.employee_id)
    ])

    result = import_claims_from_csv(db_session, content)

    assert result["message"] == "Claims imported successfully"
    assert result["imported_claims"] == 1
    assert result["imported_claim_lines"] == 1

    claim = db_session.get(Claim, 700001)

    assert claim is not None
    assert claim.employee_id == employee.employee_id
    assert claim.status == "SUBMITTED"
    assert len(claim.lines) == 1


def test_import_multiple_lines_for_same_claim(db_session):
    employee = create_test_employee(db_session)

    content = make_csv([
        make_csv_row(700002, employee.employee_id),
        make_csv_row(
            700002,
            employee.employee_id,
            merchant="Second Merchant",
            category="Food",
            original_amount="500.00",
            receipt_hash="second_receipt",
        ),
    ])

    result = import_claims_from_csv(db_session, content)

    assert result["imported_claims"] == 1
    assert result["imported_claim_lines"] == 2

    claim = db_session.get(Claim, 700002)
    assert len(claim.lines) == 2


def test_import_multiple_distinct_claims(db_session):
    employee = create_test_employee(db_session)

    content = make_csv([
        make_csv_row(700003, employee.employee_id),
        make_csv_row(700004, employee.employee_id),
    ])

    result = import_claims_from_csv(db_session, content)

    assert result["imported_claims"] == 2
    assert result["imported_claim_lines"] == 2


def test_import_rejects_empty_csv():
    with pytest.raises(ValueError, match="CSV file is empty"):
        import_claims_from_csv(None, "")


def test_import_rejects_missing_columns():
    content = make_csv(
        [{"claim_id": 1}],
        columns=["claim_id"]
    )

    with pytest.raises(ValueError, match="Missing CSV columns"):
        import_claims_from_csv(None, content)


def test_import_rejects_csv_without_records():
    content = make_csv([])

    with pytest.raises(
        ValueError,
        match="CSV contains no claim records"
    ):
        import_claims_from_csv(None, content)


@pytest.mark.parametrize(
    "overrides, expected_error",
    [
        ({"original_amount": "0"}, "Amount must be greater than zero"),
        ({"original_amount": "-100"}, "Amount must be greater than zero"),
        ({"original_amount": "invalid"}, "Invalid CSV data"),
        ({"claim_date": "invalid-date"}, "Invalid CSV data"),
        (
            {"claim_date": "2026-12-22"},
            "Claim date cannot be after submission date"
        ),
        ({"merchant": "   "}, "Merchant cannot be empty"),
        ({"category": "   "}, "Category cannot be empty"),
        (
            {"original_currency": "   "},
            "Currency cannot be empty"
        ),
        ({"receipt_hash": "   "}, "Receipt hash cannot be empty"),
    ],
)
def test_import_rejects_invalid_csv_values(
    db_session,
    overrides,
    expected_error
):
    employee = create_test_employee(db_session)

    content = make_csv([
        make_csv_row(
            700005,
            employee.employee_id,
            **overrides
        )
    ])

    with pytest.raises(ValueError, match=expected_error):
        import_claims_from_csv(db_session, content)


def test_import_rejects_inconsistent_claim_information(db_session):
    employee = create_test_employee(db_session)

    content = make_csv([
        make_csv_row(700006, employee.employee_id),
        make_csv_row(
            700006,
            employee.employee_id,
            claim_date="2026-12-19",
        ),
    ])

    with pytest.raises(
        ValueError,
        match="Inconsistent claim information"
    ):
        import_claims_from_csv(db_session, content)


def test_import_rejects_nonexistent_employee(db_session):
    content = make_csv([
        make_csv_row(700007, 999999)
    ])

    with pytest.raises(ValueError, match="Employees not found"):
        import_claims_from_csv(db_session, content)


def test_import_rejects_duplicate_claim_id(db_session):
    existing_claim = create_test_claim(db_session)

    content = make_csv([
        make_csv_row(
            existing_claim.claim_id,
            existing_claim.employee_id
        )
    ])

    with pytest.raises(ValueError, match="Claims already exist"):
        import_claims_from_csv(db_session, content)


# ---------------------------------------------------------
# Claim retrieval service tests
# ---------------------------------------------------------

def test_get_claim_by_id_returns_claim_with_lines(db_session):
    claim = create_test_claim(db_session)

    result = get_claim_by_id(db_session, claim.claim_id)

    assert result.claim_id == claim.claim_id
    assert len(result.lines) == 1
    assert result.lines[0].merchant == "Test Merchant"


def test_get_claim_by_id_raises_404_for_missing_claim(db_session):
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        get_claim_by_id(db_session, 999999)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Claim not found"


def test_get_claims_returns_claims_in_order(db_session):
    first = create_test_claim(db_session)
    second = create_test_claim(db_session)

    results = get_claims(db_session)

    result_ids = [claim.claim_id for claim in results]

    assert first.claim_id in result_ids
    assert second.claim_id in result_ids
    assert result_ids == sorted(result_ids)


def test_get_claims_supports_pagination(db_session):
    create_test_claim(db_session)
    create_test_claim(db_session)
    create_test_claim(db_session)

    first_page = get_claims(db_session, skip=0, limit=2)
    second_page = get_claims(db_session, skip=2, limit=2)

    assert len(first_page) == 2
    assert len(second_page) == 1

    assert first_page[0].claim_id != second_page[0].claim_id


def test_get_claims_returns_empty_list_when_no_claims(db_session):
    results = get_claims(db_session)

    assert results == []
