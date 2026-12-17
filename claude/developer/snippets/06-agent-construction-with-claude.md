# 06-agent-construction-with-claude — code snippets

## 2. The agent loop on the raw API (memorise this)

```python
import anthropic
client = anthropic.Anthropic()

tools = [{
  "name": "get_weather",
  "description": "Get current weather for a city. Use when the user asks about "
                 "weather. Returns temperature in C and conditions.",
  "input_schema": {"type": "object",
                   "properties": {"city": {"type": "string", "description": "City name"}},
                   "required": ["city"]},
}]

def run_tool(name, args):
    if name == "get_weather":
        return f"{args['city']}: 31C, humid"
    raise ValueError(f"unknown tool {name}")

messages = [{"role": "user", "content": "Weather in Chennai and Delhi?"}]
for _ in range(10):                                   # guardrail: iteration cap
    resp = client.messages.create(model="claude-haiku-5-5", max_tokens=1000,
                                  tools=tools, messages=messages)
    messages.append({"role": "assistant", "content": resp.content})
    if resp.stop_reason != "tool_use":
        break
    results = []
    for b in resp.content:                            # may be several (parallel)
        if b.type == "tool_use":
            try:
                out, err = run_tool(b.name, b.input), False
            except Exception as e:
                out, err = str(e), True               # let the model recover
            results.append({"type": "tool_result", "tool_use_id": b.id,
                            "content": out, "is_error": err})
    messages.append({"role": "user", "content": results})  # ALL results, ONE message
print(resp.content[-1].text)
```

## 3. Claude Agent SDK (Python)

```python
# uv add claude-agent-sdk
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions

async def main():
    opts = ClaudeAgentOptions(
        system_prompt="You are a careful repo assistant.",
        allowed_tools=["Read", "Grep", "Glob"],     # auto-approved (least privilege)
        permission_mode="default",
        max_turns=10,
        cwd=".",
    )
    async for msg in query(prompt="Summarise this repo's structure", options=opts):
        print(msg)

asyncio.run(main())
```

## 9. Setup from scratch

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
cd "06-agent-construction-with-claude/expense-agent"
uv sync                     # creates .venv and installs exactly what uv.lock lists
cp .env.example .env        # Windows: copy .env.example .env
```

```bash
uv run python tools.py      # prints "tools selftest ok". No API call
```

