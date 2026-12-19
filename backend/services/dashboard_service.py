
from sqlalchemy import func
from sqlalchemy.orm import Session

from models.claim import Claim
from models.flag import Flag
from models.department_summary import DepartmentSpendSummary


def get_dashboard_summary(db: Session):
    total_claims = db.query(func.count(Claim.claim_id)).scalar() or 0

    total_flags = db.query(func.count(Flag.flag_id)).scalar() or 0

    open_flags = (
        db.query(func.count(Flag.flag_id))
        .filter(Flag.status == "OPEN")
        .scalar()
        or 0
    )

    high_severity_flags = (
        db.query(func.count(Flag.flag_id))
        .filter(func.upper(Flag.severity) == "HIGH")
        .scalar()
        or 0
    )

    total_spend = (
        db.query(func.coalesce(func.sum(
            DepartmentSpendSummary.total_spend_inr
        ), 0))
        .scalar()
    )

    return {
        "total_claims": total_claims,
        "total_flags": total_flags,
        "open_flags": open_flags,
        "high_severity_flags": high_severity_flags,
        "total_spend_inr": float(total_spend),
    }


def get_department_spend(db: Session):
    records = (
        db.query(DepartmentSpendSummary)
        .order_by(DepartmentSpendSummary.total_spend_inr.desc())
        .all()
    )

    return [
        {
            "department": row.department,
            "claim_count": row.claim_count,
            "total_spend_inr": float(row.total_spend_inr),
            "average_spend_inr": float(row.average_spend_inr),
            "flagged_claim_count": row.flagged_claim_count,
        }
        for row in records
    ]


def get_flag_distribution(db: Session):
    records = (
        db.query(
            Flag.severity,
            func.count(Flag.flag_id).label("count"),
        )
        .group_by(Flag.severity)
        .all()
    )

    return [
        {"severity": severity, "count": count}
        for severity, count in records
    ]


def get_recent_flags(db: Session, limit: int = 10):
    records = (
        db.query(Flag)
        .order_by(Flag.flag_id.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "flag_id": flag.flag_id,
            "claim_id": flag.claim_id,
            "rule_code": flag.rule_code,
            "severity": flag.severity,
            "score": flag.score,
            "status": flag.status,
            "explanation": flag.explanation,
        }
        for flag in records
    ]
