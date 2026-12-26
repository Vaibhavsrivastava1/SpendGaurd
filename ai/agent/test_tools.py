
from ai.agent.tools import get_agent_tools


def main():
    tools = get_agent_tools(actor_user_id=1)

    print("\n========== LANGGRAPH TOOL REGISTRATION ==========")

    for agent_tool in tools:
        print("Tool:", agent_tool.name)
        print("Description:", agent_tool.description)
        print("-" * 50)

    print("Total registered tools:", len(tools))


if __name__ == "__main__":
    main()
