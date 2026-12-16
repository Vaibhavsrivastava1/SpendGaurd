
import csv
import sys
from pathlib import Path
from datetime import date
from decimal import Decimal

# Project paths
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"

sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import SessionLocal
from models import (
    Employee,
    Claim,
    ClaimLine,
    Flag,
    DepartmentSpendSummary,
    DataQualityCheck
)


def read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_data(db: Session):
    bronze = ROOT_DIR / "pipelines" / "bronze"
    silver = ROOT_DIR / "pipelines" / "silver"
    gold = ROOT_DIR / "pipelines" / "gold"

    employees = read_csv(bronze / "employees.csv")
    claims = read_csv(silver / "clean_claims.csv")
    flags = read_csv(gold / "claim_flags.csv")
    summaries = read_csv(gold / "department_spend_summary.csv")
    quality = read_csv(silver / "quality_report.csv")

    # 1. Upsert employees
    for row in employees:
        employee_id = int(row["employee_id"])
        employee = db.get(Employee, employee_id)

        if employee:
            employee.name = row["name"]
            employee.grade = row["grade"]
            employee.department = row["department"]
            employee.city_tier = row["city_tier"]
        else:
            db.add(Employee(
                employee_id=employee_id,
                name=row["name"],
                grade=row["grade"],
                department=row["department"],
                city_tier=row["city_tier"],
            ))

    db.flush()

    # 2. Upsert claims and replace their generated claim lines
    claims_by_id = {}

    for row in claims:
        claim_id = int(row["claim_id"])
        employee_id = int(row["employee_id"])

        claim = db.get(Claim, claim_id)

        if claim:
            claim.employee_id = employee_id
            claim.claim_date = date.fromisoformat(row["claim_date"])
            claim.submission_date = date.fromisoformat(row["submission_date"])
        else:
            claim = Claim(
                claim_id=claim_id,
                employee_id=employee_id,
                claim_date=date.fromisoformat(row["claim_date"]),
                submission_date=date.fromisoformat(row["submission_date"]),
            )
            db.add(claim)

        claims_by_id[claim_id] = claim

    db.flush()

    # Replace claim lines only for claims in this generated batch.
    claim_ids = list(claims_by_id.keys())
    if claim_ids:
        db.query(ClaimLine).filter(
            ClaimLine.claim_id.in_(claim_ids)
        ).delete(synchronize_session=False)

    for row in claims:
        db.add(ClaimLine(
            claim_id=int(row["claim_id"]),
            merchant=row["merchant"],
            category=row["category"],
            amount=Decimal(row["original_amount"]),
            currency=row["original_currency"],
            receipt_hash=row["receipt_hash"],
        ))

    db.flush()

    # 3. Upsert flags, preserving existing review status
    for row in flags:
        flag_id = int(row["flag_id"])
        flag = db.get(Flag, flag_id)

        if flag:
            flag.claim_id = int(row["claim_id"])
            flag.rule_code = row["rule_code"]
            flag.severity = row["severity"]
            flag.score = float(row["score"])
            flag.explanation = row["explanation"]
        else:
            db.add(Flag(
                flag_id=flag_id,
                claim_id=int(row["claim_id"]),
                rule_code=row["rule_code"],
                severity=row["severity"],
                score=float(row["score"]),
                explanation=row["explanation"],
            ))

    db.flush()

    # 4. Upsert department summaries
    for row in summaries:
        department = row["department"]
        summary = db.get(DepartmentSpendSummary, department)

        values = {
            "claim_count": int(row["claim_count"]),
            "total_spend_inr": Decimal(row["total_spend_inr"]),
            "average_spend_inr": Decimal(row["average_spend_inr"]),
            "flagged_claim_count": int(row["flagged_claim_count"]),
        }

        if summary:
            for key, value in values.items():
                setattr(summary, key, value)
        else:
            db.add(DepartmentSpendSummary(
                department=department,
                **values,
            ))

    # 5. Store quality report as a pipeline check
    # Replace previous pipeline report so reruns don't create duplicates.
    db.query(DataQualityCheck).delete()

    if quality:
        row = quality[0]
        checks = [
            ("total_records", int(row["total_records"]), 0),
            ("valid_records", int(row["total_records"]), int(row["rejected_records"])),
            ("invalid_amount", int(row["total_records"]), int(row["invalid_amount"])),
            ("invalid_currency", int(row["total_records"]), int(row["invalid_currency"])),
            ("invalid_date", int(row["total_records"]), int(row["invalid_date"])),
            ("employee_not_found", int(row["total_records"]), int(row["employee_not_found"])),
        ]

        for name, total, failed in checks:
            db.add(DataQualityCheck(
                check_name=name,
                total_records=total,
                failed_records=failed,
                passed=(failed == 0),
            ))

    db.commit()

    print("Pipeline data loaded successfully.")
    print(f"Employees: {len(employees)}")
    print(f"Claims: {len(claims)}")
    print(f"Flags: {len(flags)}")
    print(f"Department summaries: {len(summaries)}")
    print(f"Quality checks: {len(quality) and len(checks) or 0}")


def main():
    db = SessionLocal()
    try:
        load_data(db)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
