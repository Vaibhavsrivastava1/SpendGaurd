
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from models import User
from dependencies import get_current_user
from ai.agent.graph import build_audit_graph
from langchain_core.messages import HumanMessage

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ai",
    tags=["AI Audit Agent"]
)


class InvestigationRequest(BaseModel):
    instructions: str = Field(
        default=(
            "Investigate ONLY the specified expense claim. "
            "Retrieve its claim details and associated flags. "
            "Convert its expense amounts into INR. "
            "Search relevant expense policies. "
            "Do NOT retrieve employee history or other claims. "
            "Do NOT create a resolution."
        ),
        min_length=10,
        max_length=2000
    )


@router.post("/investigate/{claim_id}")
def investigate_claim(
    claim_id: int,
    request: InvestigationRequest = InvestigationRequest(),
    current_user: User = Depends(get_current_user)
):
    if claim_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID"
        )

    try:
        # Build the existing LangGraph agent for this authenticated user.
        graph = build_audit_graph(
            actor_user_id=current_user.user_id
        )

        initial_state = {
            "messages": [
                HumanMessage(
                    content=f"""
                    Investigate claim {claim_id}.

                    Instructions:
                    {request.instructions}

                    Do not invent information.
                    Do not create a resolution.
                    Do not approve or reject the claim.
                    """
                )
            ],
            "claim_id": claim_id,
            "tool_call_count": 0,
            "tool_rounds": 0,
            "completed_tools": [],
            "tool_results": [],
        }

        result = graph.invoke(
            initial_state,
            config={"recursion_limit": 25}
        )

        messages = result.get("messages", [])

        final_message = next(
            (
                message
                for message in reversed(messages)
                if message.type == "ai" and not message.tool_calls
            ),
            None
        )

        if final_message is None:
            raise RuntimeError(
                "Audit agent did not produce a final response"
            )

        return {
            "success": True,
            "claim_id": claim_id,
            "investigated_by": current_user.user_id,
            "report": final_message.content,
            "tool_results": result.get("tool_results", []),
            "tool_rounds": result.get("tool_rounds", 0),
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "AI investigation failed for claim_id=%s",
            claim_id
        )

        raise HTTPException(
            status_code=500,
            detail="AI investigation failed. Check server logs."
        )
