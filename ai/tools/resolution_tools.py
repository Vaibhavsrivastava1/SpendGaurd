
from database import SessionLocal
from models.flag import Flag
from models.resolution import Resolution
from models.user import User


ALLOWED_ACTIONS = {
    "APPROVE",
    "REJECT",
    "INFO_REQUESTED",
}


def draft_resolution(
    flag_id: int,
    recommended_action: str,
    draft_reason: str,
    created_by: int,
) -> dict:
    """
    Create a pending resolution recommendation.

    This tool never approves or rejects a claim.
    Final decisions must be made by an authorized controller.
    """

    action = recommended_action.strip().upper()

    if action not in ALLOWED_ACTIONS:
        return {
            "success": False,
            "error": "Invalid recommendation action."
        }

    if not draft_reason or not draft_reason.strip():
        return {
            "success": False,
            "error": "A justification is required."
        }

    db = SessionLocal()

    try:
        flag = db.get(Flag, flag_id)

        if flag is None:
            return {
                "success": False,
                "error": f"Flag {flag_id} not found."
            }

        user = db.get(User, created_by)

        if user is None:
            return {
                "success": False,
                "error": f"User {created_by} not found."
            }

        resolution = Resolution(
            flag_id=flag_id,
            recommended_action=action,
            status="PENDING",
            draft_reason=draft_reason.strip(),
            created_by=created_by,
        )

        db.add(resolution)
        db.commit()
        db.refresh(resolution)

        return {
            "success": True,
            "message": "Recommendation created. Controller approval required.",
            "resolution": {
                "resolution_id": resolution.resolution_id,
                "flag_id": resolution.flag_id,
                "recommended_action": resolution.recommended_action,
                "status": resolution.status,
                "draft_reason": resolution.draft_reason,
            }
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
