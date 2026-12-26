
from ai.agent.llm import get_llm_with_tools
from ai.agent.tools import get_agent_tools


def main():
    tools = get_agent_tools(actor_user_id=1)

    model = get_llm_with_tools(tools)

    response = model.invoke([
        (
            "system",
            "You are a corporate expense audit assistant. "
            "Use the get_claim tool to retrieve claim details. "
            "Do not create recommendations or resolutions."
        ),
        (
            "human",
            "Investigate claim number 1. First retrieve its details."
        ),
    ])

    print("\n========== MODEL TOOL-CALL TEST ==========")

    print("Model response:")
    print(response.content)

    print("\nRequested tool calls:")

    for tool_call in response.tool_calls:
        print("Tool:", tool_call["name"])
        print("Arguments:", tool_call["args"])

    if any(
        tool_call["name"] == "get_claim"
        for tool_call in response.tool_calls
    ):
        print("\nSUCCESS: Qwen3 selected get_claim.")
    else:
        print("\nTool call was not generated. Inspect model response.")


if __name__ == "__main__":
    main()
