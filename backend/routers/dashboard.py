
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from models import User
from dependencies import get_db ,get_current_user
from services.dashboard_service import (
    get_dashboard_summary,
    get_department_spend,
    get_flag_distribution,
    get_recent_flags,
)

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
     
)


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db ) ,  current_user: User = Depends(get_current_user)):
    return get_dashboard_summary(db)


@router.get("/department-spend")
def department_spend(db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    return get_department_spend(db)


@router.get("/flag-distribution")
def flag_distribution(db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    return get_flag_distribution(db)


@router.get("/recent-flags")
def recent_flags(
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_recent_flags(db, limit)
