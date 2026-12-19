
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session


from dependencies import get_current_user ,get_db
from models import User
from schemas.flag import FlagResponse, FlagDetailResponse
from services.flag_service import (
    fetch_flags,
    count_flags as get_flags_count,
    get_flag_by_id,
)

router = APIRouter(
    prefix="/flags",
    tags=["Flags"]
)


@router.get("/count")
def count_flags(
    rule_code: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    department: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    claim_id: int | None = Query(default=None, ge=1)

):
    total = get_flags_count(
        db=db,
        rule_code=rule_code,
        severity=severity,
        status=status,
        department=department,
        search=search,
        claim_id=claim_id
    )

    return {"total": total}


@router.get("/", response_model=list[FlagResponse])
def get_flags(
    rule_code: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    department: str | None = None,
    search: str | None = None,
    sort_by: str = Query(default="newest", pattern="^(newest|score)$"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=15, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    claim_id: int | None = Query(default=None, ge=1)
):
    return fetch_flags(
        db=db,
        rule_code=rule_code,
        severity=severity,
        status=status,
        department=department,
        search=search,
        sort_by=sort_by,
        skip=skip,
        limit=limit,
        claim_id=claim_id
    )


@router.get("/{flag_id}", response_model=FlagDetailResponse)
def get_flag_detail(
    flag_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_flag_by_id(db, flag_id)

