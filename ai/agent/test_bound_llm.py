
from langchain_core.messages import HumanMessage
from ai.agent.llm import get_llm_with_tools
from ai.agent.tools import get_agent_tools

tools = get_agent_tools(actor_user_id=1)
llm_with_tools = get_llm_with_tools(tools)

response = llm_with_tools.invoke([
    HumanMessage(
        content=(
            "The investigation tools have already completed. "
            "Write a short report using this evidence: "
            "Claim 1 has a HIGH DUPLICATE_RECEIPT flag. "
            "The expense is 48.34 EUR, converted to 4350.60 INR. "
            "Policy section 8 says potential duplicates require "
            "investigation and are not proof of misconduct."
        )
    )
])

print("Content:", repr(response.content))
print("Tool calls:", response.tool_calls)
print("Additional kwargs:", response.additional_kwargs)
print("Metadata:", response.response_metadata)
