
from datetime import date
from decimal import Decimal

from database import SessionLocal
from models import Claim, ClaimLine

db = SessionLocal()

try:
    claim = Claim(
        employee_id=5,
        claim_date=date(2026, 12, 10),
        submission_date=date(2026, 12, 10),
        status="SUBMITTED"
    )

    claim.lines.append(
        ClaimLine(
            merchant="Taj Hotel",
            category="Hotel",
            amount=Decimal("8500.00"),
            currency="INR",
            receipt_hash="test_receipt_001"
        )
    )

    db.add(claim)
    db.commit()
    db.refresh(claim)

    print("Claim created:", claim.claim_id)

except Exception:
    db.rollback()
    raise

finally:
    db.close()
