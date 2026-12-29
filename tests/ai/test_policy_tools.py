
from ai.tools import policy_tools


def test_search_policy_rejects_empty_query():
    result = policy_tools.search_policy("")

    assert result["success"] is False
    assert result["error"] == "Policy search query cannot be empty."


def test_search_policy_rejects_whitespace_query():
    result = policy_tools.search_policy("   ")

    assert result["success"] is False
    assert result["error"] == "Policy search query cannot be empty."


def test_search_policy_returns_evidence(monkeypatch):
    expected_evidence = [
        {"policy": "Travel Policy", "content": "Hotel expenses must follow grade limits."}
    ]

    def mock_rag_search(**kwargs):
        return expected_evidence

    monkeypatch.setattr(
        policy_tools,
        "rag_search_policy",
        mock_rag_search
    )

    result = policy_tools.search_policy(
        query="hotel expense limits",
        grade="G5",
        city_tier="Tier 1",
        amount_inr=5000
    )

    assert result["success"] is True
    assert result["evidence"] == expected_evidence


def test_search_policy_handles_rag_exception(monkeypatch):
    def mock_rag_search(**kwargs):
        raise RuntimeError("RAG service unavailable")

    monkeypatch.setattr(
        policy_tools,
        "rag_search_policy",
        mock_rag_search
    )

    result = policy_tools.search_policy("travel policy")

    assert result["success"] is False
    assert result["error"] == "RAG service unavailable"
