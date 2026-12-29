
from sqlalchemy import select

from database import SessionLocal
from models.claim import Claim
from models.employee import Employee
from models.claim_line import ClaimLine
from models.flag import Flag
from models.user import User


def get_employee_history(
    employee_id: int,
    actor_user_id: int,
    relevant_category: str | None = None,
    limit: int = 5,
) -> dict:
    """
    Retrieve employee history with complete statistics
    and a limited set of relevant historical claims.

    USER: Can access only their own employee history.
    APPROVER: Can access any employee's history.
    """

    if employee_id <= 0 or actor_user_id <= 0:
        return {
            "success": False,
            "error": "Invalid employee or user ID."
        }

    limit = max(1, min(limit, 5))
    db = SessionLocal()

    try:
        # 1. Validate authenticated actor.
        actor = db.get(User, actor_user_id)

        if actor is None:
            return {
                "success": False,
                "error": "Authenticated user not found."
            }

        # 2. Enforce authorization.
        if actor.role == "USER":
            if actor.employee_id is None:
                return {
                    "success": False,
                    "error": "User account is not linked to an employee."
                }

            if actor.employee_id != employee_id:
                return {
                    "success": False,
                    "error": "Not authorized to access this employee's history."
                }

        elif actor.role != "APPROVER":
            return {
                "success": False,
                "error": "Not authorized to access employee history."
            }

        # 3. Retrieve employee.
        employee = db.get(Employee, employee_id)

        if employee is None:
            return {
                "success": False,
                "error": f"Employee {employee_id} not found."
            }

        # 4. Retrieve all historical claims for statistics.
        claims_statement = (
            select(Claim)
            .where(Claim.employee_id == employee_id)
            .order_by(Claim.claim_date.desc())
        )

        claims = db.execute(claims_statement).scalars().all()

        claim_ids = [claim.claim_id for claim in claims]

        # Fetch flags in one query.
        flags_by_claim = {}

        if claim_ids:
            flags_statement = (
                select(Flag)
                .where(Flag.claim_id.in_(claim_ids))
            )

            all_flags = db.execute(flags_statement).scalars().all()

            for flag in all_flags:
                flags_by_claim.setdefault(flag.claim_id, []).append(flag)

        # 5. Calculate complete statistics.
        flagged_claim_ids = {
            claim_id
            for claim_id, flags in flags_by_claim.items()
            if flags
        }

        all_flag_list = [
            flag
            for flags in flags_by_claim.values()
            for flag in flags
        ]

        flag_status_counts = {}

        for flag in all_flag_list:
            status = flag.status or "UNKNOWN"
            flag_status_counts[status] = (
                flag_status_counts.get(status, 0) + 1
            )

        # 6. Rank claims by relevance.
        def relevance_score(claim):
            score = 0
            flags = flags_by_claim.get(claim.claim_id, [])

            if flags:
                score += 2

            if any(
                flag.status == "OPEN"
                for flag in flags
            ):
                score += 3

            return score

        # First fetch line items for claims when determining category relevance.
        line_statement = (
            select(ClaimLine)
            .where(ClaimLine.claim_id.in_(claim_ids))
        ) if claim_ids else None

        all_lines = (
            db.execute(line_statement).scalars().all()
            if line_statement is not None else []
        )

        lines_by_claim = {}

        for line in all_lines:
            lines_by_claim.setdefault(line.claim_id, []).append(line)

        ranked_claims = sorted(
            claims,
            key=lambda claim: (
                (
                    any(
                        (line.category or "").lower()
                        == relevant_category.lower()
                        for line in lines_by_claim.get(claim.claim_id, [])
                    )
                    if relevant_category else False
                ),
                relevance_score(claim),
                claim.claim_date,
            ),
            reverse=True,
        )

        selected_claims = ranked_claims[:limit]

        # 7. Build compact historical details.
        claim_history = []

        for claim in selected_claims:
            lines = lines_by_claim.get(claim.claim_id, [])
            flags = flags_by_claim.get(claim.claim_id, [])

            claim_history.append({
                "claim_id": claim.claim_id,
                "claim_date": str(claim.claim_date),
                "status": claim.status,
                "line_items": [
                    {
                        "category": line.category,
                        "amount": float(line.amount),
                        "currency": line.currency,
                    }
                    for line in lines[:3]
                ],
                "flags": [
                    {
                        "rule_code": flag.rule_code,
                        "severity": flag.severity,
                        "status": flag.status,
                    }
                    for flag in flags[:3]
                ],
            })

        # 8. Return compact result.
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
                "total_claims": len(claims),
                "flagged_claims": len(flagged_claim_ids),
                "unflagged_claims": (
                    len(claims) - len(flagged_claim_ids)
                ),
                "total_flags": len(all_flag_list),
                "flag_status_counts": flag_status_counts,
            },
            "history_returned": len(claim_history),
            "claim_history": claim_history,
        }

    finally:
        db.close()
