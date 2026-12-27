
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dependencies import get_db, require_role
from models import User
from schemas.resolution import (
    ResolutionDraftRequest,
    ResolutionResponse,
    ResolutionDecisionRequest,
)
from services.resolution_service import (
    resolve_resolution,
    create_recommendation,
)


router = APIRouter(
    prefix="/flags",
    tags=["Resolutions"],
)


@router.post(
    "/{flag_id}/resolve",
    response_model=ResolutionResponse,
)
def resolve_flag(
    flag_id: int,
    request: ResolutionDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("APPROVER")),
):
    try:
        return resolve_resolution(
            db=db,
            flag_id=flag_id,
            decision=request.decision,
            user_id=current_user.user_id,
        )

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )


@router.post(
    "/{flag_id}/recommend",
    response_model=ResolutionResponse,
    status_code=201,
)
def create_recommend(
    flag_id: int,
    request: ResolutionDraftRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("APPROVER")),
):
    try:
        return create_recommendation(
            db=db,
            flag_id=flag_id,
            recommended_action=request.recommended_action,
            draft_reason=request.draft_reason,
            user_id=current_user.user_id,
        )

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
