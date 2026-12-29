
from ai.agent import tools as agent_tools


def test_default_tools_are_registered():
    tools = agent_tools.get_agent_tools(actor_user_id=1)

    names = {tool.name for tool in tools}

    assert names == {
        "get_claim",
        "search_policy",
        "convert_expense_to_inr",
    }


def test_optional_tools_are_registered():
    tools = agent_tools.get_agent_tools(
        actor_user_id=1,
        include_employee_history=True,
        allow_draft_resolution=True,
    )

    names = {tool.name for tool in tools}

    assert "get_employee_history" in names
    assert "draft_resolution" in names


def test_employee_history_requires_claim_first():
    tools = agent_tools.get_agent_tools(
        actor_user_id=1,
        include_employee_history=True,
    )

    history_tool = next(
        tool for tool in tools
        if tool.name == "get_employee_history"
    )

    result = history_tool.invoke({"employee_id": 10})

    assert result["success"] is False
    assert result["error"] == (
        "Retrieve a claim before requesting employee history."
    )


def test_policy_search_requires_claim_first():
    tools = agent_tools.get_agent_tools(actor_user_id=1)

    policy_tool = next(
        tool for tool in tools
        if tool.name == "search_policy"
    )

    result = policy_tool.invoke({"query": "hotel expenses"})

    assert result["success"] is False
    assert result["error"] == (
        "Retrieve a claim before searching policy details."
    )


def test_currency_conversion_requires_claim_first():
    tools = agent_tools.get_agent_tools(actor_user_id=1)

    conversion_tool = next(
        tool for tool in tools
        if tool.name == "convert_expense_to_inr"
    )

    result = conversion_tool.invoke({
        "amount": 100,
        "currency": "USD",
    })

    assert result["success"] is False
    assert result["error"] == (
        "Retrieve a claim before converting expenses."
    )


def test_resolution_requires_claim_first():
    tools = agent_tools.get_agent_tools(
        actor_user_id=1,
        allow_draft_resolution=True,
    )

    resolution_tool = next(
        tool for tool in tools
        if tool.name == "draft_resolution"
    )

    result = resolution_tool.invoke({
        "flag_id": 1,
        "recommended_action": "APPROVE",
        "draft_reason": "This expense follows policy.",
    })

    assert result["success"] is False
    assert result["error"] == (
        "Retrieve a claim before drafting a resolution."
    )

