
from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_claims: int
    total_flags: int
    open_flags: int
    high_severity_flags: int
    total_spend_inr: float


class DepartmentSpend(BaseModel):
    department: str
    claim_count: int
    total_spend_inr: float
    average_spend_inr: float
    flagged_claim_count: int


class FlagDistribution(BaseModel):
    severity: str
    count: int
