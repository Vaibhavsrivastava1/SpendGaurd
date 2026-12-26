
from langchain_ollama import ChatOllama

MODEL_NAME = "qwen3:1.7b"

llm = ChatOllama(
    model=MODEL_NAME,
    temperature=0,
    num_ctx=4096,
    reasoning=False,
)

def get_llm_with_tools(tools):
    return llm.bind_tools(tools)
