
import csv
from pathlib import Path
from collections import defaultdict
from datetime import date
from statistics import mean, pstdev
from decimal import Decimal

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "pipelines/silver/clean_claims.csv"
OUTPUT_FILE = BASE_DIR / "pipelines/gold/claim_flags.csv"

# Illustrative limit for our synthetic dataset.
# We will replace this with policy-driven grade/city-tier limits later.
HOTEL_LIMIT_INR = 20000


def generate_department_summary(claims, flags):
    """Aggregate expense spending and flagged claims by department."""

    departments = defaultdict(lambda: {
        "claim_count": 0,
        "total_spend_inr": Decimal("0.00"),
        "flagged_claim_ids": set()
    })

    for claim in claims:
        department = claim["department"]

        departments[department]["claim_count"] += 1
        departments[department]["total_spend_inr"] += Decimal(
            claim["amount_inr"]
        )

    # Count unique claims with at least one flag
    for flag in flags:
        claim_id = flag["claim_id"]

        matching_claim = next(
            (c for c in claims if c["claim_id"] == claim_id),
            None
        )

        if matching_claim:
            departments[matching_claim["department"]][
                "flagged_claim_ids"
            ].add(claim_id)

    output_file = (
        BASE_DIR / "pipelines/gold/department_spend_summary.csv"
    )

    fieldnames = [
        "department",
        "claim_count",
        "total_spend_inr",
        "average_spend_inr",
        "flagged_claim_count"
    ]

    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for department, data in sorted(departments.items()):
            total = data["total_spend_inr"]
            count = data["claim_count"]

            writer.writerow({
                "department": department,
                "claim_count": count,
                "total_spend_inr": str(total.quantize(Decimal("0.01"))),
                "average_spend_inr": str(
                    (total / count).quantize(Decimal("0.01"))
                ),
                "flagged_claim_count": len(data["flagged_claim_ids"])
            })

    print(f"Department summary saved to {output_file}")


def detect_statistical_outliers(claims):
    """Detect unusually high expenses by category and employee grade."""

    groups = defaultdict(list)

    # Group claims by category and employee grade
    for claim in claims:
        key = (
            claim["category"].strip().lower(),
            claim["grade"].strip().upper()
        )
        groups[key].append(claim)

    flags = []

    for (category, grade), group in groups.items():

        # Avoid unreliable statistics for very small groups
        if len(group) < 5:
            continue

        amounts = [float(claim["amount_inr"]) for claim in group]

        average = mean(amounts)
        standard_deviation = pstdev(amounts)

        # Cannot calculate a meaningful Z-score if all values are equal
        if standard_deviation == 0:
            continue

        for claim in group:
            amount = float(claim["amount_inr"])

            z_score = (amount - average) / standard_deviation

            # Detect unusually high expenses
            if z_score > 3:
                flags.append({
                    "claim_id": claim["claim_id"],
                    "rule_code": "STATISTICAL_OUTLIER",
                    "severity": "HIGH",
                    "score": round(z_score, 2),
                    "explanation": (
                        f"Expense INR {amount:.2f} is unusually high "
                        f"for category {category}, grade {grade}. "
                        f"Z-score: {z_score:.2f}"
                    )
                })  
    return flags



def detect_duplicates(claims):
    """Flag every claim sharing a receipt hash."""
    receipt_groups = defaultdict(list)

    for claim in claims:
        receipt_groups[claim["receipt_hash"]].append(claim)

    flags = []

    for receipt_hash, group in receipt_groups.items():
        if len(group) > 1:
            for claim in group:
                flags.append({
                    "claim_id": claim["claim_id"],
                    "rule_code": "DUPLICATE_RECEIPT",
                    "severity": "HIGH",
                    "score": 1.0,
                    "explanation": (
                        f"Receipt hash appears in {len(group)} claims."
                    )
                })

    return flags


