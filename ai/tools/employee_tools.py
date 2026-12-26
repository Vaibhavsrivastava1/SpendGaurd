
from sqlalchemy import select, func

from database import SessionLocal
from models.claim import Claim
from models.employee import Employee
from models.claim_line import ClaimLine
from models.flag import Flag


def get_employee_history(employee_id: int) -> dict:
    """
    Retrieve an employee's historical claims,
    associated flags, and expense statistics.
    """

    db = SessionLocal()

    try:
        employee = db.get(Employee, employee_id)

        if employee is None:
            return {
                "success": False,
                "error": f"Employee {employee_id} not found."
            }

        statement = (
            select(Claim)
            .where(Claim.employee_id == employee_id)
            .order_by(Claim.claim_date.desc())
        )

        claims = db.execute(statement).scalars().all()

        claim_history = []
        total_claims = len(claims)
        flagged_claim_count = 0

        for claim in claims:

            lines_statement = (
                select(ClaimLine)
                .where(ClaimLine.claim_id == claim.claim_id)
            )

            lines = db.execute(
                lines_statement
            ).scalars().all()

            flags_statement = (
                select(Flag)
                .where(Flag.claim_id == claim.claim_id)
            )

            flags = db.execute(
                flags_statement
            ).scalars().all()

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
