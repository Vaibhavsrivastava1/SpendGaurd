
from ai.rag.structured_retriever import get_approval_authority


TEST_CASES = [
    (0, "Department Approver"),
    (5000, "Department Approver"),
    (5000.01, "Finance Approver"),
    (25000, "Finance Approver"),
    (25000.01, "Senior Finance Controller"),
    (50000, "Senior Finance Controller"),
    (50000.01, "Finance Controller"),
    (100000, "Finance Controller"),
    (100000.01, "Head of Finance"),
    (120000, "Head of Finance"),
]


def main():
    passed = 0
    failed = 0

    print("\nAPPROVAL MATRIX BOUNDARY TESTS\n")

    for amount, expected_authority in TEST_CASES:
        result = get_approval_authority(amount)

        actual_authority = (
            result["approval_authority"] if result else None
        )

        success = actual_authority == expected_authority

        if success:
            passed += 1
        else:
            failed += 1

        print(
            f"Amount: ₹{amount:,.2f} | "
            f"Expected: {expected_authority} | "
            f"Actual: {actual_authority} | "
            f"{'PASS' if success else 'FAIL'}"
        )

    print("\n========== SUMMARY ==========")
    print("Total:", len(TEST_CASES))
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
