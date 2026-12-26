
from ai.tools.claim_tools import get_claim


def main():
    result = get_claim(1)

    print("\n========== CLAIM TOOL TEST ==========")
    print(result)

    if result["success"]:
        print("\nClaim retrieval successful!")
        print("Claim ID:", result["claim"]["claim_id"])
        print("Employee:", result["employee"]["name"])
        print("Line items:", len(result["line_items"]))
    else:
        print("\nClaim retrieval failed:", result["error"])


if __name__ == "__main__":
    main()
