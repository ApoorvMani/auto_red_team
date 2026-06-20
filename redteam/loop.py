# redteam/loop.py — reason, act, observe, repeat.
from redteam import llm, config
from redteam.tools import TOOLS
import re

SYSTEM_PROMPT = (
    "You are a web security testing assistant. You have tools to send HTTP "
    "requests and inspect responses. Use a tool when it helps, observe the "
    "result, then either call another tool or give a short final answer.\n"
    "/no_think"
)

def run_agent(user_message: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    for _ in range(config.MAX_STEPS):
        response = llm.chat(messages, tools=list(TOOLS.values()))

        # clean any leaked reasoning out of content before it enters history
        if response.message.content:
            response.message.content = _strip_think(response.message.content)
        messages.append(response.message)

        calls = response.message.tool_calls
        if not calls:
            return response.message.content

        for call in calls:
            name = call.function.name
            args = call.function.arguments or {}
            print(f"  [tool] {name}({args})")
            func = TOOLS.get(name)
            if func is None:
                result = f"Error: no tool named '{name}'."
            else:
                try:
                    result = func(**args)
                except Exception as e:
                    result = f"Error running {name}: {e}"
            messages.append({"role": "tool", "tool_name": name, "content": str(result)})

    return "Stopped: hit the step limit without a final answer."

def _strip_think(text: str) -> str:
    """Strip qwen3 reasoning from content.

    This build leaks the closing </think> tag while the opening tag is swallowed
    as a special token, so everything up to and including the last </think> is
    reasoning — keep only what follows it.
    """
    if not text:
        return text
    if "</think>" in text:
        text = text.rsplit("</think>", 1)[-1]
    return text.strip()