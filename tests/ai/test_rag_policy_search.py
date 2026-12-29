
import pytest

from ai.rag import policy_search


def test_contains_keyword_is_case_insensitive():
    assert policy_search.contains_keyword("What is the MEAL LIMIT?", {"meal limit"})
    assert not policy_search.contains_keyword("Travel policy", {"meal limit"})


def test_filter_semantic_results_excludes_structured_documents():
    results = [
        {"content": "Travel policy", "metadata": {"document": "travel_policy.pdf"}},
        {"content": "Per diem data", "metadata": {"document": "per_diem_table.csv"}},
        {"content": "Approval data", "metadata": {"document": "approval_matrix.csv"}},
        {"content": "Receipt policy", "metadata": {"document": "receipt_policy.pdf"}},
    ]

    filtered = policy_search.filter_semantic_results(results)

    assert [item["content"] for item in filtered] == [
        "Travel policy",
        "Receipt policy",
    ]


def test_filter_semantic_results_handles_missing_metadata():
    results = [
        {"content": "Policy without metadata"},
        {"content": "Policy with empty metadata", "metadata": {}},
    ]

    assert policy_search.filter_semantic_results(results) == results


def test_search_policy_rejects_empty_query():
    with pytest.raises(ValueError, match="Policy query cannot be empty"):
        policy_search.search_policy("   ")


def test_search_policy_per_diem_lookup(monkeypatch):
    per_diem = {
        "grade": "G3",
        "city_tier": "TIER_2",
        "meal_limit_inr": 800.0,
    }

    monkeypatch.setattr(
        policy_search,
        "get_per_diem",
        lambda grade, city_tier: per_diem,
    )
    monkeypatch.setattr(
        policy_search,
        "retrieve_policy",
        lambda query, top_k: [],
    )

    result = policy_search.search_policy(
        query="What is the meal limit?",
        grade="G3",
        city_tier="TIER_2",
    )

    assert result["structured_results"]["per_diem"] == per_diem
    assert result["semantic_results"] == []


def test_search_policy_approval_lookup(monkeypatch):
    approval = {
        "approver_role": "MANAGER",
        "approval_authority": "Department Manager",
    }

    monkeypatch.setattr(
        policy_search,
        "get_approval_authority",
        lambda amount: approval,
    )
    monkeypatch.setattr(
        policy_search,
        "retrieve_policy",
        lambda query, top_k: [],
    )

    result = policy_search.search_policy(
        query="Who can approve this expense?",
        amount_inr=30000,
    )

    assert result["structured_results"]["approval_authority"] == approval


def test_search_policy_runs_both_structured_lookups(monkeypatch):
    per_diem = {"meal_limit_inr": 800.0}
    approval = {"approver_role": "MANAGER"}

    monkeypatch.setattr(policy_search, "get_per_diem", lambda *args: per_diem)
    monkeypatch.setattr(policy_search, "get_approval_authority", lambda amount: approval)
    monkeypatch.setattr(policy_search, "retrieve_policy", lambda **kwargs: [])

    result = policy_search.search_policy(
        query="What is the meal limit and who can approve it?",
        grade="G3",
        city_tier="TIER_2",
        amount_inr=30000,
    )

    assert result["structured_results"] == {
        "per_diem": per_diem,
        "approval_authority": approval,
    }


def test_search_policy_filters_semantic_results(monkeypatch):
    semantic_results = [
        {"content": "Travel policy", "metadata": {"document": "travel_policy.pdf"}},
        {"content": "Per diem table", "metadata": {"document": "per_diem_table.csv"}},
    ]

    monkeypatch.setattr(
        policy_search,
        "retrieve_policy",
        lambda query, top_k: semantic_results,
    )

    result = policy_search.search_policy("travel reimbursement")

    assert result["semantic_results"] == [
        semantic_results[0],
    ]


def test_search_policy_passes_top_k_to_retriever(monkeypatch):
    captured = {}

    def fake_retrieve(query, top_k):
        captured["query"] = query
        captured["top_k"] = top_k
        return []

    monkeypatch.setattr(policy_search, "retrieve_policy", fake_retrieve)

    policy_search.search_policy("travel policy", top_k=8)

    assert captured == {
        "query": "travel policy",
        "top_k": 8,
    }


def test_search_policy_skips_structured_lookup_without_required_context(monkeypatch):
    calls = {"per_diem": 0, "approval": 0}

    def fake_per_diem(*args):
        calls["per_diem"] += 1

    def fake_approval(*args):
        calls["approval"] += 1

    monkeypatch.setattr(policy_search, "get_per_diem", fake_per_diem)
    monkeypatch.setattr(policy_search, "get_approval_authority", fake_approval)
    monkeypatch.setattr(policy_search, "retrieve_policy", lambda **kwargs: [])

    policy_search.search_policy(
        query="What is the meal limit and approval authority?"
    )

    assert calls == {"per_diem": 0, "approval": 0}
