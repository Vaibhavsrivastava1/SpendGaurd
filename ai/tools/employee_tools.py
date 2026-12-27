
from sqlalchemy import select

from database import SessionLocal
from models.claim import Claim
from models.employee import Employee
from models.claim_line import ClaimLine
from models.flag import Flag
from models.user import User


def get_employee_history(employee_id: int, actor_user_id: int) -> dict:
    """
    Retrieve an employee's historical claims,
    associated flags, and expense statistics.

    USER: Can access only their own employee history.
    APPROVER: Can access any employee's history.

    """
    if employee_id <= 0 or actor_user_id <= 0:
        return {
            "success": False,
            "error": "Invalid employee or user ID."
        }

    db = SessionLocal()

    try:
        # 1. Validate authenticated actor.
        actor = db.get(User, actor_user_id)

        if actor is None:
            return {
                "success": False,
                "error": "Authenticated user not found."
            }

        # 2. Enforce role-based authorization.
        if actor.role == "USER":

            if actor.employee_id is None:
                return {
                    "success": False,
                    "error": "User account is not linked to an employee."
                }

            if actor.employee_id != employee_id:
                return {
                    "success": False,
                    "error": (
                        "You are not authorized to access "
                        "this employee's history."
                    )
                }

        elif actor.role != "APPROVER":
            return {
                "success": False,
                "error": "You are not authorized to access employee history."
            }

        # 3. Retrieve employee.
        employee = db.get(Employee, employee_id)

        if employee is None:
            return {
                "success": False,
                "error": f"Employee {employee_id} not found."
            }

        # 4. Retrieve historical claims.
        statement = (
            select(Claim)
            .where(Claim.employee_id == employee_id)
            .order_by(Claim.claim_date.desc())
        )

        claims = db.execute(statement).scalars().all()

        claim_history = []
        total_claims = len(claims)
        flagged_claim_count = 0

        # 5. Retrieve line items and flags.
        for claim in claims:

            lines_statement = (
                select(ClaimLine)
                .where(ClaimLine.claim_id == claim.claim_id)
            )

            lines = db.execute(lines_statement).scalars().all()

            flags_statement = (
                select(Flag)
                .where(Flag.claim_id == claim.claim_id)
            )

            flags = db.execute(flags_statement).scalars().all()

            if flags:
                flagged_claim_count += 1

            claim_history.append({
                "claim_id": claim.claim_id,
                "claim_date": str(claim.claim_date),
                "status": claim.status,
                "line_items": [
                    {
                        "merchant": line.merchant,
                        "category": line.category,
                        "amount": float(line.amount),
                        "currency": line.currency,
                    }
                    for line in lines
                ],
                "flags": [
                    {
                        "rule_code": flag.rule_code,
                        "severity": flag.severity,
                        "status": flag.status,
                        "explanation": flag.explanation,
                    }
                    for flag in flags
                ],
            })

        # 6. Return employee history and statistics.
        return {
            "success": True,
            "employee": {
                "employee_id": employee.employee_id,
                "name": employee.name,
                "grade": employee.grade,
                "department": employee.department,
                "city_tier": employee.city_tier,
            },
            "statistics": {
                "total_claims": total_claims,
                "flagged_claims": flagged_claim_count,
            },
            "claim_history": claim_history,
        }

    finally:
        db.close()
