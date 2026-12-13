
import csv
from decimal import Decimal
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
FILE_PATH = BASE_DIR / "pipelines" / "silver" / "clean_claims.csv"

VALID_CURRENCIES = {"INR", "USD", "EUR", "GBP"}


def verify_silver():
    with open(FILE_PATH, newline="", encoding="utf-8") as file:
        claims = list(csv.DictReader(file))

    invalid_amounts = 0
    invalid_currencies = 0
    invalid_dates = 0
    missing_fields = 0

    for claim in claims:
        if Decimal(claim["amount_inr"]) <= 0:
            invalid_amounts += 1

        if claim["original_currency"] not in VALID_CURRENCIES:
            invalid_currencies += 1

        claim_date = date.fromisoformat(claim["claim_date"])
        submission_date = date.fromisoformat(claim["submission_date"])

        if claim_date > submission_date:
            invalid_dates += 1

        required_fields = [
            "claim_id", "employee_id", "merchant",
            "category", "amount_inr", "receipt_hash"
        ]

        if any(not claim[field].strip() for field in required_fields):
            missing_fields += 1

    print("\n--- SILVER DATA VERIFICATION ---")
    print("Total records:", len(claims))
    print("Invalid amounts:", invalid_amounts)
    print("Invalid currencies:", invalid_currencies)
    print("Invalid dates:", invalid_dates)
    print("Records with missing fields:", missing_fields)

    if all(value == 0 for value in [
        invalid_amounts,
        invalid_currencies,
        invalid_dates,
        missing_fields
    ]):
        print("\nSilver verification PASSED!")
    else:
        print("\nSilver verification FAILED!")


if __name__ == "__main__":
    verify_silver()
