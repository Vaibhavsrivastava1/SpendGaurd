
import json
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import StateGraph, START, END

from ai.agent.state import AuditAgentState
from ai.agent.llm import llm, get_llm_with_tools
from ai.agent.tools import get_agent_tools


MAX_TOOL_ROUNDS = 8

SYSTEM_PROMPT = """
You are SpendGuard, an AI-powered corporate expense audit assistant.

Investigate expense claims using the available tools.

RULES:
1. Retrieve claim details before making factual statements.
2. Use tools to retrieve evidence instead of guessing.
3. Use currency conversion tools when required.
4. Search the policy before interpreting policy-related flags.
5. Retrieve employee history only when requested or necessary.
6. Use one tool at a time.
7. Never invent claim details, employee details, amounts or policy rules.
8. A duplicate or anomaly flag is an indicator, not proof of fraud.
9. Never approve or reject claims automatically.
10. Never create resolutions unless explicitly requested.
11. Final decisions must be made by an authorized human controller.

When all requested investigation steps are complete, provide a concise response.
"""


def build_verified_evidence(tool_results: list[dict]) -> dict:
    """
    Extract factual evidence exclusively from successful tool results.
    """

    evidence = {
        "claim": None,
        "employee": None,
        "line_items": [],
        "flags": [],
        "conversions": [],
        "employee_history": "Not retrieved",
        "policy_sources": [],
        "structured_policy": {},
    }

    for item in tool_results:

        if not item.get("success"):
            continue

        name = item.get("tool_name")
        result = item.get("result", {})

        if not isinstance(result, dict) or not result.get("success"):
            continue

        if name == "get_claim":
            evidence["claim"] = result.get("claim")
            evidence["employee"] = result.get("employee")
            evidence["line_items"] = result.get("line_items", [])
            evidence["flags"] = result.get("flags", [])

        elif name == "convert_expense_to_inr":
            evidence["conversions"].append({
                "original_amount": result.get("original_amount"),
                "original_currency": result.get("original_currency"),
                "exchange_rate": result.get("exchange_rate"),
                "amount_inr": result.get("amount_inr"),
                "target_currency": result.get("target_currency"),
            })

        elif name == "get_employee_history":
            evidence["employee_history"] = result

        elif name == "search_policy":
            policy = result.get("evidence", {})

            for source in policy.get("semantic_results", []):
                metadata = source.get("metadata", {})

                evidence["policy_sources"].append({
                    "document": metadata.get("document"),
                    "page": metadata.get("page"),
                    "section": metadata.get("section"),
                    "chunk_id": source.get("chunk_id"),
                    "content": source.get("content"),
                })

            evidence["structured_policy"] = (
                policy.get("structured_results", {})
            )

    return evidence


