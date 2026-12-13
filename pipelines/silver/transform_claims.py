
import csv
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parents[2]

BRONZE_FILE = BASE_DIR / "pipelines" / "bronze" / "expense_claims.csv"
FX_FILE = BASE_DIR / "pipelines" / "silver" / "fx_rates.csv"
CATEGORY_FILE = BASE_DIR / "pipelines" / "silver" / "merchant_category_map.csv"

SILVER_DIR = BASE_DIR / "pipelines" / "silver"
OUTPUT_FILE = SILVER_DIR / "clean_claims.csv"
REJECTED_FILE = SILVER_DIR / "rejected_claims.csv"
EMPLOYEE_FILE = BASE_DIR / "pipelines" / "bronze" / "employees.csv"
QUALITY_REPORT_FILE = SILVER_DIR / "quality_report.csv"

def write_csv(file_path, records, fieldnames):
    with open(file_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def save_quality_report(quality_counts):
    with open(QUALITY_REPORT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=quality_counts.keys()
        )
        writer.writeheader()
        writer.writerow(quality_counts)

    print(f"Quality report saved to {QUALITY_REPORT_FILE}")


def load_employee_ids():
    employee_ids = set()

    with open(EMPLOYEE_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            employee_ids.add(row["employee_id"])

    return employee_ids



def load_fx_rates():
    rates = {}

    with open(FX_FILE, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        print("Detected headers:", reader.fieldnames)

        if not reader.fieldnames:
            raise ValueError("FX CSV is empty or has no header.")

        # Validate the expected columns.
        headers = [h.strip().lower() for h in reader.fieldnames]

        if "currency" not in headers or "rate_to_inr" not in headers:
            raise ValueError(
                f"Expected columns currency, rate_to_inr. Found: {headers}"
            )

        for row in reader:
            if None in row:
                raise ValueError(
                    f"Extra values found in FX CSV row: {row}"
                )

            cleaned = {
                key.strip().lower(): value.strip()
                for key, value in row.items()
                if key is not None and value is not None
            }

            rates[cleaned["currency"].upper()] = Decimal(
                cleaned["rate_to_inr"]
            )

    return rates




def load_category_mapping():
    mappings = {}

    with open(CATEGORY_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            keyword = row["merchant_keyword"].strip().lower()
            mappings[keyword] = row["standard_category"]

    return mappings


def standardise_category(merchant, original_category, mappings):
    merchant = merchant.lower()

    for keyword, category in mappings.items():
        if keyword in merchant:
            return category

    # If no merchant keyword matches, retain the generator's category.
    return original_category


def transform_claims():
    fx_rates = load_fx_rates()
    employee_ids = load_employee_ids()
    category_mapping = load_category_mapping()

    clean_claims = []
    rejected_claims = []
    quality_counts = {
    "total_records": 0,
    "valid_records": 0,
    "rejected_records": 0,
    "invalid_amount": 0,
    "invalid_currency": 0,
    "invalid_date": 0,
    "employee_not_found": 0
}
    

    with open(BRONZE_FILE, newline="", encoding="utf-8") as file:
        claims = csv.DictReader(file)

        for claim in claims:
            try:
                amount = Decimal(claim["amount"])
                currency = claim["currency"].upper()

                claim_date = datetime.strptime(
                    claim["date"], "%Y-%m-%d"
                ).date()

                submission_date = datetime.strptime(
                    claim["submission_date"], "%Y-%m-%d"
                ).date()

                if amount <= 0:
                    quality_counts["invalid_amount"] += 1
                    raise ValueError("Amount must be positive")

                if currency not in fx_rates:
                    quality_counts["invalid_currency"] += 1
                    raise ValueError("Invalid currency")

                if claim_date > submission_date:
                    quality_counts["invalid_date"] += 1
                    raise ValueError("Claim date cannot be after submission date")

                if claim["employee_id"] not in employee_ids:
                    quality_counts["employee_not_found"] += 1
                    raise ValueError("Employee does not exist")

                # Currency normalisation.
                amount_inr = amount * fx_rates[currency]

                # Merchant category standardisation.
                category = standardise_category(
                    claim["merchant"],
                    claim["category"],
                    category_mapping
                )

                clean_claim = {
                    "claim_id": claim["claim_id"],
                    "employee_id": claim["employee_id"],
                    "grade": claim["grade"],
                    "department": claim["department"],
                    "claim_date": claim_date.isoformat(),
                    "submission_date": submission_date.isoformat(),
                    "merchant": claim["merchant"],
                    "category": category,
                    "original_amount": str(amount),
                    "original_currency": currency,
                    "amount_inr": str(amount_inr.quantize(Decimal("0.01"))),
                    "receipt_hash": claim["receipt_hash"]
                }

                clean_claims.append(clean_claim)
                quality_counts["valid_records"] += 1

            except (ValueError, InvalidOperation) as error:
                rejected = dict(claim)
                rejected["rejection_reason"] = str(error)
                rejected_claims.append(rejected)
                quality_counts["rejected_records"] += 1

    # Write clean Silver records.
    fieldnames = ["claim_id", "employee_id", "grade", "department",
                          "claim_date", "submission_date", "merchant", "category",
                        "original_amount", "original_currency", "amount_inr",
                        "receipt_hash"]

    write_csv(OUTPUT_FILE, clean_claims, fieldnames)

    rejected_fields = list(clean_claims[0].keys()) + ["rejection_reason"]
    write_csv(REJECTED_FILE, rejected_claims, rejected_fields)

    print("Silver transformation completed.")
    print("Total processed:", len(clean_claims) + len(rejected_claims))
    print("Clean records:", len(clean_claims))
    print("Rejected records:", len(rejected_claims))
    save_quality_report(quality_counts)
    print("\n--- DATA QUALITY REPORT ---")
    for check, count in quality_counts.items():
        print(f"{check}: {count}")


if __name__ == "__main__":
    transform_claims()
