from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models import Flag, Claim, Employee


def fetch_flags(
    db: Session,
    rule_code: str | None = None,
    department: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 10
):
    statement = select(Flag)

    if rule_code:
        statement = statement.where(
            Flag.rule_code == rule_code
        )

    if severity:
        statement = statement.where(
            Flag.severity == severity
        )

    if status:
        statement = statement.where(
            Flag.status == status
        )

    if department:
        statement = (
            statement
            .join(Flag.claim)
            .join(Claim.employee)
            .where(Employee.department == department)
        )

    statement = (
        statement
        .options(selectinload(Flag.claim))
        .order_by(Flag.flag_id)
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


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