def build_factual_report(evidence: dict, analysis: str) -> str:
    """
    Build factual report sections using Python.
    The LLM provides only investigation interpretation.
    """

    claim = evidence.get("claim") or {}
    employee = evidence.get("employee") or {}

    lines = [
        "# SpendGuard Audit Investigation",
        "",
        "## 1. Claim Overview",
        f"- Claim ID: {claim.get('claim_id', 'Not available')}",
        f"- Employee ID: {claim.get('employee_id', 'Not available')}",
        f"- Claim Date: {claim.get('claim_date', 'Not available')}",
        f"- Submission Date: {claim.get('submission_date', 'Not available')}",
        f"- Status: {claim.get('status', 'Not available')}",
        "",
        "## 2. Employee Information",
        f"- Name: {employee.get('name', 'Not available')}",
        f"- Grade: {employee.get('grade', 'Not available')}",
        f"- Department: {employee.get('department', 'Not available')}",
        f"- City Tier: {employee.get('city_tier', 'Not available')}",
        "",
        "## 3. Expense Analysis",
    ]

    conversions = evidence.get("conversions", [])

    for line in evidence.get("line_items", []):
        lines.extend([
            f"- Merchant: {line.get('merchant', 'Not available')}",
            f"- Category: {line.get('category', 'Not available')}",
            f"- Amount: {line.get('amount')} {line.get('currency')}",
            f"- Receipt Hash: {line.get('receipt_hash', 'Not available')}",
        ])

        matching_conversion = next(
            (
                conversion
                for conversion in conversions
                if str(conversion.get("original_amount"))
                == str(line.get("amount"))
                and conversion.get("original_currency")
                == line.get("currency")
            ),
            None,
        )

        if matching_conversion:
            lines.append(
                f"- Converted Amount: "
                f"{matching_conversion.get('amount_inr')} INR"
            )

        lines.append("")

    lines.append("## 4. Detected Flags")

    for flag in evidence.get("flags", []):
        lines.extend([
            f"- Flag ID: {flag.get('flag_id', 'Not available')}",
            f"- Rule: {flag.get('rule_code', 'Not available')}",
            f"- Severity: {flag.get('severity', 'Not available')}",
            f"- Score: {flag.get('score', 'Not available')}",
            f"- Status: {flag.get('status', 'Not available')}",
            f"- Explanation: {flag.get('explanation', 'Not available')}",
            "",
        ])

    lines.extend([
        "## 5. Employee History",
        "",
    ])

    history = evidence.get("employee_history")

    if isinstance(history, dict):
        lines.append(json.dumps(history, indent=2, default=str))
    else:
        lines.append(str(history))

    lines.extend([
        "",
        "## 6. Retrieved Policy Evidence",
        "",
    ])

    sources = evidence.get("policy_sources", [])
    relevant_keywords = {
    "duplicate": ["duplicate", "receipt"],
    "split": ["split", "approval threshold"],
    "transport": ["transport", "travel", "taxi", "fuel"],
    "meal": ["meal", "food", "restaurant"],
    "hotel": ["hotel", "accommodation", "lodging"],
}

    active_keywords = set()

    for flag in evidence.get("flags", []):
        rule = str(flag.get("rule_code", "")).lower()

        for key, keywords in relevant_keywords.items():
            if key in rule:
                active_keywords.update(keywords)

    filtered_sources = [
        source for source in sources
        if any(
            keyword in str(source.get("content", "")).lower()
            for keyword in active_keywords
        )
    ]

    sources = filtered_sources or sources

    if sources:
        for source in sources:
            lines.extend([
                f"- Document: {source.get('document')}",
                f"- Page: {source.get('page')}",
                f"- Section metadata: {source.get('section')}",
                f"- Chunk ID: {source.get('chunk_id')}",
                f"- Retrieved content: {source.get('content')}",
                "",
            ])
    else:
        lines.append("No semantic policy evidence was retrieved.")

    lines.extend([
        "## 7. Structured Policy Results",
        "",
    ])
    expense_categories = {
    str(item.get("category", "")).strip().lower()
    for item in evidence.get("line_items", [])
}

    structured = dict(evidence.get("structured_policy", {}))

# Keep only policy results relevant to the expense category.
    if "transport" in expense_categories:
        structured = {
            key: value
            for key, value in structured.items()
            if any(word in key.lower() for word in ["transport", "travel"])
        }

    if structured:
        lines.append(json.dumps(structured, indent=2, default=str))
    else:
        lines.append("No relevant structured policy results for this expense category.")

    lines.extend([
        "",
        "## 8. Investigation Findings and Recommended Action",
        "",
        analysis.strip() if analysis.strip() else
        "Further investigation is required. The authorized human controller must make the final decision.",
        "",
        "## 9. Tool Sources",
        "",
    ])

    source_names = []

    if evidence.get("claim"):
        source_names.append("get_claim")

    if conversions:
        source_names.append("convert_expense_to_inr")

    if sources or structured:
        source_names.append("search_policy")

    if isinstance(history, dict):
        source_names.append("get_employee_history")

    if source_names:
        lines.extend(f"- {name}" for name in source_names)
    else:
        lines.append("No successful evidence tools.")

    return "\n".join(lines)


