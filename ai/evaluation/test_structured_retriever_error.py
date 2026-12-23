
from ai.rag.structured_retriever import (
    get_per_diem,
    get_approval_authority,
)

def main():
    print("\nSTRUCTURED RETRIEVER ERROR TESTS\n")

    # Invalid employee grade / city tier
    result = get_per_diem("G99", "TIER_1")
    assert result is None
    print("Invalid grade: PASS")

    result = get_per_diem("G3", "TIER_99")
    assert result is None
    print("Invalid city tier: PASS")

    # Amount outside configured approval ranges
    try:
        get_approval_authority(-100)
        print("Negative amount: FAIL — expected ValueError")
        raise SystemExit(1)
    except ValueError as error:
        print(f"Negative amount: PASS — {error}")

    print("\nAll error-handling tests passed.")

if __name__ == "__main__":
    main()
