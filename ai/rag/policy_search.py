
from ai.rag.retriever import retrieve_policy
from ai.rag.structured_retriever import (
    get_per_diem,
    get_approval_authority,
)


PER_DIEM_KEYWORDS = {
    "per diem",
    "meal limit",
    "meal allowance",
    "hotel limit",
    "hotel allowance",
    "accommodation limit",
    "accommodation allowance",
    "daily allowance",
    "grade limit",
    "city tier",
       # Additional natural-language variations
    "hotel reimbursement",
    "meal reimbursement",
    "accommodation reimbursement",
    "reimbursement limit",
    "reimbursement allowance",
}

APPROVAL_KEYWORDS = {
    "approval",
    "approver",
    "approval authority",
    "approval limit",
    "who can approve",
    "who approves",
    "approval matrix",
    "authorization",
}

# Structured datasets must never enter semantic results.
STRUCTURED_DOCUMENTS = {
    "per_diem_table.csv",
    "approval_matrix.csv",
}


def contains_keyword(query: str, keywords: set[str]) -> bool:
    query = query.lower()
    return any(keyword in query for keyword in keywords)


def filter_semantic_results(
    results: list,
    grade: str | None = None,
    city_tier: str | None = None,
) -> list:

    filtered_results = []

    for item in results:
        metadata = item.get("metadata", {})
        document = metadata.get("document", "")

        # Exclude structured datasets from semantic retrieval.
        if document in STRUCTURED_DOCUMENTS:
            continue

        filtered_results.append(item)

    return filtered_results


def search_policy(
    query: str,
    grade: str | None = None,
    city_tier: str | None = None,
    amount_inr: float | None = None,
    top_k: int = 5,
) -> dict:

    if not query or not query.strip():
        raise ValueError("Policy query cannot be empty")

    normalized_query = query.strip().lower()

    results = {
        "query": query,
        "structured_results": {},
        "semantic_results": [],
    }

    # ------------------------------------------
    # STRUCTURED PER-DIEM LOOKUP
    # ------------------------------------------

    needs_per_diem = contains_keyword(
        normalized_query,
        PER_DIEM_KEYWORDS,
    )

    if needs_per_diem and grade and city_tier:

        results["structured_results"]["per_diem"] = (
            get_per_diem(grade, city_tier)
        )

    # ------------------------------------------
    # STRUCTURED APPROVAL AUTHORITY LOOKUP
    # ------------------------------------------

    needs_approval = contains_keyword(
        normalized_query,
        APPROVAL_KEYWORDS,
    )

    if needs_approval and amount_inr is not None:

        results["structured_results"]["approval_authority"] = (
            get_approval_authority(amount_inr)
        )

    # ------------------------------------------
    # SEMANTIC POLICY RETRIEVAL
    # ------------------------------------------

    semantic_results = retrieve_policy(
        query=query,
        top_k=top_k,
    )

    results["semantic_results"] = filter_semantic_results(
        semantic_results,
        grade=grade,
        city_tier=city_tier,
    )

    return results


if __name__ == "__main__":

    response = search_policy(
        query="What are the hotel and meal limits?",
        grade="G3",
        city_tier="TIER_2",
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
