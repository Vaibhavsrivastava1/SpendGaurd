from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Resolution, Flag, AuditLog

def create_recommendation(
    db: Session,
    flag_id: int,
    recommended_action: str,
    draft_reason: str,
    user_id: int
):
    flag = db.get(Flag, flag_id)

    if not flag:
        raise ValueError("Flag not found")

    if flag.status != "OPEN":
        raise ValueError("Only open flags can receive recommendations")

    resolution = Resolution(
        flag_id=flag_id,
        recommended_action=recommended_action,
        status="PENDING",
        draft_reason=draft_reason,
        created_by=user_id
    )

    db.add(resolution)
    db.commit()
    db.refresh(resolution)

    return resolution

def resolve_resolution(
    db: Session,
    flag_id: int,
    user_id: int,
    decision: str
):
    status_mapping = {
        "APPROVED": "APPROVED",
        "REJECTED": "REJECTED",
        "INFO_REQUESTED": "INFO_REQUESTED"
    }

    if decision not in status_mapping:
        raise HTTPException(400, "Invalid resolution decision")

    try:
        # Lock the flag to prevent concurrent decisions.
        flag = db.scalar(
            select(Flag)
            .where(Flag.flag_id == flag_id)
            .with_for_update()
        )

        if flag is None:
            raise HTTPException(404, "Flag not found")

        # Lock the latest pending resolution.
        resolution = db.scalar(
            select(Resolution)
            .where(
                Resolution.flag_id == flag_id,
                Resolution.status == "PENDING"
            )
            .order_by(Resolution.resolution_id.desc())
            .with_for_update()
        )

        if resolution is None:
            raise HTTPException(404, "Pending resolution not found")

        old_resolution_status = resolution.status
        old_flag_status = flag.status

        new_status = status_mapping[decision]

        resolution.status = new_status
        resolution.approved_by = user_id
        flag.status = new_status

        db.add_all([
            AuditLog(
                user_id=user_id,
                entity_type="RESOLUTION",
                entity_id=resolution.resolution_id,
                action="RESOLUTION_STATUS_CHANGED",
                old_value={"status": old_resolution_status},
                new_value={"status": new_status}
            ),
            AuditLog(
                user_id=user_id,
                entity_type="FLAG",
                entity_id=flag.flag_id,
                action="FLAG_STATUS_CHANGED",
                old_value={"status": old_flag_status},
                new_value={"status": new_status}
            )
        ])

        db.commit()
        db.refresh(resolution)

        return resolution

    except Exception:
        db.rollback()
        raise
