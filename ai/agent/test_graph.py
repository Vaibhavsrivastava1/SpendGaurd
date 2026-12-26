
from langchain_core.messages import HumanMessage

from ai.agent.graph import build_audit_graph


def main():
    graph = build_audit_graph(actor_user_id=1)

    initial_state = {
        "messages": [
            HumanMessage(
                content="""
                Investigate claim 1.

                1. Retrieve claim details and flags.
                2. Convert its expense amount into INR.
                3. Search the policy for duplicate receipt rules.

                Do not retrieve employee history.
                Do not create a resolution.
                """
            )
        ],
        "claim_id": 1,
        "tool_call_count": 0,
        "tool_rounds": 0,
        "completed_tools": [],
    }

    print("\n========== SPENDGUARD AUDIT AGENT ==========\n")

    result = graph.invoke(
        initial_state,
        config={"recursion_limit": 15},
    )
    print("\n========== STRUCTURED TOOL RESULTS ==========")

    for item in result.get("tool_results", []):
        print("\nTool:", item["tool_name"])
        print("Arguments:", item["arguments"])
        print("Success:", item["success"])
        print("Result:", item["result"])

    print("\n========== TOOL EXECUTION TRACE ==========")

    for message in result["messages"]:
        print(f"\nMessage type: {message.type}")

        if message.type == "ai" and message.tool_calls:
            for call in message.tool_calls:
                print("Tool selected:", call["name"])
                print("Arguments:", call["args"])

        elif message.type == "tool":
            print("Tool result:", message.content[:1000])

    print("\n========== FINAL MESSAGE DEBUG ==========")

    final_message = result["messages"][-1]

    print("Content:", repr(final_message.content))
    print("Additional kwargs:", getattr(final_message, "additional_kwargs", {}))
    print("Response metadata:", getattr(final_message, "response_metadata", {}))
    print("Usage metadata:", getattr(final_message, "usage_metadata", {}))
    print("Tool calls:", getattr(final_message, "tool_calls", None))

    print("\n========== FINAL AGENT OUTPUT ==========")

    if final_message.type == "ai" and not final_message.tool_calls:
        print(final_message.content)
    else:
        print("The graph did not finish with a final AI response.")

    print("\n========== END ==========")


if __name__ == "__main__":
    main()
