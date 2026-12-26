
from ai.tools.resolution_tools import draft_resolution


def main():
    result = draft_resolution(
        flag_id=1,
        recommended_action="INFO_REQUESTED",
        draft_reason=(
            "The expense requires additional supporting "
            "documentation before a final decision."
        ),
        created_by=1,
    )

    print("\n========== DRAFT RESOLUTION TEST ==========")
    print(result)

    if result["success"]:
        print("\nDraft created successfully.")
        print("Status:", result["resolution"]["status"])
        print("Controller approval is still required.")
    else:
        print("Failed:", result["error"])


if __name__ == "__main__":
    main()
