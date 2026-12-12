
from sqlalchemy import select
from database import SessionLocal
from models import Employee

employees = [
    {
        "name": "Aarav Sharma",
        "grade": "G5",
        "department": "Engineering",
        "city_tier": "TIER_1",
    },
    {
        "name": "Priya Verma",
        "grade": "G4",
        "department": "Finance",
        "city_tier": "TIER_1",
    },
    {
        "name": "Rohan Singh",
        "grade": "G3",
        "department": "HR",
        "city_tier": "TIER_2",
    },
    {
        "name": "Ananya Gupta",
        "grade": "G6",
        "department": "Engineering",
        "city_tier": "TIER_2",
    },
]

db = SessionLocal()

try:
    inserted = 0

    for data in employees:
        existing = db.scalar(
            select(Employee).where(
                Employee.name == data["name"],
                Employee.department == data["department"],
            )
        )

        if existing is None:
            db.add(Employee(**data))
            inserted += 1

    db.commit()
    print(f"Seed completed. Inserted {inserted} employees.")

except Exception:
    db.rollback()
    raise

finally:
    db.close()
