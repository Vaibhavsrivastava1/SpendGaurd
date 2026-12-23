
import json
import re
from pathlib import Path
import time
import requests

from ai.rag.policy_search import search_policy
from ai.rag.answer_generator import generate_policy_answer


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "evaluation_dataset.json"
REPORT_PATH = BASE_DIR / "evaluation_report.json"


def normalize_text(text: str) -> str:
    """Normalize text for simple answer matching."""
    text = text.lower()
    text = re.sub(r"[₹,]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_retrieved_sources(evidence: dict) -> set:
    """Collect source document names from retrieved evidence."""
    sources = set()

    for record in evidence.get("structured_results", {}).values():
        if record and record.get("source"):
            sources.add(record["source"])

    for item in evidence.get("semantic_results", []):
        document = item.get("metadata", {}).get("document")
        if document:
            sources.add(document)

    return sources


def check_answer_correctness(answer: str, expected: str) -> bool:
    """Basic expected-answer matching."""
    return normalize_text(expected) in normalize_text(answer)


def check_abstention(answer: str) -> bool:
    """Check whether the model clearly refuses unsupported questions."""
    answer = normalize_text(answer)

    refusal_phrases = [
        "not available",
        "could not find",
        "cannot find",
        "not provided",
        "not specified",
        "insufficient information",
        "outside the available policy",
        "does not contain",
    ]

    return any(phrase in answer for phrase in refusal_phrases)



def check_citations(citations: list, evidence: dict) -> bool:
    """
    Ensure every citation refers to an exact source
    and record present in the retrieved evidence.
    """
    if not citations:
        return False

    valid_sources = set()

    # Structured evidence: per-diem and approval matrix
    for result in evidence.get("structured_results", {}).values():
        if result:
            valid_sources.add((
                result.get("source"),
                result.get("record_id")
            ))

    # Semantic evidence: policy chunks and retrieved records
    for result in evidence.get("semantic_results", []):
        metadata = result.get("metadata", {})

        valid_sources.add((
            metadata.get("document"),
            metadata.get("record_id")
        ))

    # Every citation must match an actual retrieved source
    for citation in citations:
        citation_source = (
            citation.get("document"),
            citation.get("record_id")
        )

        if citation_source not in valid_sources:
            return False

    return True


def evaluate_question(question: dict) -> dict:
    """Run retrieval, answer generation and evaluation for one question."""

    query = question["question"]

    evidence = search_policy(
        query=query,
        grade=question.get("grade"),
        city_tier=question.get("city_tier"),
        amount_inr=question.get("amount_inr"),
    )

    result = generate_policy_answer(query, evidence)

    answer = result["answer"]
    citations = result["citations"]

    retrieved_sources = get_retrieved_sources(evidence)

    if question["answerable"]:
        expected_source = question["expected_source"]

        retrieval_hit = expected_source in retrieved_sources

        answer_correct = check_answer_correctness(
            answer,
            question["expected_answer"],
        )

        abstention_correct = None

    else:
        retrieval_hit = None
        answer_correct = None
        abstention_correct = check_abstention(answer)

    citation_valid = check_citations(
        citations,
        evidence,
    )

    return {
        "id": question["id"],
        "question": query,
        "answerable": question["answerable"],
        "answer": answer,
        "retrieved_sources": sorted(retrieved_sources),
        "citations": citations,
        "retrieval_hit": retrieval_hit,
        "answer_correct": answer_correct,
        "abstention_correct": abstention_correct,
        "citation_valid": citation_valid,
    }


def calculate_metrics(results: list) -> dict:
    """Calculate aggregate evaluation metrics."""

    answerable = [
        item for item in results if item["answerable"]
    ]

    unanswerable = [
        item for item in results if not item["answerable"]
    ]

    total = len(results)

    retrieval_hits = sum(
        item["retrieval_hit"] for item in answerable
    )

    correct_answers = sum(
        item["answer_correct"] for item in answerable
    )

    correct_abstentions = sum(
        item["abstention_correct"] for item in unanswerable
    )

    valid_citations = sum(
        item["citation_valid"] for item in results
    )

    return {
        "total_questions": total,
        "answerable_questions": len(answerable),
        "unanswerable_questions": len(unanswerable),
        "retrieval_hit_rate": round(
            retrieval_hits / len(answerable), 4
        ) if answerable else 0,
        "answer_correctness": round(
            correct_answers / len(answerable), 4
        ) if answerable else 0,
        "abstention_accuracy": round(
            correct_abstentions / len(unanswerable), 4
        ) if unanswerable else 0,
        "citation_validity": round(
            valid_citations / total, 4
        ) if total else 0,
    }



def main():
    """Run the complete RAG evaluation and save the report."""

    # Load evaluation dataset
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    results = []
    failed_questions = []

    print("\n========== STARTING RAG EVALUATION ==========")
    print("Total questions:", len(dataset))

    for question in dataset:
        print(f"\nEvaluating question {question['id']}...")

        result = None

        # Initial attempt + 2 retries
        for attempt in range(3):
            try:
                result = evaluate_question(question)
                break

            except requests.exceptions.Timeout as error:
                print(
                    f"Timeout on attempt {attempt + 1}/3 "
                    f"for question {question['id']}: {error}"
                )

                if attempt < 2:
                    print("Retrying in 3 seconds...")
                    time.sleep(3)

            except Exception as error:
                print(
                    f"Question {question['id']} failed: {error}"
                )
                break

        if result is not None:
            results.append(result)

            print("Answer:", result["answer"][:250])
            print("Retrieval hit:", result["retrieval_hit"])
            print("Answer correct:", result["answer_correct"])
            print("Abstention correct:", result["abstention_correct"])
            print("Citation valid:", result["citation_valid"])

        else:
            failed_questions.append({
                "id": question["id"],
                "question": question["question"],
            })

        print("-" * 60)

    # Stop if no question completed
    if not results:
        print("\nNo questions were evaluated.")
        return

    # Calculate metrics only from completed evaluations
    metrics = calculate_metrics(results)

    # Save detailed report
    report = {
        "total_questions": len(dataset),
        "completed_questions": len(results),
        "failed_questions": failed_questions,
        "metrics": metrics,
        "results": results,
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    # Print summary
    print("\n========== RAG EVALUATION SUMMARY ==========")

    print("Total questions:", len(dataset))
    print("Completed questions:", len(results))
    print("Failed questions:", len(failed_questions))

    for metric, value in metrics.items():
        print(f"{metric}: {value}")

    if failed_questions:
        print("\nFailed question details:")

        for item in failed_questions:
            print(
                f"ID: {item['id']} | "
                f"Question: {item['question']}"
            )

    print(f"\nDetailed report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
