
import csv
from pathlib import Path

from sqlalchemy import select
from database import SessionLocal
from models import Flag ,Claim

CSV_PATH = (
    Path(__file__).resolve().parent.parent
    / "pipelines" / "gold" / "claim_flags.csv"
)


def load_gold_flags():
    db = SessionLocal()
    inserted = 0
    skipped = 0

    try:
        with open(CSV_PATH, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            required = {
                "flag_id", "claim_id", "rule_code",
                "severity", "score", "explanation"
            }

            if not required.issubset(reader.fieldnames or []):
                raise ValueError("Gold CSV is missing required columns")

            for row in reader:
                flag_id = int(row["flag_id"])
                claim_id = int(row["claim_id"])

                existing = db.get(Flag, flag_id)

                if existing:
                    skipped += 1
                    continue

                # Ensure the corresponding claim exists.
                if db.get(Claim, claim_id) is None:
                    raise ValueError(
                        f"Claim {claim_id} does not exist in PostgreSQL"
                    )

                flag = Flag(
                    flag_id=flag_id,
                    claim_id=claim_id,
                    rule_code=row["rule_code"],
                    severity=row["severity"],
                    score=float(row["score"]),
                    status="OPEN",
                    explanation=row["explanation"]
                )

                db.add(flag)
                inserted += 1

        db.commit()

        print("Gold flags loaded successfully!")
        print("Inserted:", inserted)
        print("Skipped:", skipped)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    load_gold_flags()
