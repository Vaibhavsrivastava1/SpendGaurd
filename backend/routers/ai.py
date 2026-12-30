
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage

from models import User, Claim
from dependencies import get_current_user, get_db
from ai.agent.graph import build_audit_graph
from ai.rag.policy_search import search_policy
from ai.rag.answer_generator import generate_policy_answer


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
            "Do not invent information. "
            "Do not approve or reject the claim."
        ),
        min_length=10,
        max_length=2000
    )

    include_employee_history: bool = False
    allow_draft_resolution: bool = False

class PolicyChatRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=1000
    )
    grade: str | None = None
    city_tier: str | None = None
    amount_inr: float | None = Field(
        default=None,
        gt=0
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20
    )    


@router.post("/investigate/{claim_id}")
def investigate_claim(
    claim_id: int,
    request: InvestigationRequest = InvestigationRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if claim_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID"
        )

    claim = db.get(Claim, claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    # USER accounts can access only their own claims.
    if current_user.role == "USER":

        if current_user.employee_id is None:
            raise HTTPException(
                status_code=403,
                detail="Your account is not linked to an employee"
            )

        if claim.employee_id != current_user.employee_id:
            raise HTTPException(
                status_code=403,
                detail="You can only investigate your own claims"
            )

    # APPROVER accounts can access claims across employees.
    elif current_user.role != "APPROVER":
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to investigate claims"
        )

    # Only explicitly requested capabilities are enabled.
    include_employee_history = request.include_employee_history

    allow_draft_resolution = request.allow_draft_resolution

    # Resolution drafting is restricted to APPROVER accounts.
    if allow_draft_resolution and current_user.role != "APPROVER":
        raise HTTPException(
            status_code=403,
            detail="Only approvers can draft resolutions"
        )

    try:
        graph = build_audit_graph(
            actor_user_id=current_user.user_id,
            include_employee_history=include_employee_history,
            allow_draft_resolution=allow_draft_resolution,
        )

        initial_state = {
            "messages": [
                HumanMessage(
                    content=f"""
                    Investigate claim {claim_id}.

                    Instructions:
                    {request.instructions}

                    Employee history requested:
                    {include_employee_history}

                    Resolution drafting explicitly enabled:
                    {allow_draft_resolution}

                    Never invent information.
                    Never approve or reject a claim.
                    Any resolution must remain a recommendation
                    for an authorized human controller.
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
            "employee_history_included": include_employee_history,
            "resolution_drafting_enabled": allow_draft_resolution,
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


@router.post("/policy-chat")
def policy_chat(
    request: PolicyChatRequest,
    current_user: User = Depends(get_current_user)
):
    try:
        # Retrieve relevant structured and semantic policy evidence.
        evidence = search_policy(
            query=request.question,
            grade=request.grade,
            city_tier=request.city_tier,
            amount_inr=request.amount_inr,
            top_k=request.top_k
        )

        # Generate an answer using only the retrieved evidence.
        result = generate_policy_answer(
            query=request.question,
            evidence=evidence
        )

        return {
            "success": True,
            "question": request.question,
            "answer": result.get("answer", ""),
            "citations": result.get("citations", [])
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception:
        logger.exception("Policy chat failed")

        raise HTTPException(
            status_code=500,
            detail="Policy assistant failed. Check server logs."
        )
    
    
