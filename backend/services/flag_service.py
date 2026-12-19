
from fastapi import HTTPException
from sqlalchemy import select, func, or_, cast, String 
from sqlalchemy.orm import Session, selectinload
from models import Flag, Claim, Employee


def build_flag_filters(
    rule_code=None,
    department=None,
    severity=None,
    status=None,
    search=None,
    claim_id = None
):
    statement = select(Flag)

    if rule_code:
        statement = statement.where(Flag.rule_code == rule_code)

    if severity:
        statement = statement.where(Flag.severity == severity)

    if status:
        statement = statement.where(Flag.status == status)
    if claim_id is not None:
        statement = statement.where(Flag.claim_id == claim_id)    
        

    if search:
        query = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                cast(Flag.flag_id, String).ilike(query),
                cast(Flag.claim_id, String).ilike(query),
                Flag.rule_code.ilike(query),
                Flag.explanation.ilike(query),
            )
        )
    

    if department:
        statement = (
            statement
            .join(Flag.claim)
            .join(Claim.employee)
            .where(Employee.department == department)
        )

    return statement


def fetch_flags(
    db: Session,
    rule_code: str | None = None,
    department: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    search: str | None = None,
    sort_by: str = "newest",
    skip: int = 0,
    limit: int = 15,
    claim_id=None
):
    statement = build_flag_filters(
        rule_code=rule_code,
        department=department,
        severity=severity,
        status=status,
        search=search,
        claim_id=claim_id
    )

    if sort_by == "score":
        statement = statement.order_by(
            Flag.score.desc(),
            Flag.flag_id.desc(),
        )
    else:
        statement = statement.order_by(Flag.flag_id.desc())

    statement = (
        statement
        .options(selectinload(Flag.claim))
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


def count_flags(
    db: Session,
    rule_code: str | None = None,
    department: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    search: str | None = None,
    claim_id=None
):
    statement = build_flag_filters(
        rule_code=rule_code,
        department=department,
        severity=severity,
        status=status,
        search=search,
        claim_id=claim_id
    )

    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )

    return db.scalar(count_statement) or 0


def get_flag_by_id(db: Session, flag_id: int):
    statement = (
        select(Flag)
        .options(
            selectinload(Flag.claim)
            .selectinload(Claim.lines)
        )
        .where(Flag.flag_id == flag_id)
    )

    flag = db.scalar(statement)

    if flag is None:
        raise HTTPException(404, "Flag not found")

    return flag
