from pydantic import BaseModel, Field
from datetime import datetime
from pydantic import ConfigDict


class ResolutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resolution_id: int
    flag_id: int
    recommended_action: str
    status: str
    draft_reason: str
    created_at: datetime

class ResolutionDraftRequest(BaseModel):
    recommended_action: str = Field(
        ...,
        pattern="^(APPROVE|REQUEST_INFORMATION|REJECT)$"
    )
    draft_reason: str = Field(
        ...,
        min_length=10,
        max_length=2000
    )

class ResolutionDecisionRequest(BaseModel):
    decision: str = Field(
        ...,
        pattern="^(APPROVED|REJECTED|INFO_REQUESTED)$"
    )    
