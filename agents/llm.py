
# This script Connects to Qwen3

from langchain_ollama import ChatOllama
from config import OLLAMA_MODEL, OLLAMA_BASE_URL
llm=ChatOllama(model=OLLAMA_MODEL,base_url=OLLAMA_BASE_URL,temperature=0,reasoning=False,num_ctx=4096)
