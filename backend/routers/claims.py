
from fastapi import APIRouter, Depends, HTTPException
from fastapi import UploadFile, File, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models import Claim, ClaimLine, Employee ,User
from schemas.claim import ClaimResponse
from fastapi import Query

from datetime import date
from decimal import Decimal, InvalidOperation
from fastapi import UploadFile, File
from sqlalchemy.exc import IntegrityError
from dependencies import get_db, get_current_user, require_role
from schemas.claim import ClaimImportResponse
from services.claim_service import (
    get_claim_by_id,
    get_claims,
    import_claims_from_csv
)

router = APIRouter(
    prefix="/claims",
    tags=["Claims"]
)
@router.post("/import")
async def import_claims(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("APPROVER"))
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported"
        )

    try:
        content = (await file.read()).decode("utf-8-sig")

        return import_claims_from_csv(
            db=db,
            csv_content=content
        )

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="CSV must use UTF-8 encoding"
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    finally:
        await file.close()

@router.get("/filter", response_model=list[ClaimResponse])
def filter_claims(
    department: str | None = None,
    status: str | None = None,
    category: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    statement = (
        select(Claim)
        .options(selectinload(Claim.lines))
    )

    if department:
        statement = (
            statement
            .join(Claim.employee)
            .where(Employee.department == department)
        )

    if status:
        statement = statement.where(Claim.status == status)

    if category:
        statement = (
            statement
            .join(Claim.lines)
            .where(ClaimLine.category == category)
        )

    statement = (
        statement
        .distinct()
        .order_by(Claim.claim_id)
        .offset(skip)
        .limit(limit)
    )

    claims = db.scalars(statement).all()

    return claims
    


@router.get("/{claim_id}", response_model=ClaimResponse)
def get_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return get_claim_by_id(db,claim_id)

@router.get("/", response_model=list[ClaimResponse])
def get_all_claims(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_claims(db , skip , limit)

