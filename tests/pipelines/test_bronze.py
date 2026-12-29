
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from pipelines.generators.generate_claims import (
    generate_employees,
    generate_expense_claims,
    inject_duplicates,
    inject_split_transactions,
    inject_policy_breaches,
    inject_statistical_outliers,
)


def test_generate_employees():
    employees = generate_employees(100)

    assert len(employees) == 100
    assert len({e["employee_id"] for e in employees}) == 100


def test_generate_expense_claims():
    employees = generate_employees(100)
    claims = generate_expense_claims(employees, 200)

    assert len(claims) == 200
    assert all(claim["amount"] > 0 for claim in claims)
    assert all(claim["employee_id"] in {
        e["employee_id"] for e in employees
    } for claim in claims)


def test_inject_duplicates():
    employees = generate_employees(100)
    claims = generate_expense_claims(employees, 200)

    inject_duplicates(claims, 50)

    for i in range(50):
        assert claims[i]["receipt_hash"] == claims[50 + i]["receipt_hash"]


def test_inject_split_transactions():
    employees = generate_employees(100)
    claims = generate_expense_claims(employees, 500)

    inject_split_transactions(claims, 50)

    for i in range(50):
        first = claims[200 + i * 2]
        second = claims[201 + i * 2]

        assert first["employee_id"] == second["employee_id"]
        assert first["merchant"] == second["merchant"]
        assert first["category"] == "Hotel"
        assert second["category"] == "Hotel"


def test_inject_policy_breaches():
    employees = generate_employees(100)
    claims = generate_expense_claims(employees, 600)

    inject_policy_breaches(claims, 50)

    for claim in claims[400:450]:
        assert claim["category"] == "Hotel"
        assert claim["currency"] == "INR"
        assert claim["amount"] == 25000


def test_inject_statistical_outliers():
    employees = generate_employees(100)
    claims = generate_expense_claims(employees, 700)

    inject_statistical_outliers(claims, 10)

    for claim in claims[600:610]:
        assert claim["category"] == "Hotel"
        assert claim["grade"] == "G5"
        assert claim["amount"] == 500000
