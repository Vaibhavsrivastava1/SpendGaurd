
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException

from models import Resolution, Flag, AuditLog, User


ALLOWED_RECOMMENDATIONS = {
    "APPROVE", "REJECT", "INFO_REQUESTED"
}

ALLOWED_DECISIONS = {
    "APPROVED", "REJECTED", "INFO_REQUESTED"
}


def create_recommendation(
    db: Session,
    flag_id: int,
    recommended_action: str,
    draft_reason: str,
    user_id: int,
):
    """
    Create an AI-generated resolution recommendation.

    Only authorized APPROVER users can create recommendations.
    The recommendation remains PENDING until a human controller
    makes the final decision.
    """

    if flag_id <= 0 or user_id <= 0:
        raise ValueError("Invalid flag or user ID")

    try:
        # 1. Validate the authenticated user.
        user = db.get(User, user_id)

        if user is None:
            raise ValueError("Authenticated user not found")

        if user.role != "APPROVER":
            raise ValueError(
                "Only approvers can create resolution recommendations"
            )

        # 2. Lock the flag to prevent concurrent recommendation creation.
        flag = db.scalar(
            select(Flag)
            .where(Flag.flag_id == flag_id)
            .with_for_update()
        )

        if flag is None:
            raise ValueError("Flag not found")

        if flag.status != "OPEN":
            raise ValueError(
                "Only open flags can receive recommendations"
            )

        # 3. Validate the recommendation action.
        if recommended_action not in ALLOWED_RECOMMENDATIONS:
            raise ValueError("Invalid recommendation action")

        if not draft_reason or not 10 <= len(draft_reason.strip()) <= 2000:
            raise ValueError(
                "Justification must contain between 10 and 2000 characters"
            )

        # 4. Create pending recommendation.
        resolution = Resolution(
            flag_id=flag_id,
            recommended_action=recommended_action,
            status="PENDING",
            draft_reason=draft_reason.strip(),
            created_by=user_id,
        )

        db.add(resolution)
        db.flush()

        # 5. Record recommendation creation.
        db.add(
            AuditLog(
                user_id=user_id,
                entity_type="RESOLUTION",
                entity_id=resolution.resolution_id,
                action="RECOMMENDATION_CREATED",
                old_value=None,
                new_value={
                    "flag_id": flag_id,
                    "recommended_action": recommended_action,
                    "draft_reason": draft_reason.strip(),
                    "status": "PENDING",
                },
            )
        )

        # 6. Commit recommendation and audit log atomically.
        db.commit()
        db.refresh(resolution)

        return resolution

    except Exception:
        db.rollback()
        raise


def resolve_resolution(
    db: Session,
    flag_id: int,
    user_id: int,
    decision: str,
):
    """
    Apply a human controller's final decision.

    Only APPROVER users can resolve recommendations.

    The resolution and associated flag are updated in one
    transaction, with audit logs for both changes.
    """

    if flag_id <= 0 or user_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid flag or user ID",
        )

    decision = decision.strip().upper() if decision else ""

    if decision not in ALLOWED_DECISIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid resolution decision",
        )

    try:
        # 1. Validate the authenticated user.
        user = db.get(User, user_id)

        if user is None or user.role != "APPROVER":
            raise HTTPException(
                status_code=403,
                detail="Only authorized approvers can resolve recommendations",
            )

        # 2. Lock the flag to prevent concurrent decisions.
        flag = db.scalar(
            select(Flag)
            .where(Flag.flag_id == flag_id)
            .with_for_update()
        )

        if flag is None:
            raise HTTPException(
                status_code=404,
                detail="Flag not found",
            )

        if flag.status != "OPEN":
            raise HTTPException(
                status_code=409,
                detail="This flag is no longer open",
            )

        # 3. Lock the latest pending recommendation.
        resolution = db.scalar(
            select(Resolution)
            .where(
                Resolution.flag_id == flag_id,
                Resolution.status == "PENDING",
            )
            .order_by(Resolution.resolution_id.desc())
            .with_for_update()
        )

        if resolution is None:
            raise HTTPException(
                status_code=404,
                detail="Pending resolution not found",
            )

        # 4. Capture previous values for audit history.
        old_resolution_status = resolution.status
        old_flag_status = flag.status

        # 5. Apply the human decision.
        resolution.status = decision
        resolution.approved_by = user_id
        flag.status = decision

        # 6. Record resolution status change.
        db.add(
            AuditLog(
                user_id=user_id,
                entity_type="RESOLUTION",
                entity_id=resolution.resolution_id,
                action="RESOLUTION_STATUS_CHANGED",
                old_value={
                    "status": old_resolution_status,
                },
                new_value={
                    "status": decision,
                    "decision": decision,
                },
            )
        )

        # 7. Record flag status change.
        db.add(
            AuditLog(
                user_id=user_id,
                entity_type="FLAG",
                entity_id=flag.flag_id,
                action="FLAG_STATUS_CHANGED",
                old_value={
                    "status": old_flag_status,
                },
                new_value={
                    "status": decision,
                },
            )
        )

        # 8. Commit all changes atomically.
        db.commit()
        db.refresh(resolution)

        return resolution

    except Exception:
        db.rollback()
        raise
