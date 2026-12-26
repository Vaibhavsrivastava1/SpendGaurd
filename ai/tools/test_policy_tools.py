
from ai.tools.policy_tools import search_policy


def main():
    result = search_policy(
        query="DUPLICATE_RECEIPT",
        grade="G3",
        city_tier="TIER_1",
    )

    print("\n========== POLICY TOOL TEST ==========")

    if result["success"]:
        evidence = result["evidence"]

        print("\nStructured results:")
        print(evidence["structured_results"])

        print("\nSemantic results:")
        for item in evidence["semantic_results"][:3]:
            print("\nMetadata:", item["metadata"])
            print("\nSource:", item["metadata"]["document"])
            print("Content:", item["content"][:200])

        print("\nPolicy retrieval successful!")

        

    else:
        print("Policy retrieval failed:", result["error"])


if __name__ == "__main__":
    main()
