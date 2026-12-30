
import json
import requests
import os

from ai.rag.policy_search import search_policy


OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
).rstrip("/")

OLLAMA_URL = f"{OLLAMA_BASE_URL}/api/chat"
MODEL_NAME = "qwen3:1.7b"


def generate_policy_answer(query: str, evidence: dict) -> dict:
    structured = evidence.get("structured_results", {})
    semantic = evidence.get("semantic_results", [])

    if not structured and not semantic:
        return {
            "answer": "I could not find supporting policy information.",
            "citations": [],
        }

    # Build policy evidence for the LLM
    evidence_text = []

    # Add exact structured records
    for name, record in structured.items():
        if record:
            evidence_text.append(
                f"STRUCTURED SOURCE: {name}\n"
                f"{json.dumps(record, indent=2)}"
            )

    # Add semantic policy chunks
    for item in semantic:
        metadata = item.get("metadata", {})

        evidence_text.append(
            f"SOURCE: {metadata.get('document', 'Unknown')}\n"
            f"PAGE: {metadata.get('page', 'N/A')}\n"
            f"SECTION: {metadata.get('section', 'N/A')}\n"
            f"CONTENT: {item.get('content', '')}"
        )

    context = "\n\n".join(evidence_text)

    # Grounded answer prompt
    prompt = f"""
You are SpendGuard, an expense policy assistant.

Answer the user's question using ONLY the evidence provided below.

Rules:
1. Do not invent policy limits, rules, or approval requirements.
2. If evidence does not contain the answer, clearly say it is not available.
3. Distinguish policy facts from recommendations.
4. Include citations using the source document and section or record.
5. Never claim that an expense has been approved or rejected.
6. Be concise and easy to understand.

POLICY EVIDENCE:
{context}

USER QUESTION:
{query}

Provide a clear answer and list the supporting sources.
"""

    # Call local Ollama model
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "options": {
                "temperature": 0.1
            },
        },
        timeout=120,
    )

    response.raise_for_status()

    answer = response.json()["message"]["content"]

    # Build clean citations
    citations = []
    seen = set()

    def add_citation(citation):
        key = (
            citation.get("document"),
            citation.get("page"),
            citation.get("section"),
            citation.get("record_id"),
        )

        if key not in seen:
            seen.add(key)
            citations.append(citation)

    # Exact structured citations
    for name, record in structured.items():
        if record:
            add_citation({
                "document": record.get("source"),
                "page": None,
                "section": name,
                "record_id": record.get("record_id"),
            })

    # Relevant semantic policy citations
    for item in semantic:
        metadata = item.get("metadata", {})
        document = metadata.get("document")

        # Avoid duplicate or irrelevant table-row citations
        if document in (
            "per_diem_table.csv",
            "approval_matrix.csv",
        ):
            continue

        add_citation({
            "document": document,
            "page": metadata.get("page"),
            "section": metadata.get("section"),
        })

    return {
        "answer": answer,
        "citations": citations,
    }


if __name__ == "__main__":

    query = (
        "What are the meal and hotel limits for a G3 employee "
        "in Tier 2, and who approves a ₹30,000 expense?"
    )

    evidence = search_policy(
        query=query,
        grade="G3",
        city_tier="TIER_2",
        amount_inr=30000,
    )

    result = generate_policy_answer(query, evidence)

    print("\nANSWER:")
    print(result["answer"])

    print("\nCITATIONS:")
    print(json.dumps(result["citations"], indent=2))
