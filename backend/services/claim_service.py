from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
import csv
from io import StringIO
from datetime import date
from decimal import Decimal, InvalidOperation
from models import Claim, ClaimLine, Employee
REQUIRED_COLUMNS = {
    "claim_id",
    "employee_id",
    "claim_date",
    "submission_date",
    "merchant",
    "category",
    "original_amount",
    "original_currency",
    "receipt_hash",
}
def import_claims_from_csv(db: Session, csv_content: str):
    reader = csv.DictReader(StringIO(csv_content))

    if not reader.fieldnames:
        raise ValueError("CSV file is empty")

    missing_columns = REQUIRED_COLUMNS - set(reader.fieldnames)

    if missing_columns:
        raise ValueError(
            f"Missing CSV columns: {', '.join(sorted(missing_columns))}"
        )

    grouped_claims = {}

    try:
        for row_number, row in enumerate(reader, start=2):
            claim_id = int(row["claim_id"])
            employee_id = int(row["employee_id"])

            claim_date = date.fromisoformat(row["claim_date"])
            submission_date = date.fromisoformat(row["submission_date"])

            amount = Decimal(row["original_amount"])

            if amount <= 0:
                raise ValueError("Amount must be greater than zero")

            if claim_date > submission_date:
                raise ValueError("Claim date cannot be after submission date")

            if not row["merchant"].strip():
                raise ValueError("Merchant cannot be empty")

            if not row["category"].strip():
                raise ValueError("Category cannot be empty")

            if not row["original_currency"].strip():
                raise ValueError("Currency cannot be empty")

            if not row["receipt_hash"].strip():
                raise ValueError("Receipt hash cannot be empty")

            if claim_id not in grouped_claims:
                grouped_claims[claim_id] = {
                    "employee_id": employee_id,
                    "claim_date": claim_date,
                    "submission_date": submission_date,
                    "lines": []
                }

            claim_data = grouped_claims[claim_id]

            # All rows belonging to one claim must have
            # the same claim-level information.
            if (
                claim_data["employee_id"] != employee_id
                or claim_data["claim_date"] != claim_date
                or claim_data["submission_date"] != submission_date
            ):
                raise ValueError(
                    f"Inconsistent claim information at CSV row {row_number}"
                )

            claim_data["lines"].append(
                ClaimLine(
                    merchant=row["merchant"].strip(),
                    category=row["category"].strip(),
                    amount=amount,
                    currency=row["original_currency"].strip(),
                    receipt_hash=row["receipt_hash"].strip()
                )
            )

    except (ValueError, InvalidOperation, TypeError) as exc:
        raise ValueError(f"Invalid CSV data: {exc}") from exc

    if not grouped_claims:
        raise ValueError("CSV contains no claim records")

    try:
        # Validate that all referenced employees exist.
        employee_ids = {
            data["employee_id"]
            for data in grouped_claims.values()
        }

        existing_employee_ids = set(
            db.scalars(
                select(Employee.employee_id).where(
                    Employee.employee_id.in_(employee_ids)
                )
            ).all()
        )

        missing_employees = employee_ids - existing_employee_ids

        if missing_employees:
            raise ValueError(
                f"Employees not found: {sorted(missing_employees)}"
            )

        # Prevent duplicate claim IDs.
        existing_claim_ids = set(
            db.scalars(
                select(Claim.claim_id).where(
                    Claim.claim_id.in_(grouped_claims.keys())
                )
            ).all()
        )

        if existing_claim_ids:
            raise ValueError(
                f"Claims already exist: {sorted(existing_claim_ids)}"
            )

        # Create claims and their associated claim lines.
        for claim_id, data in grouped_claims.items():
            claim = Claim(
                claim_id=claim_id,
                employee_id=data["employee_id"],
                claim_date=data["claim_date"],
                submission_date=data["submission_date"],
                status="SUBMITTED",
                lines=data["lines"]
            )

            db.add(claim)

        db.commit()

        return {
            "message": "Claims imported successfully",
            "imported_claims": len(grouped_claims),
            "imported_claim_lines": sum(
                len(data["lines"])
                for data in grouped_claims.values()
            )
        }

    except Exception:
        db.rollback()
        raise





def get_claim_by_id(db: Session, claim_id: int):
    statement = (
        select(Claim)
        .options(selectinload(Claim.lines),
                 selectinload(Claim.lines))
        .where(Claim.claim_id == claim_id)
    )

    claim = db.scalar(statement)

    if claim is None:
        raise HTTPException(404, "Claim not found")

    return claim


def get_claims(
    db: Session,
    skip: int = 0,
    limit: int = 10
):
    statement = (
        select(Claim)
        .options(selectinload(Claim.lines))
        .order_by(Claim.claim_id)
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()