# redteam/llm.py — the only code that talks to Ollama.
from ollama import Client
from redteam import config

_client = Client(host=config.OLLAMA_HOST)

def chat(messages, tools):
    """Send one chat turn with our standard settings."""
    return _client.chat(
        model=config.MODEL,
        messages=messages,
        tools=tools,
        think=config.THINK,
        options=config.LLM_OPTIONS,
    )