
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class ResolutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resolution_id: int
    flag_id: int
    recommended_action: Literal[
        "APPROVE",
        "REJECT",
        "INFO_REQUESTED",
    ]
    status: Literal[
        "PENDING",
        "APPROVED",
        "REJECTED",
        "INFO_REQUESTED",
    ]
    draft_reason: str
    created_at: datetime


class ResolutionDraftRequest(BaseModel):
    recommended_action: Literal[
        "APPROVE",
        "REJECT",
        "INFO_REQUESTED",
    ]

    draft_reason: str = Field(
        ...,
        min_length=10,
        max_length=2000,
    )


class ResolutionDecisionRequest(BaseModel):
    decision: Literal[
        "APPROVED",
        "REJECTED",
        "INFO_REQUESTED",
    ]
