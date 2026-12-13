
import csv
from collections import Counter
from datetime import datetime


FILE_PATH = "pipelines/bronze/expense_claims.csv"


def verify_claims():
    with open(FILE_PATH, newline="", encoding="utf-8") as file:
        claims = list(csv.DictReader(file))

    print("\n--- DATASET VERIFICATION ---")

    # 1. Total claims
    print("Total claims:", len(claims))

    # 2. Duplicate receipts
    receipt_counts = Counter(
        claim["receipt_hash"] for claim in claims
    )

    duplicate_groups = sum(
        1 for count in receipt_counts.values() if count > 1
    )

    print("Duplicate receipt groups:", duplicate_groups)

    # 3. Split transactions
    split_pairs = 0

    for i in range(200, 400, 2):
        first = claims[i]
        second = claims[i + 1]

        if (
            first["employee_id"] == second["employee_id"]
            and first["merchant"] == second["merchant"]
            and first["category"] == second["category"]
            and first["date"] == second["date"]
        ):
            split_pairs += 1

    print("Split transaction pairs:", split_pairs)

    # 4. Hotel policy breaches
    policy_breaches = sum(
        1 for claim in claims[400:500]
        if claim["category"] == "Hotel"
        and claim["currency"] == "INR"
        and float(claim["amount"]) > 20000
    )

    print("Hotel policy breaches:", policy_breaches)

    # 5. Weekend expenses
    weekend_claims = sum(
        1 for claim in claims[500:600]
        if datetime.strptime(
            claim["date"], "%Y-%m-%d"
        ).weekday() >= 5
    )

    print("Weekend expenses:", weekend_claims)


if __name__ == "__main__":
    verify_claims()
