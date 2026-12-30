
import os
from langchain_ollama import ChatOllama

MODEL_NAME = "qwen3:1.7b"
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
).rstrip("/")

llm = ChatOllama(
    model=MODEL_NAME,
    base_url=OLLAMA_BASE_URL,
    temperature=0,
    num_ctx=4096,
    reasoning=False,
)

def get_llm_with_tools(tools):
    return llm.bind_tools(tools)

