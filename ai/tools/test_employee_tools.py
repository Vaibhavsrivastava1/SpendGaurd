
from ai.tools.employee_tools import get_employee_history


def main():
    # Replace 50 with the employee ID you want to test.
    # Replace 2 with the actual APPROVER user_id in your database.
    result = get_employee_history(
        employee_id=50,
        actor_user_id=2,
        relevant_category="Hotel",
        limit=5
    )

    print("\n========== EMPLOYEE HISTORY TEST ==========")
    print(result)

    if result["success"]:
        print("\nEmployee history retrieved successfully!")
        print("Employee:", result["employee"]["name"])
        print("Total claims:", result["statistics"]["total_claims"])
        print("Flagged claims:", result["statistics"]["flagged_claims"])
        print("Total flags:", result["statistics"]["total_flags"])
        print("History returned:", result["history_returned"])

        assert result["history_returned"] <= 5
    else:
        print("Error:", result["error"])


if __name__ == "__main__":
    main()
