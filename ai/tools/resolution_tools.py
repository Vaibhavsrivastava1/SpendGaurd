
from database import SessionLocal
from models.user import User
from services.resolution_service import create_recommendation


ALLOWED_ACTIONS = {
    "APPROVE",
    "REJECT",
    "INFO_REQUESTED",
}


def draft_resolution(
    flag_id: int,
    recommended_action: str,
    draft_reason: str,
    actor_user_id: int,
) -> dict:
    """
    Create a pending resolution recommendation.

    Only authenticated APPROVER users can create recommendations.
    This tool never approves or rejects a claim.
    Final decisions must be made through the authorized controller.
    """
    if flag_id <= 0 or actor_user_id <= 0:
        return {
            "success": False,
            "error": "Invalid flag or user ID."
        }

    action = recommended_action.strip().upper()
    reason = draft_reason.strip() if draft_reason else ""

    if action not in ALLOWED_ACTIONS:
        return {
            "success": False,
            "error": "Invalid recommendation action. Use APPROVE, REJECT, or INFO_REQUESTED."
        }

    if len(reason) < 10 or len(reason) > 2000:
        return {
            "success": False,
            "error": "Justification must contain between 10 and 2000 characters."
        }

    db = SessionLocal()

    try:
        # 1. Validate the authenticated actor.
        user = db.get(User, actor_user_id)

        if user is None:
            return {
                "success": False,
                "error": "Authenticated user not found."
            }

        # 2. Only APPROVER users can create recommendations.
        if user.role != "APPROVER":
            return {
                "success": False,
                "error": "Only approvers can create resolution recommendations."
            }

        # 3. Create the recommendation through the service.
        # The service also validates the flag and its OPEN status,
        # and writes the audit log in the same transaction.
        resolution = create_recommendation(
            db=db,
            flag_id=flag_id,
            recommended_action=action,
            draft_reason=reason,
            user_id=actor_user_id,
        )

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

    except ValueError as exc:
        db.rollback()
        return {
            "success": False,
            "error": str(exc)
        }

    except Exception:
        db.rollback()
        return {
            "success": False,
            "error": "Unable to create recommendation due to an internal error."
        }

    finally:
        db.close()

