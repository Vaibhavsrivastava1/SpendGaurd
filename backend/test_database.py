
from database import SessionLocal
from models import Employee

db = SessionLocal()

try:
    employee = Employee(
        name="Rahul Sharma",
        grade="G5",
        department="Engineering",
        city_tier="TIER_1"
    )

    db.add(employee)
    db.commit()
    db.refresh(employee)

    print("Employee created!")
    print("Employee ID:", employee.employee_id)
    saved_employee = db.get(Employee, employee.employee_id)

    print("Retrieved employee:")
    print(saved_employee.name)
    print(saved_employee.department)


    # UPDATE
    saved_employee = db.get(Employee, employee.employee_id)

    if saved_employee:
        saved_employee.department = "Finance"
        db.commit()
        db.refresh(saved_employee)

        print("Updated department:", saved_employee.department)


    # DELETE
    saved_employee = db.get(Employee, employee.employee_id)

    if saved_employee:
        db.delete(saved_employee)
        db.commit()

        print("Employee deleted successfully!")

finally:
    db.close()
