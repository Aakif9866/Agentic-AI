"""Ep 01 — First agent on the raw Messages API. Fill in the TODOs while watching."""

import json

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
MODEL = "claude-opus-5-5"

TOOLS = [
    {
        "name": "get_weather",
        "description": "Get the current weather for a city. Returns temperature in Celsius and conditions.",
        "input_schema": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "City name, e.g. 'Paris'"}},
            "required": ["city"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "name": "calculator",
        "description": "Evaluate a basic arithmetic expression like '12 * (3 + 4)'. Returns the number.",
        "input_schema": {
            "type": "object",
            "properties": {"expression": {"type": "string"}},
            "required": ["expression"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]


def get_weather(city: str) -> str:
    fake = {"paris": (14, "cloudy"), "hyderabad": (31, "sunny")}  # stub data — no real API needed
    temp, cond = fake.get(city.lower(), (20, "clear"))
    return json.dumps({"city": city, "temp_c": temp, "conditions": cond})


def calculator(expression: str) -> str:
    # TODO: evaluate safely (no bare eval on untrusted input!) — e.g. allow only digits/operators/parens
    raise NotImplementedError


def run_tool(name: str, tool_input: dict) -> str:
    # TODO: dispatch by name -> function(**tool_input)
    raise NotImplementedError


def step1_hello():
    resp = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hi in one sentence."}],
    )
    for block in resp.content:
        if block.type == "text":
            print(block.text)
    print("stop_reason:", resp.stop_reason, "| usage:", resp.usage)


def run_agent(prompt: str, max_iterations: int = 10) -> str:
    messages = [{"role": "user", "content": prompt}]
    for _ in range(max_iterations):
        resp = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            system="You are a helpful assistant. Use tools when they help.",
            tools=TOOLS,
            messages=messages,
        )
        # TODO 1: append the assistant turn (resp.content, not just text)
        # TODO 2: if resp.stop_reason != "tool_use": return the final text
        # TODO 3: for every block with type == "tool_use": run_tool(block.name, block.input)
        #         build tool_result blocks (use is_error=True on exceptions)
        # TODO 4: append ONE user message containing all tool_result blocks
        raise NotImplementedError
    return "Stopped: max_iterations reached"


if __name__ == "__main__":
    step1_hello()
    # print(run_agent("What's the weather in Paris and Hyderabad, and what's the temperature difference?"))
