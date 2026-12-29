
import json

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
12. Do not repeatedly call a tool with identical arguments.
13. If a tool fails, explain the evidence limitation.
14. If the tool limit is reached, finish with available evidence
    and clearly mark the investigation as incomplete.

When all requested investigation steps are complete,
provide a concise response.
"""


# ==========================================================
# 1. VERIFIED EVIDENCE EXTRACTION
# ==========================================================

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
        "policy_search_performed": False,
        "policy_search_successful": False,
    }

    for item in tool_results:

        name = item.get("tool_name")
        result = item.get("result", {})

        if name == "search_policy":
            evidence["policy_search_performed"] = True

        if not item.get("success"):
            continue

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

            evidence["policy_search_successful"] = True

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


# ==========================================================
# 2. FACTUAL REPORT GENERATION
# ==========================================================

def build_factual_report(
    evidence: dict,
    analysis: str,
    incomplete: bool = False,
) -> str:
    """
    Generate a factual report using verified tool evidence.
    LLM output is restricted to investigation interpretation.
    """

    claim = evidence.get("claim") or {}
    employee = evidence.get("employee") or {}

    lines = [
        "# SpendGuard Audit Investigation",
        "",
    ]

    if incomplete:

        lines.extend([
            "WARNING: INCOMPLETE INVESTIGATION",
            "The agent reached its tool-call limit. Findings below "
            "use only the evidence successfully retrieved so far.",
            "",
        ])

    # ------------------------------------------------------
    # CLAIM OVERVIEW
    # ------------------------------------------------------

    lines.extend([
        "## 1. Claim Overview",
        f"- Claim ID: {claim.get('claim_id', 'Not available')}",
        f"- Employee ID: {claim.get('employee_id', 'Not available')}",
        f"- Claim Date: {claim.get('claim_date', 'Not available')}",
        f"- Submission Date: {claim.get('submission_date', 'Not available')}",
        f"- Status: {claim.get('status', 'Not available')}",
        "",
    ])

    # ------------------------------------------------------
    # EMPLOYEE INFORMATION
    # ------------------------------------------------------

    lines.extend([
        "## 2. Employee Information",
        f"- Name: {employee.get('name', 'Not available')}",
        f"- Grade: {employee.get('grade', 'Not available')}",
        f"- Department: {employee.get('department', 'Not available')}",
        f"- City Tier: {employee.get('city_tier', 'Not available')}",
        "",
    ])

    # ------------------------------------------------------
    # EXPENSE ANALYSIS
    # ------------------------------------------------------

    lines.append("## 3. Expense Analysis")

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

    # ------------------------------------------------------
    # DETECTED FLAGS
    # ------------------------------------------------------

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

    # ------------------------------------------------------
    # EMPLOYEE HISTORY
    # ------------------------------------------------------

    lines.extend([
        "## 5. Employee History",
        "",
    ])

    history = evidence.get("employee_history")

    if isinstance(history, dict):

        lines.append(
            json.dumps(history, indent=2, default=str)
        )

    else:

        lines.append(str(history))

    # ------------------------------------------------------
    # POLICY EVIDENCE
    # ------------------------------------------------------

    lines.extend([
        "",
        "## 6. Retrieved Policy Evidence",
        "",
    ])

    if not evidence.get("policy_search_performed"):

        lines.append("Policy search was not performed.")

    elif not evidence.get("policy_search_successful"):

        lines.append(
            "Policy search failed. Policy compliance could not be verified."
        )

    else:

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
            source
            for source in sources
            if any(
                keyword in str(source.get("content", "")).lower()
                for keyword in active_keywords
            )
        ]

        # If no category-specific match exists, retain retrieved
        # evidence rather than silently discarding all sources.
        if filtered_sources:
            sources = filtered_sources

        if sources:

            for source in sources:

                lines.extend([
                    f"- Document: {source.get('document')}",
                    f"- Page: {source.get('page')}",
                    f"- Section: {source.get('section')}",
                    f"- Chunk ID: {source.get('chunk_id')}",
                    f"- Retrieved content: {source.get('content')}",
                    "",
                ])

        else:

            lines.append(
                "Policy search completed, but no semantic policy sources "
                "were returned."
            )

    # ------------------------------------------------------
    # STRUCTURED POLICY RESULTS
    # ------------------------------------------------------

    lines.extend([
        "## 7. Structured Policy Results",
        "",
    ])

    structured = dict(evidence.get("structured_policy", {}))

    expense_categories = {
        str(item.get("category", "")).strip().lower()
        for item in evidence.get("line_items", [])
    }

    # Restrict transport claims to transport-related policy results.
    if "transport" in expense_categories:

        structured = {
            key: value
            for key, value in structured.items()
            if any(
                word in key.lower()
                for word in ["transport", "travel"]
            )
        }

    if structured:

        lines.append(
            json.dumps(structured, indent=2, default=str)
        )

    else:

        lines.append(
            "No relevant structured policy results were retrieved."
        )

    # ------------------------------------------------------
    # INVESTIGATION FINDINGS
    # ------------------------------------------------------

    lines.extend([
        "",
        "## 8. Investigation Findings and Recommended Action",
        "",
        analysis.strip() if analysis.strip() else (
            "Further investigation is required. "
            "The authorized human controller must make the final decision."
        ),
        "",
    ])

    # ------------------------------------------------------
    # TOOL SOURCES
    # ------------------------------------------------------

    lines.extend([
        "## 9. Tool Sources",
        "",
    ])

    source_names = list(dict.fromkeys(
        item.get("tool_name")
        for item in evidence.get("_tool_results", [])
        if item.get("success")
    ))

    if source_names:

        lines.extend(
            f"- {name}" for name in source_names
        )

    else:

        lines.append("No successful evidence tools.")

    return "\n".join(lines)


# ==========================================================
# 3. BUILD AUDIT GRAPH
# ==========================================================

def build_audit_graph(
    actor_user_id: int,
    include_employee_history: bool = False,
    allow_draft_resolution: bool = False,
):

    tools = get_agent_tools(
        actor_user_id=actor_user_id,
        include_employee_history=include_employee_history,
        allow_draft_resolution=allow_draft_resolution,
    )

    tools_by_name = {
        tool.name: tool
        for tool in tools
    }

    llm_with_tools = get_llm_with_tools(tools)

    # ======================================================
    # FINALIZE REPORT
    # ======================================================

    def finalize_report(
        state: AuditAgentState,
        incomplete: bool = False,
    ):

        tool_results = state.get("tool_results", [])

        evidence = build_verified_evidence(tool_results)

        evidence["_tool_results"] = tool_results

        analysis_prompt = SystemMessage(
            content="""
