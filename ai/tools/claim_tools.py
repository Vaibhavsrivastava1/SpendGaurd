
from sqlalchemy import select

from models.claim import Claim
from models.employee import Employee
from models.claim_line import ClaimLine
from models.flag import Flag
from database import SessionLocal


def get_claim(claim_id: int) -> dict:
    """
    Retrieve an expense claim, employee details,
    associated expense line items, and audit flags.
    """

    db = SessionLocal()

    try:
        # 1. Retrieve claim
        statement = (
            select(Claim)
            .where(Claim.claim_id == claim_id)
        )

        claim = db.execute(statement).scalar_one_or_none()

        if claim is None:
            return {
                "success": False,
                "error": f"Claim {claim_id} not found."
            }

        # 2. Retrieve employee
        employee = db.get(Employee, claim.employee_id)

        # 3. Retrieve claim line items
        lines_statement = (
            select(ClaimLine)
            .where(ClaimLine.claim_id == claim_id)
        )

        lines = db.execute(lines_statement).scalars().all()

        # 4. Retrieve associated flags
        flags_statement = (
            select(Flag)
            .where(Flag.claim_id == claim_id)
        )

        flags = db.execute(flags_statement).scalars().all()

        # 5. Prepare response
        return {
            "success": True,

            "claim": {
                "claim_id": claim.claim_id,
                "employee_id": claim.employee_id,
                "claim_date": str(claim.claim_date),
                "submission_date": str(claim.submission_date),
                "status": claim.status,
            },

            "employee": {
                "name": employee.name if employee else None,
                "grade": employee.grade if employee else None,
                "department": employee.department if employee else None,
                "city_tier": employee.city_tier if employee else None,
            },

            "line_items": [
                {
                    "line_id": line.line_id,
                    "merchant": line.merchant,
                    "category": line.category,
                    "amount": float(line.amount),
                    "currency": line.currency,
                    "receipt_hash": line.receipt_hash,
                }
                for line in lines
            ],

            "flags": [
                {
                    "flag_id": flag.flag_id,
                    "rule_code": flag.rule_code,
                    "severity": flag.severity,
                    "score": flag.score,
                    "status": flag.status,
                    "explanation": flag.explanation,
                }
                for flag in flags
            ],

            "flag_count": len(flags),
        }

    finally:
        db.close()

