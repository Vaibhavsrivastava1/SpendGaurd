from database import SessionLocal
from models import Employee

db = SessionLocal()

try:
    employees = db.query(Employee).all()

    for employee in employees:
        print(
            employee.employee_id,
            employee.name,
            employee.department
        )
finally:
    db.close()
    