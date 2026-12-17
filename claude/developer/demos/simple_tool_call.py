"""Simplest tool calling, step by step. FREE: uses a fake Claude.
Run:  python3 simple_tool_call.py
Real Claude: swap fake_claude(...) for client.messages.create(...) (costs money).
"""
import json

# ---- 1. YOUR real function (the "kitchen"). Claude never runs this. ----
def get_weather(city):
    data = {"Delhi": "31°C, sunny", "Mumbai": "29°C, humid"}
    if city not in data:
        raise ValueError(f"City '{city}' not found. Valid: {list(data)}")
    return data[city]

# ---- 2. The menu you show Claude: name + description + input schema ----
TOOLS = [{
    "name": "get_weather",
    "description": "Get current weather for a city. Use when the user asks about weather.",
    "input_schema": {"type": "object",
                     "properties": {"city": {"type": "string"}},
                     "required": ["city"]},
}]

# ---- Fake Claude: returns what the real API would return ----
def fake_claude(messages, tools):
    last = messages[-1]["content"]
    if isinstance(last, str):                       # user question -> ask for a tool
        return {"stop_reason": "tool_use", "content": [
            {"type": "tool_use", "id": "toolu_01", "name": "get_weather",
             "input": {"city": "Delhi"}}]}
    result = last[0]["content"]                     # got tool_result -> write the answer
    return {"stop_reason": "end_turn", "content": [
        {"type": "text", "text": f"It's {result} in Delhi right now."}]}

# ---- 3. The loop: the whole "agent" ----
messages = [{"role": "user", "content": "What's the weather in Delhi?"}]
step = 0
while True:
    step += 1
    resp = fake_claude(messages, TOOLS)             # real: client.messages.create(model=..., tools=TOOLS, messages=messages, max_tokens=1024)
    print(f"\n[{step}] CLAUDE replied, stop_reason={resp['stop_reason']}")
    print(json.dumps(resp["content"], indent=2, ensure_ascii=False))

    if resp["stop_reason"] != "tool_use":           # done -> final answer
        break

    messages.append({"role": "assistant", "content": resp["content"]})   # keep Claude's request
    results = []
    for block in resp["content"]:
        if block["type"] == "tool_use":
            print(f"[{step}] YOUR CODE runs {block['name']}({block['input']})")
            try:
                out, err = get_weather(**block["input"]), False
            except Exception as e:                  # never crash: tell Claude what went wrong
                out, err = str(e), True
            results.append({"type": "tool_result", "tool_use_id": block["id"],
                            "content": out, "is_error": err})
    messages.append({"role": "user", "content": results})               # send results back
    print(f"[{step}] SENT BACK:", json.dumps(results, ensure_ascii=False))
