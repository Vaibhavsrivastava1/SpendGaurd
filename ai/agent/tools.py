
from langchain_core.tools import tool

from ai.tools.claim_tools import get_claim as fetch_claim
from ai.tools.employee_tools import (
    get_employee_history as fetch_employee_history,
)
from ai.tools.policy_tools import search_policy as fetch_policy
from ai.tools.currency_tools import convert_to_inr


def get_agent_tools(actor_user_id: int ,include_employee_history: bool = False):
    """
    Register tools for the SpendGuard Audit Agent.

    actor_user_id comes from authenticated application context.
    It is never supplied by the LLM.

    Investigation context is created separately for each
    agent instance to avoid sharing data between investigations.
    """

    investigation_context = {
        "claim": None,
        "employee": None,
        "line_items": [],
        "flags": [],
        "conversions": {},
    }

    # --------------------------------------------------
    # 1. GET CLAIM
    # --------------------------------------------------

    @tool
    def get_claim(claim_id: int) -> dict:
        """
        Retrieve claim details, employee information,
        expense line items and associated flags.
        """

        result = fetch_claim(claim_id)

        # Reset previous investigation context.
        investigation_context.update({
            "claim": None,
            "employee": None,
            "line_items": [],
            "flags": [],
            "conversions": {},
        })

        if not result.get("success"):
            return result

        investigation_context["claim"] = result["claim"]
        investigation_context["employee"] = result["employee"]
        investigation_context["line_items"] = result["line_items"]
        investigation_context["flags"] = result["flags"]

        return result

    # --------------------------------------------------
    # 2. GET EMPLOYEE HISTORY
    # --------------------------------------------------

    @tool
    def get_employee_history(employee_id: int) -> dict:
        """
        Retrieve employee claim history.

        Employee ID must match the employee associated
        with the currently investigated claim.
        """

        employee = investigation_context["employee"]
        claim = investigation_context["claim"]

        if employee is None or claim is None:
            return {
                "success": False,
                "error": "Retrieve a claim before requesting employee history."
            }

        if employee_id != claim["employee_id"]:
            return {
                "success": False,
                "error": "Employee ID does not match the investigated claim."
            }

        return fetch_employee_history(employee_id)

    # --------------------------------------------------
    # 3. SEARCH POLICY
    # --------------------------------------------------

    @tool
    def search_policy(query: str) -> dict:
        """
        Search expense policies using verified employee attributes.

        Grade and city tier are obtained from the database.
        The LLM cannot supply or override these attributes.
        """

        employee = investigation_context["employee"]

        if employee is None:
            return {
                "success": False,
                "error": "Retrieve a claim before searching policy details."
            }

        return fetch_policy(
        query=(
                f"Expense reimbursement policy for {query}. "
                f"Employee grade: {employee['grade']}. "
                f"City tier: {employee['city_tier']}. "
                "Check hotel limit, meal limit, accommodation limit, "
                "transport reimbursement limits and eligibility rules."
            ),
          grade=employee["grade"],
            city_tier=employee["city_tier"],
            amount_inr=None,
        )

    # --------------------------------------------------
    # 4. CONVERT EXPENSE TO INR
    # --------------------------------------------------

    @tool
    def convert_expense_to_inr(
        amount: float,
        currency: str,
    ) -> dict:
        """
        Convert an actual claim line-item amount into INR.

        Amount and currency must exactly match a retrieved
        line item. Conversion is performed by deterministic
        Python logic, never by the LLM.
        """

        line_items = investigation_context["line_items"]

        if not line_items:
            return {
                "success": False,
                "error": "Retrieve a claim before converting expenses."
            }

        currency = currency.strip().upper()

        matching_line = next(
            (
                line
                for line in line_items
                if float(line["amount"]) == float(amount)
                and line["currency"].upper() == currency
            ),
            None,
        )

        if matching_line is None:
            return {
                "success": False,
                "error": (
                    "Amount and currency do not match any line item "
                    "in the currently investigated claim."
                )
            }

        line_id = matching_line["line_id"]

        # Avoid unnecessary repeated conversions.
        if line_id in investigation_context["conversions"]:
            return investigation_context["conversions"][line_id]

        result = convert_to_inr(
            amount=matching_line["amount"],
            currency=matching_line["currency"],
        )

        if result.get("success"):
            investigation_context["conversions"][line_id] = result

        return result

    # --------------------------------------------------
    # REGISTER INVESTIGATION TOOLS
    # --------------------------------------------------

    tools = [
        get_claim,
        search_policy,
        convert_expense_to_inr,
    ]

    if include_employee_history:
        tools.append(get_employee_history)

    return tools
