
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import SessionLocal
from dependencies import get_db ,get_current_user
from models import Flag, Claim, Employee ,User
from schemas.flag import FlagResponse
from fastapi import HTTPException
from sqlalchemy.orm import selectinload

from schemas.flag import FlagDetailResponse
from services.flag_service import fetch_flags, get_flag_by_id

router = APIRouter(
    prefix="/flags",
    tags=["Flags"]
)


@router.get("/", response_model=list[FlagResponse])
def get_flags(
    rule_code: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    department: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    
):
    return fetch_flags(
        db=db,
        rule_code=rule_code,
        severity=severity,
        status=status,
        department=department,
        skip=skip,
        limit=limit
    )
@router.get("/{flag_id}", response_model=FlagDetailResponse)
def get_flag_detail(
    flag_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    flag = get_flag_by_id(db, flag_id)

    if not flag:
        raise HTTPException(
            status_code=404,
            detail="Flag not found"
        )
   

    return flag
