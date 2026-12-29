
from langchain_core.tools import tool

from ai.tools.claim_tools import get_claim as fetch_claim
from ai.tools.employee_tools import (
    get_employee_history as fetch_employee_history,
)
from ai.tools.resolution_tools import draft_resolution as create_draft_resolution
from ai.tools.policy_tools import search_policy as fetch_policy
from ai.tools.currency_tools import convert_to_inr


def get_agent_tools(
    actor_user_id: int,
    include_employee_history: bool = False,
    allow_draft_resolution: bool = False,
):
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

        result = fetch_claim(claim_id, actor_user_id)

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

        categories = [
        line.get("category")
        for line in investigation_context["line_items"]
        if line.get("category")
    ]

        relevant_category = categories[0] if categories else None

        return fetch_employee_history(
            employee_id=employee_id,
            actor_user_id=actor_user_id,
            relevant_category=relevant_category,
            limit=5,
        )

    # --------------------------------------------------
    # 3. SEARCH POLICY
    # --------------------------------------------------

    @tool
    def search_policy(query: str) -> dict:
        """
        Search expense policies using verified employee attributes.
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

        Amount and currency must match a retrieved line item.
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
    # 5. DRAFT RESOLUTION
    # --------------------------------------------------

    @tool
    def draft_resolution(
        flag_id: int,
        recommended_action: str,
        draft_reason: str,
    ) -> dict:
        """
        Create a pending recommendation for an OPEN flag
        belonging to the currently investigated claim.

        This tool cannot approve or reject a claim.
        Final decisions belong to an authorized controller.
        """

        if investigation_context["claim"] is None:
            return {
                "success": False,
                "error": "Retrieve a claim before drafting a resolution."
            }

        flags = investigation_context["flags"]

        matching_flag = next(
            (
                flag for flag in flags
                if flag["flag_id"] == flag_id
            ),
            None,
        )

        if matching_flag is None:
            return {
                "success": False,
                "error": "Flag does not belong to the investigated claim."
            }

        if matching_flag["status"] != "OPEN":
            return {
                "success": False,
                "error": "Only open flags can receive recommendations."
            }

        return create_draft_resolution(
            flag_id=flag_id,
            recommended_action=recommended_action,
            draft_reason=draft_reason,
            actor_user_id=actor_user_id,
        )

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

    if allow_draft_resolution:
        tools.append(draft_resolution)

    return tools
