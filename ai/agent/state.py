
from typing import Any, TypedDict, Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AuditAgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]

    claim_id: int

    claim_data: dict[str, Any]
    employee_history: list[dict[str, Any]]
    policy_evidence: dict[str, Any]
    recommendation: dict[str, Any]

    tool_call_count: int
    tool_rounds: int

    completed_tools: list[str]
    tool_results: list[dict[str, Any]]