You are SpendGuard's investigation reasoning engine.

Analyze only the verified evidence supplied to you.

Return:
1. Investigation Findings
2. Recommended Action

RULES:
- Explain why detected flags require investigation.
- Interpret only retrieved policy content.
- Never invent facts, amounts, policy limits or citations.
- A potential duplicate is not proof of fraud.
- Clearly separate verified facts from suspected risks.
- Do not claim a policy violation without supporting policy evidence.
- Do not apply meal or hotel limits to transport expenses.
- Mention structured policy limits only when relevant to the expense category.
- Do not claim employee history was reviewed unless retrieved.
- State what could not be verified when evidence is insufficient.
- Recommend investigation steps, not automatic decisions.
- Never approve or reject a claim.
- Final decisions belong to an authorized human controller.
- Do not return JSON or code blocks.
- Keep findings concise.
- Do not claim duplicate reimbursement without payment evidence.
- Never infer another claim ID from a duplicate count.
- If other claim IDs were not retrieved, do not invent or name them.
"""
        )

        analysis_message = HumanMessage(
            content=json.dumps(
                {
                    "evidence": evidence,
                    "investigation_incomplete": incomplete,
                },
                indent=2,
                default=str,
            )
        )

        response = llm.invoke([
            analysis_prompt,
            analysis_message,
        ])

        analysis = response.content

        if not isinstance(analysis, str):
            analysis = str(analysis)

        report = build_factual_report(
            evidence=evidence,
            analysis=analysis,
            incomplete=incomplete,
        )

        return {
            "messages": [
                AIMessage(content=report)
            ]
        }

    # ======================================================
    # AGENT NODE
    # ======================================================

    def agent_node(state: AuditAgentState):

        response = llm_with_tools.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            *state.get("messages", []),
        ])

        if response.tool_calls:

            return {
                "messages": [response]
            }

        return finalize_report(state)

    # ======================================================
    # SEQUENTIAL TOOL EXECUTION
    # ======================================================

    def sequential_tool_node(state: AuditAgentState):

        messages = state.get("messages", [])

        if not messages:
            return {}

        last_message = messages[-1]

        if not isinstance(last_message, AIMessage):
            return {}

        if not last_message.tool_calls:
            return {}

        # Execute one tool at a time.
        tool_call = last_message.tool_calls[0]

        tool_name = tool_call["name"]
        arguments = tool_call.get("args", {})
        tool_call_id = tool_call["id"]

        completed_tools = list(
            state.get("completed_tools", [])
        )

        tool_results = list(
            state.get("tool_results", [])
        )

        execution_key = json.dumps(
            {
                "tool": tool_name,
                "arguments": arguments,
            },
            sort_keys=True,
            default=str,
        )

        tool = tools_by_name.get(tool_name)

        if execution_key in completed_tools:

            result = {
                "success": False,
                "error": (
                    "This exact tool call was already executed. "
                    "Use its previous result."
                ),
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

        return {
            "messages": [tool_message],
            "completed_tools": completed_tools,
            "tool_results": tool_results,
            "tool_rounds": state.get("tool_rounds", 0) + 1,
            "tool_call_count": state.get("tool_call_count", 0) + 1,
        }

    # ======================================================
    # ROUTING
    # ======================================================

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
            return "finalize"

        return "tools"

    # ======================================================
    # INCOMPLETE INVESTIGATION NODE
    # ======================================================

    def finalize_node(state: AuditAgentState):

        return finalize_report(
            state,
            incomplete=True,
        )

    # ======================================================
    # GRAPH CONSTRUCTION
    # ======================================================

    workflow = StateGraph(AuditAgentState)

    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", sequential_tool_node)
    workflow.add_node("finalize", finalize_node)

    workflow.add_edge(START, "agent")

    workflow.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "tools": "tools",
            "finalize": "finalize",
            END: END,
        },
    )

    workflow.add_edge("tools", "agent")
    workflow.add_edge("finalize", END)

    return workflow.compile()
