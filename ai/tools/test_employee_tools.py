
from ai.tools.employee_tools import get_employee_history


def main():
    result = get_employee_history(50)

    print("\n========== EMPLOYEE HISTORY TEST ==========")
    print(result)

    if result["success"]:
        print("\nEmployee history retrieved successfully!")
        print("Employee:", result["employee"]["name"])
        print("Total claims:", result["statistics"]["total_claims"])
        print("Flagged claims:", result["statistics"]["flagged_claims"])
    else:
        print("Error:", result["error"])


if __name__ == "__main__":
    main()
