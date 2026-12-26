
from typing import Any, TypedDict, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AuditAgentState(TypedDict, total=False):

    # Conversation history
    messages: Annotated[list[BaseMessage], add_messages]

    # Claim being investigated
    claim_id: int

    # Investigation results
    claim_data: dict
    employee_history: list
    policy_evidence: dict

    # Agent recommendation
    recommendation: dict

    # Execution tracking
    tool_call_count: int
    tool_rounds: int
    completed_tools: list[str]
    tool_results: list[dict[str, Any]]
