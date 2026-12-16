

from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class FlagClaimLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    line_id: int
    merchant: str
    category: str
    amount: Decimal
    currency: str


class FlagClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    claim_id: int
    employee_id: int
    claim_date: date
    submission_date: date
    status: str
    lines: list[FlagClaimLineResponse]


class FlagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    flag_id: int
    claim_id: int
    rule_code: str
    severity: str
    score: float
    status: str
    explanation: str


class FlagDetailResponse(FlagResponse):
    claim: FlagClaimResponse

