
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))


from pipelines.gold.gold_pipeline import (
    detect_duplicates,
    detect_split_transactions,
    detect_policy_violations,
    detect_statistical_outliers,
    generate_department_summary,
    save_flags,
)


def make_claim(claim_id, **overrides):
    claim = {
        "claim_id": str(claim_id),
        "employee_id": "1",
        "department": "Engineering",
        "grade": "G5",
        "merchant": "Grand Hotel",
        "category": "Hotel",
        "claim_date": "2026-12-28",
        "amount_inr": "1000.00",
        "receipt_hash": f"receipt_{claim_id}",
    }
    claim.update(overrides)
    return claim


def test_detect_duplicate_receipts():
    claims = [
        make_claim(1, receipt_hash="same_hash"),
        make_claim(2, receipt_hash="same_hash"),
        make_claim(3),
    ]

    flags = detect_duplicates(claims)

    assert len(flags) == 2
    assert {flag["claim_id"] for flag in flags} == {"1", "2"}
    assert all(flag["rule_code"] == "DUPLICATE_RECEIPT" for flag in flags)


def test_detect_split_transactions():
    claims = [
        make_claim(1, claim_date="2026-12-28"),
        make_claim(2, claim_date="2026-12-29"),
    ]

    flags = detect_split_transactions(claims)

    assert len(flags) == 2
    assert {flag["claim_id"] for flag in flags} == {"1", "2"}
    assert all(flag["rule_code"] == "SPLIT_TRANSACTION" for flag in flags)


def test_no_split_transaction_for_different_employees():
    claims = [
        make_claim(1, employee_id="1"),
        make_claim(2, employee_id="2"),
    ]

    assert detect_split_transactions(claims) == []


def test_detect_weekend_expense():
    claims = [
        make_claim(1, claim_date="2026-12-26"),
    ]

    flags = detect_policy_violations(claims)

    assert len(flags) == 1
    assert flags[0]["rule_code"] == "WEEKEND_EXPENSE"


def test_detect_hotel_limit_breach():
    claims = [
        make_claim(1, amount_inr="25000.00"),
    ]

    flags = detect_policy_violations(claims)

    assert len(flags) == 1
    assert flags[0]["rule_code"] == "HOTEL_PER_DIEM_BREACH"


def test_detect_statistical_outlier():
    claims = [
        make_claim(i, amount_inr="100.00")
        for i in range(1, 11)
    ]
    claims.append(make_claim(11, amount_inr="10000.00"))

    flags = detect_statistical_outliers(claims)

    assert len(flags) == 1
    assert flags[0]["claim_id"] == "11"
    assert flags[0]["rule_code"] == "STATISTICAL_OUTLIER"


def test_generate_department_summary(tmp_path, monkeypatch):
    import pipelines.gold.gold_pipeline as gold

    monkeypatch.setattr(gold, "BASE_DIR", tmp_path)


    output_dir = tmp_path / "pipelines" / "gold"
    output_dir.mkdir(parents=True)

    claims = [
        make_claim(1, amount_inr="1000.00"),
        make_claim(2, amount_inr="3000.00"),
        make_claim(3, department="Finance", amount_inr="2000.00"),
    ]

    flags = [
        {"claim_id": "1"},
        {"claim_id": "1"},
        {"claim_id": "3"},
    ]

    generate_department_summary(claims, flags)

    output = tmp_path / "pipelines/gold/department_spend_summary.csv"

    with open(output, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    engineering = next(row for row in rows if row["department"] == "Engineering")

    assert engineering["claim_count"] == "2"
    assert engineering["total_spend_inr"] == "4000.00"
    assert engineering["average_spend_inr"] == "2000.00"
    assert engineering["flagged_claim_count"] == "1"


def test_save_flags(tmp_path, monkeypatch):
    import pipelines.gold.gold_pipeline as gold

    output = tmp_path / "claim_flags.csv"
    monkeypatch.setattr(gold, "OUTPUT_FILE", output)

    flags = [
        {
            "claim_id": "1",
            "rule_code": "DUPLICATE_RECEIPT",
            "severity": "HIGH",
            "score": 1.0,
            "explanation": "Duplicate receipt detected",
        }
    ]

    save_flags(flags)

    with open(output, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["flag_id"] == "1"
    assert rows[0]["claim_id"] == "1"
    assert rows[0]["rule_code"] == "DUPLICATE_RECEIPT"
