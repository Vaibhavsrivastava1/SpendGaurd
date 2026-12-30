
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ClaimImportResponse(BaseModel):
    message: str
    imported_count: int


class ClaimLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    line_id: int
    merchant: str
    category: str
    amount: Decimal
    currency: str
    receipt_hash: str


class EmployeeBriefResponse(BaseModel):
    employee_id: int
    name: str
    grade: str
    department: str
    city_tier: str

    model_config = ConfigDict(from_attributes=True)


class ClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    claim_id: int
    employee_id: int
    claim_date: date
    submission_date: date
    status: str
    employee: EmployeeBriefResponse
    lines: list[ClaimLineResponse]
