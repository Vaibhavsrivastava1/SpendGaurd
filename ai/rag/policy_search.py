
from ai.rag.retriever import retrieve_policy
from ai.rag.structured_retriever import (
    get_per_diem,
    get_approval_authority,
)


def search_policy(
    query: str,
    grade: str | None = None,
    city_tier: str | None = None,
    amount_inr: float | None = None,
    top_k: int = 5,
) -> dict:

    if not query or not query.strip():
        raise ValueError("Policy query cannot be empty")

    results = {
        "query": query,
        "structured_results": {},
        "semantic_results": [],
    }

    # Exact per-diem lookup
    if grade and city_tier:
        results["structured_results"]["per_diem"] = (
            get_per_diem(grade, city_tier)
        )

    # Exact approval-matrix lookup
    if amount_inr is not None:
        results["structured_results"]["approval_authority"] = (
            get_approval_authority(amount_inr)
        )

    # Semantic search for general policy questions
    results["semantic_results"] = retrieve_policy(
        query=query,
        top_k=top_k,
    )

    return results


if __name__ == "__main__":
    response = search_policy(
        query="What are the hotel and meal limits, and who approves this expense?",
        grade="G3",
        city_tier="TIER_2",
        amount_inr=30000,
    )

    print("\nSTRUCTURED RESULTS")
    print(response["structured_results"])

    print("\nSEMANTIC RESULTS")
    for result in response["semantic_results"]:
        print({
            "content": result["content"],
            "source": result["metadata"].get("document"),
            "page": result["metadata"].get("page"),
            "similarity": result["similarity"],
        })