def build_audit_graph(actor_user_id: int, include_employee_history: bool = False, allow_draft_resolution: bool = False):

    tools = get_agent_tools(actor_user_id , include_employee_history=include_employee_history,allow_draft_resolution=allow_draft_resolution)
    tools_by_name = {tool.name: tool for tool in tools}

    llm_with_tools = get_llm_with_tools(tools)

    def agent_node(state: AuditAgentState):

        messages = state.get("messages", [])

        response = llm_with_tools.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            *messages,
        ])

        # If the model requests more tools, continue the graph.
        if response.tool_calls:
            return {"messages": [response]}

        # No more tool calls: build a report from verified evidence.
        tool_results = state.get("tool_results", [])

        evidence = build_verified_evidence(tool_results)

        analysis_prompt = SystemMessage(
            content="""
            You are SpendGuard's investigation reasoning engine.

Analyze only the verified evidence supplied to you.

Return:
1. Investigation Findings
2. Recommended Action

        Rules:
- Explain why detected flags require investigation.
- Interpret only the retrieved policy content.
- Do not invent claim or employee facts.
- Do not invent amounts, policy sections or approval limits.
- Do not invent citations or sources.
- A potential duplicate is not proof of fraud.
- Clearly distinguish verified facts from suspected risks.
- Do not claim that an expense violates a policy unless
  retrieved evidence establishes that violation.
- Do not apply meal or hotel limits to transport expenses.
- Mention structured policy limits only when relevant to
  the expense category being investigated.
- Do not recommend reviewing employee history if it was
  not retrieved, unless explicitly requested.
- If evidence is insufficient, explicitly state what
  could not be verified.
- Recommend investigation steps, not automatic decisions.
- Do not approve or reject the claim.
- Final decisions belong to an authorized human controller.
- Return plain text with numbered headings and bullet points.
- Do not return JSON, dictionaries, or code blocks.
- State only that the receipt hash appears in two claims.
- Do not claim that duplicate reimbursement occurred unless payment
  evidence confirms it.
- Do not repeat policy limits that are irrelevant to the expense.
- Keep findings concise and separate verified facts from possibilities.
- Never infer another claim ID from a duplicate count.
- If a receipt hash appears in multiple claims but their IDs
  are not retrieved, refer to them as other claims without
  naming their IDs.
"""
        )

        analysis_message = HumanMessage(
            content=json.dumps(evidence, indent=2, default=str)
        )

        analysis_response = llm.invoke([
            analysis_prompt,
            analysis_message,
        ])

        analysis = analysis_response.content

        if not isinstance(analysis, str):
            analysis = str(analysis)

        report = build_factual_report(evidence, analysis)

        return {
            "messages": [AIMessage(content=report)]
        }

    def sequential_tool_node(state: AuditAgentState):

        messages = state.get("messages", [])
        last_message = messages[-1]

        if not isinstance(last_message, AIMessage):
            return {}

        tool_calls = last_message.tool_calls

        if not tool_calls:
            return {}

        tool_call = tool_calls[0]

        tool_name = tool_call["name"]
        arguments = tool_call.get("args", {})
        tool_call_id = tool_call["id"]

        completed_tools = list(state.get("completed_tools", []))
        tool_results = list(state.get("tool_results", []))

        tool = tools_by_name.get(tool_name)

        # Prevent repeating the same successful tool with identical arguments.
        execution_key = json.dumps(
            {"tool": tool_name, "arguments": arguments},
            sort_keys=True,
            default=str,
        )

        if execution_key in completed_tools:
            result = {
                "success": False,
                "error": "This tool call has already been executed successfully.",
            }

        elif tool is None:
            result = {
                "success": False,
                "error": f"Unknown tool: {tool_name}",
            }

        else:
            try:
                result = tool.invoke(arguments)

                if not isinstance(result, dict):
                    result = {
                        "success": True,
                        "result": result,
                    }

            except Exception as exc:
                result = {
                    "success": False,
                    "error": str(exc),
                }

        success = (
            isinstance(result, dict)
            and result.get("success") is True
        )

        if success:
            completed_tools.append(execution_key)

        tool_results.append({
            "tool_name": tool_name,
            "arguments": arguments,
            "success": success,
            "result": result,
        })

        tool_message = ToolMessage(
            content=json.dumps(result, default=str),
            tool_call_id=tool_call_id,
        )

        rounds = state.get("tool_rounds", 0) + 1

        return {
            "messages": [tool_message],
            "completed_tools": completed_tools,
            "tool_results": tool_results,
            "tool_rounds": rounds,
            "tool_call_count": state.get("tool_call_count", 0) + 1,
        }

    def route_after_agent(state: AuditAgentState):

        messages = state.get("messages", [])

        if not messages:
            return END

        last_message = messages[-1]

        if not isinstance(last_message, AIMessage):
            return END

        if not last_message.tool_calls:
            return END

        if state.get("tool_rounds", 0) >= MAX_TOOL_ROUNDS:
            return END

        return "tools"

    workflow = StateGraph(AuditAgentState)

    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", sequential_tool_node)

    workflow.add_edge(START, "agent")

    workflow.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "tools": "tools",
            END: END,
        },
    )

    workflow.add_edge("tools", "agent")

    return workflow.compile()