def detect_split_transactions(claims):
    """
    Flag claims from the same employee, merchant and category
    when their expense dates are within 24 hours.
    """
    groups = defaultdict(list)

    for claim in claims:
        key = (
            claim["employee_id"],
            claim["merchant"].strip().lower(),
            claim["category"].strip().lower()
        )
        groups[key].append(claim)

    flags = []

    for key, group in groups.items():
        group.sort(key=lambda x: date.fromisoformat(x["claim_date"]))

        for i in range(len(group)):
            first_date = date.fromisoformat(group[i]["claim_date"])

            for j in range(i + 1, len(group)):
                second_date = date.fromisoformat(group[j]["claim_date"])
                difference = (second_date - first_date).days

                if difference > 1:
                    break

                if group[i]["claim_id"] == group[j]["claim_id"]:
                    continue

                flags.append({
                    "claim_id": group[i]["claim_id"],
                    "rule_code": "SPLIT_TRANSACTION",
                    "severity": "HIGH",
                    "score": 0.9,
                    "explanation": (
                        f"Possible split transaction with claim "
                        f"{group[j]['claim_id']} within 24 hours."
                    )
                })

                flags.append({
                    "claim_id": group[j]["claim_id"],
                    "rule_code": "SPLIT_TRANSACTION",
                    "severity": "HIGH",
                    "score": 0.9,
                    "explanation": (
                        f"Possible split transaction with claim "
                        f"{group[i]['claim_id']} within 24 hours."
                    )
                })

    return flags


def detect_policy_violations(claims):
    """Flag weekend expenses and illustrative hotel limit breaches."""
    flags = []

    for claim in claims:
        expense_date = date.fromisoformat(claim["claim_date"])
        amount_inr = float(claim["amount_inr"])

        # Saturday = 5, Sunday = 6
        if expense_date.weekday() >= 5:
            flags.append({
                "claim_id": claim["claim_id"],
                "rule_code": "WEEKEND_EXPENSE",
                "severity": "MEDIUM",
                "score": 0.6,
                "explanation": "Expense was incurred on a weekend."
            })

        if (
            claim["category"].strip().lower() == "hotel"
            and amount_inr > HOTEL_LIMIT_INR
        ):
            flags.append({
                "claim_id": claim["claim_id"],
                "rule_code": "HOTEL_PER_DIEM_BREACH",
                "severity": "HIGH",
                "score": 1.0,
                "explanation": (
                    f"Hotel expense INR {amount_inr:.2f} exceeds "
                    f"illustrative limit INR {HOTEL_LIMIT_INR}."
                )
            })

    
    return flags

    


def save_flags(flags):
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "flag_id",
        "claim_id",
        "rule_code",
        "severity",
        "score",
        "explanation"
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for flag_id, flag in enumerate(flags, start=1):
            writer.writerow({
                "flag_id": flag_id,
                **flag
            })

    print(f"Saved {len(flags)} flags to {OUTPUT_FILE}")


def main():
    with open(INPUT_FILE, newline="", encoding="utf-8") as file:
        claims = list(csv.DictReader(file))

    duplicate_flags = detect_duplicates(claims)
    split_flags = detect_split_transactions(claims)
    policy_flags = detect_policy_violations(claims)
    outlier_flags = detect_statistical_outliers(claims)
    injected_ids = set(range(601, 611))

    detected_ids = {
        int(flag["claim_id"])
        for flag in outlier_flags
    }

    print(
        "Injected claims detected:",
        len(injected_ids & detected_ids),
        "/ 10"
    )

    print(
        "Additional statistical outliers:",
        len(detected_ids - injected_ids)
)
    print("Outlier flag records:", len(outlier_flags))
    print(
        "Unique outlier claim IDs:",
        len({int(f["claim_id"]) for f in outlier_flags})
    )
  

    all_flags = duplicate_flags + split_flags + policy_flags+ outlier_flags

    save_flags(all_flags)
    generate_department_summary(claims, all_flags)

    print("\n--- GOLD PIPELINE SUMMARY ---")
    print("Total claims:", len(claims))
    print("Duplicate flags:", len(duplicate_flags))
    print("Split transaction flags:", len(split_flags))
    print("Policy violation flags:", len(policy_flags))
    print("Total flags:", len(all_flags))
    print("Statistical outlier flags:", len(outlier_flags))


if __name__ == "__main__":
    main()
