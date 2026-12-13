
import csv
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parents[2]
FILE = BASE_DIR / "pipelines" / "silver" / "clean_claims.csv"

with open(FILE, newline="", encoding="utf-8") as f:
    claims = list(csv.DictReader(f))

outliers = [
    claim for claim in claims
    if float(claim["amount_inr"]) >= 500000
]

print("Records above INR 500,000:", len(outliers))

print("\nFirst 20 matching records:")
for claim in outliers[:20]:
    print(
        "Claim:", claim["claim_id"],
        "| Category:", claim["category"],
        "| Grade:", claim["grade"],
        "| Amount:", claim["amount_inr"]
    )

print("\nCounts by category and grade:")
counts = Counter(
    (claim["category"], claim["grade"]) for claim in outliers
)

for group, count in counts.items():
    print(group, ":", count)
