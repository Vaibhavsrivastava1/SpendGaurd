
import csv
from pathlib import Path

from sqlalchemy import select
from database import SessionLocal
from models import Employee

# CSV location relative to the project root
CSV_PATH = (
    Path(__file__).resolve().parent.parent
    / "pipelines"
    / "bronze"
    / "employees.csv"
)

def seed_employees():
    db = SessionLocal()

    inserted = 0
    updated = 0

    try:
        with open(CSV_PATH, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            required_columns = {
                "employee_id",
                "name",
                "grade",
                "department",
                "city_tier",
            }

            if not required_columns.issubset(reader.fieldnames or []):
                raise ValueError("Employee CSV is missing required columns")

            for row in reader:
                employee_id = int(row["employee_id"])

                employee = db.get(Employee, employee_id)

                if employee:
                    employee.name = row["name"]
                    employee.grade = row["grade"]
                    employee.department = row["department"]
                    employee.city_tier = row["city_tier"]
                    updated += 1
                else:
                    employee = Employee(
                        employee_id=employee_id,
                        name=row["name"],
                        grade=row["grade"],
                        department=row["department"],
                        city_tier=row["city_tier"],
                        is_active=True,
                    )
                    db.add(employee)
                    inserted += 1

        db.commit()

        print("Employee seeding completed!")
        print(f"Inserted: {inserted}")
        print(f"Updated: {updated}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_employees()
