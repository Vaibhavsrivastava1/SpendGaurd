
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from dependencies import get_db ,get_current_user ,require_role
from models import Flag, Resolution,User
from schemas.resolution import (
    ResolutionDraftRequest,
    ResolutionResponse, ResolutionDecisionRequest
)
from services.resolution_service import resolve_resolution

router = APIRouter(
    prefix="/flags",
    tags=["Resolutions"]
)

@router.post(
    "/{flag_id}/resolve",
    response_model=ResolutionResponse
)
def resolve_flag(
    flag_id: int,
    request: ResolutionDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("APPROVER"))
):
    resolution = db.scalar(
        select(Resolution)
        .where(
            Resolution.flag_id == flag_id,
            Resolution.status == "PENDING"
        )
        .order_by(Resolution.resolution_id.desc())
    )

    if resolution is None:
        raise HTTPException(
            status_code=404,
            detail="Pending resolution not found"
        )

    return resolve_resolution(
        db=db,
        flag_id=flag_id,
        user_id=current_user.user_id,  # Temporary placeholder; JWT user will replace this.
        decision=request.decision
    )



@router.post(
    "/{flag_id}/recommend",
    response_model=ResolutionResponse,
    status_code=201
)
def create_recommendation(
    flag_id: int,
    request: ResolutionDraftRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    flag = db.scalar(
        select(Flag).where(Flag.flag_id == flag_id)
    )

    if flag is None:
        raise HTTPException(
            status_code=404,
            detail="Flag not found"
        )

    if flag.status != "OPEN":
        raise HTTPException(
            status_code=409,
            detail="Flag is not open for recommendation"
        )

    resolution = Resolution(
        flag_id=flag_id,
        recommended_action=request.recommended_action,
        status="PENDING",
        draft_reason=request.draft_reason,
        created_by=current_user.user_id
    )

    try:
        db.add(resolution)
        db.commit()
        db.refresh(resolution)
        return resolution
    except Exception:
        db.rollback()
        raise
