"""Offline check: drive the expense-agent's hand-written loop against a FAKE Claude API.

    uv run --project developer/06-expense-agent python fake_api_check.py

The real `anthropic` SDK builds and sends every request, but httpx.MockTransport
answers it locally. So this proves the upgraded SDK still accepts the request
shapes and parses the responses into typed blocks, with zero API calls and $0.
It also scans every .py in claude/ for model IDs that aren't current.
"""
import ast
import json
import os
import pathlib
import sys

import anthropic
import httpx2 as httpx  # anthropic 1.x+ moved from httpx to its fork httpx2

HERE = pathlib.Path(__file__).parent
CURRENT = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-fable-5-2",
           "haiku", "sonnet", "opus"}  # Agent SDK aliases
DELIBERATE_BAD = {"claude-haiku-9-9", "claude-does-not-exist"}  # 404 demos, kept on purpose

# --- 1. fake API: turn 1 asks for two tools in parallel, turn 2 answers -------------
sent: list[dict] = []


def handler(req: httpx.Request) -> httpx.Response:
    body = json.loads(req.content)
    sent.append(body)
    usage = {"input_tokens": 100, "output_tokens": 20}
    base = {"id": f"msg_fake{len(sent)}", "type": "message", "role": "assistant", "model": body["model"],
            "stop_sequence": None, "usage": usage}
    if len(sent) == 1:
        return httpx.Response(200, json={**base, "stop_reason": "tool_use", "content": [
            {"type": "text", "text": "Checking."},
            {"type": "tool_use", "id": "toolu_1", "name": "overview", "input": {}},
            {"type": "tool_use", "id": "toolu_2", "name": "no_such_tool", "input": {}},
        ]})
    return httpx.Response(200, json={**base, "stop_reason": "end_turn",
                                     "content": [{"type": "text", "text": "Done."}]})


fake = anthropic.Anthropic(api_key="fake-offline", max_retries=0,
                           http_client=httpx.Client(transport=httpx.MockTransport(handler)))
anthropic.Anthropic = lambda *a, **k: fake  # loop_raw builds its client at import time

sys.path.insert(0, str(HERE / "developer/06-expense-agent"))
os.chdir(HERE / "developer/06-expense-agent")
import loop_raw  # noqa: E402

events = list(loop_raw.run("How much did I spend?"))
kinds = [e["kind"] for e in events]
tools_ev = [e for e in events if e["kind"] == "tool"]

assert len(sent) == 2, f"expected 2 API calls, got {len(sent)}"
assert sent[0]["output_config"] == {"effort": "low"}
assert not {"temperature", "top_p", "top_k"} & sent[0].keys(), "sampling params 400 on API 2026-10-21"
assert [t["name"] for t in tools_ev] == ["overview", "no_such_tool"] and tools_ev[0]["parallel"]
assert tools_ev[1]["is_error"], "unknown tool must come back as is_error, not crash (R4)"
second = sent[1]["messages"]
assert second[1]["role"] == "assistant" and len(second[1]["content"]) == 3, "R2: whole assistant turn"
assert second[2]["role"] == "user" and [b["tool_use_id"] for b in second[2]["content"]] == ["toolu_1", "toolu_2"], "R3"
assert kinds[-1] == "done" and events[-1]["text"] == "Done."
print(f"ok  fake loop: {len(sent)} requests, rules R1-R4 hold, anthropic {anthropic.__version__}")

# --- 2. static scan: every model= string is current ----------------------------------
bad = []
for f in HERE.rglob("*.py"):
    if ".venv" in f.parts:
        continue
    for node in ast.walk(ast.parse(f.read_text())):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("claude-") \
                and node.value.count("-") >= 2 and " " not in node.value:
            if node.value not in CURRENT | DELIBERATE_BAD:
                bad.append(f"{f.relative_to(HERE)}:{node.lineno} {node.value}")
assert not bad, "stale model IDs:\n" + "\n".join(bad)
print("ok  model IDs: all current (2 deliberate 404 demos kept)")
