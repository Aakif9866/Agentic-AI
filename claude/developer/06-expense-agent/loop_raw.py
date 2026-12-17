"""Version 1: the agent loop written BY HAND on the raw Messages API.

This is the loop the exam expects you to know cold. Every rule is marked [Rn]:
  R1 loop while stop_reason == "tool_use"
  R2 append the WHOLE assistant message (incl. tool_use + thinking blocks)
  R3 send ALL tool_results in ONE user message, matched by tool_use_id
  R4 tool errors go back as is_error: true; the loop never crashes
  R5 guardrails: turn cap + human approval for risky tools

Run:  uv run python loop_raw.py "your question"
"""

import sys

import anthropic
from dotenv import load_dotenv

import tools

load_dotenv()
client = anthropic.Anthropic()  # SDK retries 429/5xx itself (max_retries=2)
MAX_TURNS = 8  # R5


def new_stats() -> dict:
    return {"turns": 0, "in": 0, "out": 0, "tool_calls": 0, "errors": 0}


def run(question: str = "", messages: list | None = None, decision: bool | None = None,
        stats: dict | None = None):
    """Generator of UI events.

    Pausing for approval: when the model calls a RISKY tool, we yield
    {"kind": "needs_approval", "messages": ..., "stats": ...} and STOP.
    To resume, call run(messages=..., stats=..., decision=True/False).
    The API is stateless, so "pausing an agent" is just keeping `messages`.
    """
    messages = messages if messages is not None else [{"role": "user", "content": question}]
    stats = stats or new_stats()

    while stats["turns"] < MAX_TURNS:
        if messages[-1]["role"] == "user":  # our move is done -> ask the model
            resp = client.messages.create(
                model=tools.MODEL, max_tokens=4096, system=tools.SYSTEM,
                tools=tools.SCHEMAS, messages=messages,
                output_config={"effort": "low"},  # Haiku 5.5 thinks by default; low = fewer tokens
            )
            stats["turns"] += 1
            stats["in"] += resp.usage.input_tokens
            stats["out"] += resp.usage.output_tokens
            messages.append({"role": "assistant", "content": resp.content})  # R2: whole content, unchanged

            for b in resp.content:
                if b.type == "text" and b.text.strip():
                    yield {"kind": "text", "turn": stats["turns"], "text": b.text}

            if resp.stop_reason != "tool_use":  # R1: anything else ends the loop
                yield {"kind": "done", "text": _final_text(resp), "stats": _cost(stats),
                       "stop_reason": resp.stop_reason}
                return

        # The last message is the assistant's tool request. Run every tool_use in it.
        calls = [b for b in messages[-1]["content"] if b.type == "tool_use"]
        if decision is None and any(c.name in tools.RISKY for c in calls):
            risky = next(c for c in calls if c.name in tools.RISKY)
            yield {"kind": "needs_approval", "tool": risky.name, "input": risky.input,
                   "messages": messages, "stats": stats}  # R5: pause, nothing has run yet
            return

        results = []
        for c in calls:  # several calls in one turn = the model asked for them in parallel
            stats["tool_calls"] += 1
            if c.name in tools.RISKY and not decision:
                out, err = "The user REJECTED this action. Do not retry it; answer in chat instead.", True
            else:
                try:
                    out, err = tools.run_tool(c.name, c.input), False
                except Exception as e:  # R4: report, don't crash
                    out, err = f"Error: {e}", True
            stats["errors"] += err
            yield {"kind": "tool", "turn": stats["turns"], "name": c.name, "input": c.input,
                   "output": out, "is_error": err, "parallel": len(calls) > 1}
            results.append({"type": "tool_result", "tool_use_id": c.id, "content": out, "is_error": err})

        messages.append({"role": "user", "content": results})  # R3: ALL results, ONE message
        decision = None  # an approval covers one tool call only

    yield {"kind": "done", "text": f"Stopped: hit the {MAX_TURNS}-turn cap.", "stats": _cost(stats),
           "stop_reason": "max_turns"}


def _final_text(resp) -> str:
    return "\n".join(b.text for b in resp.content if b.type == "text").strip()


def _cost(s: dict) -> dict:
    return {**s, "cost_usd": s["in"] * tools.PRICE_IN + s["out"] * tools.PRICE_OUT}


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or tools.EXAMPLES[0]
    events = run(q)
    while True:
        for e in events:
            if e["kind"] == "tool":
                flag = "ERROR " if e["is_error"] else ""
                print(f"[turn {e['turn']}] {flag}{e['name']}({e['input']}) -> {e['output'][:120]!r}")
            elif e["kind"] == "text":
                print(f"[turn {e['turn']}] says: {e['text'][:200]}")
            elif e["kind"] == "done":
                print("\n" + e["text"] + "\n", e["stats"])
        if e["kind"] != "needs_approval":
            break
        ok = input(f"\nApprove {e['tool']}({str(e['input'])[:80]}...)? [y/N] ").strip().lower() == "y"
        events = run(messages=e["messages"], stats=e["stats"], decision=ok)
