
from sqlalchemy import select

from models.claim import Claim
from models.employee import Employee
from models.claim_line import ClaimLine
from models.flag import Flag
from models.user import User
from database import SessionLocal


def get_claim(claim_id: int, actor_user_id: int) -> dict:
    """
    Retrieve a claim only if the authenticated actor
    is authorized to access it.

    USER: can access only claims linked to their employee_id.
    APPROVER: can access claims across employees.
    """
    if claim_id <= 0 or actor_user_id <= 0:
        return {
            "success": False,
            "error": "Invalid claim or user ID."
        }

    db = SessionLocal()

    try:
        # 1. Validate the authenticated actor.
        actor = db.get(User, actor_user_id)

        if actor is None:
            return {
                "success": False,
                "error": "Authenticated user not found."
            }

        # 2. Retrieve the requested claim.
        claim = db.get(Claim, claim_id)

        if claim is None:
            return {
                "success": False,
                "error": "Claim not found."
            }

        # 3. Enforce ownership and role permissions.
        if actor.role == "USER":
            if actor.employee_id is None:
                return {
                    "success": False,
                    "error": "User account is not linked to an employee."
                }

            if claim.employee_id != actor.employee_id:
                return {
                    "success": False,
                    "error": "You are not authorized to access this claim."
                }

        elif actor.role != "APPROVER":
            return {
                "success": False,
                "error": "You are not authorized to access claims."
            }

        # 4. Retrieve employee details.
        employee = db.get(Employee, claim.employee_id)

        # 5. Retrieve claim line items.
        lines_statement = (
            select(ClaimLine)
            .where(ClaimLine.claim_id == claim_id)
        )
        lines = db.execute(lines_statement).scalars().all()

        # 6. Retrieve associated flags.
        flags_statement = (
            select(Flag)
            .where(Flag.claim_id == claim_id)
        )
        flags = db.execute(flags_statement).scalars().all()

        # 7. Prepare response.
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
