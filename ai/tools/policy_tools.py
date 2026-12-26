
from ai.rag.policy_search import search_policy as rag_search_policy


def search_policy(
    query: str,
    grade: str | None = None,
    city_tier: str | None = None,
    amount_inr: float | None = None,
) -> dict:
    """
    Search travel and expense policies, per-diem limits,
    and approval authority.

    Use this tool when investigating policy compliance.
    """

    if not query or not query.strip():
        return {
            "success": False,
            "error": "Policy search query cannot be empty."
        }

    try:
        evidence = rag_search_policy(
            query=query,
            grade=grade,
            city_tier=city_tier,
            amount_inr=amount_inr,
        )

        return {
            "success": True,
            "evidence": evidence,
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }
