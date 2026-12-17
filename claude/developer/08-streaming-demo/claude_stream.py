"""Claude streaming, three ways. LIVE ONLY (~$0.0005 per run on Haiku), so run it once, deliberately.

  uv run python claude_stream.py text     # just the words, as they arrive
  uv run python claude_stream.py events   # every raw Server-Sent Event, in order
  uv run python claude_stream.py tool     # tool arguments arrive as partial JSON -> buffer, parse at the end
"""

import json
import sys

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()
MODEL = "claude-haiku-5-5"


def text():
    # stream.text_stream yields only the text pieces. Simplest way to show typing in a UI.
    with client.messages.stream(model=MODEL, max_tokens=120,
                                messages=[{"role": "user", "content": "Explain streaming in 2 sentences."}]) as stream:
        for piece in stream.text_stream:
            print(piece, end="", flush=True)
        final = stream.get_final_message()  # same object messages.create() would have returned
    print(f"\n\nstop_reason={final.stop_reason} usage={final.usage}")


def events():
    # Iterating the stream itself yields the raw events. This is the wire protocol the exam asks about.
    with client.messages.stream(model=MODEL, max_tokens=60,
                                messages=[{"role": "user", "content": "Say hello in 5 words."}]) as stream:
        for ev in stream:
            detail = ""
            if ev.type == "content_block_delta" and ev.delta.type == "text_delta":
                detail = repr(ev.delta.text)
            elif ev.type == "message_delta":
                detail = f"stop_reason={ev.delta.stop_reason} output_tokens={ev.usage.output_tokens}"
            print(f"{ev.type:<22} {detail}")


def tool():
    # Tool input streams as input_json_delta fragments like '{"ci' 'ty": "Pa' 'ris"}'.
    # Each fragment alone is INVALID JSON. Buffer them and parse once at content_block_stop.
    weather = {"name": "get_weather", "description": "Current weather for a city.",
               "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}
    buf = ""
    with client.messages.stream(model=MODEL, max_tokens=200, tools=[weather],
                                tool_choice={"type": "tool", "name": "get_weather"},
                                messages=[{"role": "user", "content": "Weather in Paris?"}]) as stream:
        for ev in stream:
            if ev.type == "content_block_delta" and ev.delta.type == "input_json_delta":
                print("fragment:", repr(ev.delta.partial_json))
                buf += ev.delta.partial_json
            elif ev.type == "content_block_stop" and buf:
                print("parsed  :", json.loads(buf))  # only now is it valid
                buf = ""


if __name__ == "__main__":
    {"text": text, "events": events, "tool": tool}[(sys.argv[1:] or ["text"])[0]]()
