import random
from faker import Faker
import csv 
import os

# Reproducibility
SEED = 42

fake = Faker()
Faker.seed(SEED)
random.seed(SEED)


def generate_employees(count=100):
    employees = []
    city_tiers = ["TIER_1", "TIER_2", "TIER_3"]

    grades = ["G1", "G2", "G3", "G4", "G5", "G6"]
    departments = [
        "Engineering",
        "Finance",
        "HR",
        "Sales",
        "Marketing"
    ]

    for employee_id in range(1, count + 1):
        employee = {
            "employee_id": employee_id,
            "name": fake.name(),
            "grade": random.choice(grades),
            "department": random.choice(departments),
            "city_tier": random.choice(city_tiers),
        }

        employees.append(employee)

    return employees
def generate_expense_claims(employees, count=100):
    claims = []

    categories = [
        "Travel",
        "Hotel",
        "Food",
        "Transport",
        "Office Supplies"
    ]

    currencies = ["INR", "USD", "EUR", "GBP"]

    for claim_id in range(1, count + 1):
        employee = random.choice(employees)
        currency = random.choice(currencies)

        expense_date = fake.date_between(
            start_date="-1y",
            end_date="-14d"
        )

        submission_date = fake.date_between(
            start_date=expense_date,
            end_date="today"
        )

        claim = {
            "claim_id": claim_id,
            "employee_id": employee["employee_id"],
            "grade": employee["grade"],
            "department": employee["department"],
            "date": expense_date,
            "submission_date": submission_date,
            "merchant": fake.company(),
            "category": random.choice(categories),
            "amount": round(
    random.uniform(100, 15000) / {
        "INR": 1.0,
        "USD": 83.0,
        "EUR": 90.0,
        "GBP": 105.0
    }[currency],
    2
),
            "currency": currency,
            "receipt_hash": fake.sha256()
        }

        claims.append(claim)

    return claims


def save_to_csv(claims):
    output_dir = "pipelines/bronze"
    os.makedirs(output_dir, exist_ok=True)

    output_file = os.path.join(
        output_dir,
        "expense_claims.csv"
    )

    fieldnames = [
        "claim_id",
        "employee_id",
        "grade",
        "department",
        "date",
        "submission_date",
        "merchant",
        "category",
        "amount",
        "currency",
        "receipt_hash"
    ]

    with open(output_file, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        writer.writeheader()
        writer.writerows(claims)

    print(f"Saved {len(claims)} claims to {output_file}")


def inject_duplicates(claims, count=100):
    if count * 2 > len(claims):
        raise ValueError("Not enough claims to inject duplicates")

    for i in range(count):
        source_claim = claims[i]
        duplicate_claim = claims[count + i]

        # Reuse the original receipt hash
        duplicate_claim["receipt_hash"] = source_claim["receipt_hash"]

    print(f"Injected {count} duplicate receipt pairs.")

    return claims


def inject_split_transactions(claims, count=100):
    if 200 + count * 2 > len(claims):
        raise ValueError("Not enough claims for split injection")

    for i in range(count):
        first = claims[200 + i * 2]
        second = claims[200 + i * 2 + 1]

        # Make both claims belong to the same employee
        second["employee_id"] = first["employee_id"]
        second["grade"] = first["grade"]
        second["department"] = first["department"]

        # Same merchant and expense category
        first["merchant"] = "Business Hotel"
        second["merchant"] = "Business Hotel"

        first["category"] = "Hotel"
        second["category"] = "Hotel"

        # Same expense date: definitely within 24 hours
        second["date"] = first["date"]

        # Both individually below the sample limit
        first["amount"] = 9000.00
        second["amount"] = 9000.00

        first["currency"] = "INR"
        second["currency"] = "INR"

        # Submission dates must not precede expense dates
        second["submission_date"] = first["date"]

    print(f"Injected {count} split-transaction pairs.")
    return claims

def inject_policy_breaches(claims, count=100):
    start = 400

    if start + count > len(claims):
        raise ValueError("Not enough claims for policy-breach injection")

    HOTEL_LIMIT_INR = 20000

    for i in range(count):
        claim = claims[start + i]

        claim["category"] = "Hotel"
        claim["currency"] = "INR"
        claim["amount"] = HOTEL_LIMIT_INR + 5000

    print(f"Injected {count} hotel per-diem breaches.")
    return claims

def inject_weekend_spend(claims, count=100):
    start = 500

    if start + count > len(claims):
        raise ValueError("Not enough claims for weekend injection")

    from datetime import timedelta

    for i in range(count):
        claim = claims[start + i]

        # Find the next Saturday
        expense_date = claim["date"]
        days_until_saturday = (5 - expense_date.weekday()) % 7

        if days_until_saturday == 0:
            days_until_saturday = 7

        weekend_date = expense_date + timedelta(
            days=days_until_saturday
        )

        claim["date"] = weekend_date
        claim["submission_date"] = weekend_date

    print(f"Injected {count} weekend expense claims.")
    return claims


def save_employees_to_csv(employees):
    output_file = "pipelines/bronze/employees.csv"

    os.makedirs("pipelines/bronze", exist_ok=True)

    fieldnames = [
        "employee_id",
        "name",
        "grade",
        "department",
        "city_tier"
    ]

    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(employees)

    print(f"Saved {len(employees)} employees to {output_file}")

def inject_statistical_outliers(claims, count=10):
    for i in range(count):
        claim = claims[600 + i]

        claim["category"] = "Hotel"
        claim["grade"] = "G5"
        claim["currency"] = "INR"
        claim["amount"] = 500000.00

    print(f"Injected {count} statistical outliers.")
    return claims    



if __name__ == "__main__":
    employees = generate_employees(100)

    claims = generate_expense_claims(
        employees,
        count=20000
    )

    claims = inject_duplicates(claims, count=100)

    claims = inject_split_transactions(
        claims,
        count=100
    )

    claims = inject_policy_breaches(
        claims,
        count=100
    )

    claims = inject_weekend_spend(
        claims,
        count=100
    )
    claims = inject_statistical_outliers(claims, count=10)

    save_to_csv(claims)
    save_employees_to_csv(employees)




