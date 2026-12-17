"""API Lab: one function per Messages API mechanic the exam tests.

Each function makes REAL calls (Haiku 5.5, fractions of a cent) and returns
plain dicts, so you can see exactly what was sent and what came back.

Run:  uv run python lab.py            (all demos except batches)
      uv run python lab.py batch      (submit a batch and poll until it ends)
"""

import base64
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")
MODEL = "claude-haiku-5-5"
client = anthropic.Anthropic()  # retries 429/5xx/connection errors twice by default

WEATHER_TOOL = {
    "name": "get_weather",
    "description": "Get the current weather for a city. Use when asked about weather.",
    "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
}


def _usage(u) -> dict:
    return {k: getattr(u, k, None) for k in
            ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}


def _text(resp) -> str:
    return "".join(b.text for b in resp.content if b.type == "text")


# 1 ─ STOP REASONS ───────────────────────────────────────────────────────────────
def stop_reasons() -> list[dict]:
    """Trigger four different stop_reason values on purpose."""
    cases = [
        ("end_turn", "Finished naturally. Show the answer.",
         dict(max_tokens=200, messages=[{"role": "user", "content": "Say hello in exactly 3 words."}])),
        ("max_tokens", "Hit YOUR cap, so the output is cut off. Never treat it as complete (or as valid JSON).",
         dict(max_tokens=30, messages=[{"role": "user", "content": "Write a 300-word story about a lighthouse."}])),
        ("stop_sequence", "Hit one of your stop_sequences. resp.stop_sequence tells you which.",
         dict(max_tokens=200, stop_sequences=["7"],
              messages=[{"role": "user", "content": "Count from 1 to 10 separated by spaces. Only the numbers."}])),
        ("tool_use", "Claude wants a tool run. Run it, send a tool_result, call again.",
         dict(max_tokens=300, tools=[WEATHER_TOOL],
              messages=[{"role": "user", "content": "What's the weather in Chennai?"}])),
    ]
    out = []
    for expected, lesson, params in cases:
        r = client.messages.create(model=MODEL, output_config={"effort": "low"}, **params)
        out.append({"expected": expected, "got": r.stop_reason, "stop_sequence": r.stop_sequence,
                    "content_types": [b.type for b in r.content], "text": _text(r)[:200],
                    "tool_calls": [{"name": b.name, "input": b.input} for b in r.content if b.type == "tool_use"],
                    "lesson": lesson, "request": {k: v for k, v in params.items() if k != "tools"}})
    return out


# 2 ─ STREAMING ──────────────────────────────────────────────────────────────────
def streaming(on_event=print) -> dict:
    """Print the raw Server-Sent Events, in order. on_event(type, detail) is called live."""
    counts, tool_json = {}, ""
    with client.messages.stream(
        model=MODEL, max_tokens=400, tools=[WEATHER_TOOL], output_config={"effort": "low"},
        messages=[{"role": "user", "content": "In one short sentence say you'll check, then get Delhi's weather."}],
    ) as stream:
        for ev in stream:  # raw SSE events (the SDK also offers stream.text_stream for just text)
            name = ev.type
            if name == "content_block_delta":
                name = f"content_block_delta · {ev.delta.type}"
            if name not in ("text", "input_json", "thinking", "signature", "citation"):  # skip SDK helper events
                counts[name] = counts.get(name, 0) + 1
                detail = ""
                if ev.type == "content_block_start":
                    detail = ev.content_block.type
                elif ev.type == "content_block_delta" and ev.delta.type == "text_delta":
                    detail = repr(ev.delta.text)
                elif ev.type == "content_block_delta" and ev.delta.type == "input_json_delta":
                    tool_json += ev.delta.partial_json
                    detail = f"partial JSON so far: {tool_json!r}"
                elif ev.type == "message_delta":
                    detail = f"stop_reason={ev.delta.stop_reason}, output_tokens={ev.usage.output_tokens}"
                on_event(name, detail)
        final = stream.get_final_message()  # the assembled Message, same as messages.create()
    return {"event_counts": counts, "stop_reason": final.stop_reason,
            "tool_input_parsed": next((b.input for b in final.content if b.type == "tool_use"), None),
            "usage": _usage(final.usage)}


# 3 ─ PROMPT CACHING ─────────────────────────────────────────────────────────────
def course_notes() -> str:
    """A big, stable document: every chapter README of this course (~25K tokens)."""
    # Copied out of the original course: read its chapter READMEs from there (override with COURSE_DIR).
    course = Path(os.getenv("COURSE_DIR", "~/Documents/AI/courses/Claude Courses/Claude Certified Developer")).expanduser()
    return "\n\n".join(p.read_text() for p in sorted(course.glob("[0-9][0-9]-*/README.md")))


def caching() -> list[dict]:
    """Same prefix twice (write, then read), then a timestamp in front of it (cache broken)."""
    notes = course_notes()

    def ask(prefix_extra: str = ""):
        system = [{"type": "text", "text": f"{prefix_extra}Answer only from the course notes below."},
                  {"type": "text", "text": notes, "cache_control": {"type": "ephemeral"}}]  # breakpoint
        r = client.messages.create(model=MODEL, max_tokens=150, system=system, output_config={"effort": "low"},
                                   messages=[{"role": "user", "content": "In one line: what is context isolation?"}])
        return _usage(r.usage)

    rows = [{"call": "1 · first time", "usage": ask(), "lesson": "Cache WRITE: costs ~1.25x for those tokens."},
            {"call": "2 · same prefix", "usage": ask(), "lesson": "Cache READ: ~0.1x, a 90% saving, and faster."},
            {"call": "3 · timestamp added at the start", "usage": ask(f"Current time: {datetime.now()}. "),
             "lesson": "Any change BEFORE the breakpoint breaks the cache, so it's a fresh write. "
                       "Keep timestamps and user names after the cached part."}]
    return rows


# 4 ─ MESSAGE BATCHES ────────────────────────────────────────────────────────────
REVIEWS = {
    "r1": "Arrived on time and works perfectly. Love it!",
    "r2": "Broke after two days. Waste of money.",
    "r3": "It's okay. Does the job, nothing special.",
    "r4": "Customer support was rude but the product is great.",
    "r5": "Terrible packaging, item was dented.",
}


def batch_submit() -> str:
    batch = client.messages.batches.create(requests=[
        {"custom_id": cid, "params": {
            "model": MODEL, "max_tokens": 50, "output_config": {"effort": "low"},
            "messages": [{"role": "user", "content":
                          f"Classify the sentiment as positive, negative or mixed. One word only.\n\n{text}"}]}}
        for cid, text in REVIEWS.items()])
    return batch.id


def batch_status(batch_id: str) -> dict:
    b = client.messages.batches.retrieve(batch_id)
    out = {"id": b.id, "processing_status": b.processing_status, "request_counts": b.request_counts.to_dict()}
    if b.processing_status == "ended":
        results = {}
        for r in client.messages.batches.results(batch_id):  # arrives in ANY order: key by custom_id
            results[r.custom_id] = (_text(r.result.message).strip() if r.result.type == "succeeded"
                                    else r.result.type)
        out["results"] = [{"custom_id": cid, "review": REVIEWS[cid], "label": results.get(cid)} for cid in REVIEWS]
    return out


# 5 ─ COUNT TOKENS ───────────────────────────────────────────────────────────────
def count_tokens(text: str) -> dict:
    msgs = [{"role": "user", "content": text}]
    counted = client.messages.count_tokens(model=MODEL, messages=msgs).input_tokens  # free, nothing generated
    r = client.messages.create(model=MODEL, max_tokens=50, messages=msgs, output_config={"effort": "low"})
    return {"count_tokens_said": counted, "real_input_tokens": r.usage.input_tokens,
            "lesson": "Count before sending to check limits and estimate cost. It's free and generates nothing."}


# 6 ─ THINKING ───────────────────────────────────────────────────────────────────
def thinking(effort: str = "high") -> dict:
    """Adaptive thinking: the MODEL decides whether and how much to think; effort steers it.
    (On an easy question it may not think at all, which is the point of 'adaptive'.)"""
    q = ("Three friends split a restaurant bill. Asha pays twice what Ben pays, Ben pays $6 more than Chen, "
         "and together they paid $114 including an 8% service charge. How much did each pay before the charge?")
    r = client.messages.create(model=MODEL, max_tokens=4000, output_config={"effort": effort},
                               thinking={"type": "adaptive", "display": "summarized"},
                               messages=[{"role": "user", "content": q}])
    summary = "".join(b.thinking for b in r.content if b.type == "thinking")
    old = {"type": "enabled", "budget_tokens": 2000}
    try:
        client.messages.create(model=MODEL, max_tokens=4000, thinking=old,
                               messages=[{"role": "user", "content": "hi"}])
        old_result = "accepted"
    except anthropic.BadRequestError as e:
        old_result = f"400 BadRequestError: {e.message}"
    return {"effort": effort, "thinking_summary": summary[:800], "answer": _text(r),
            "content_types": [b.type for b in r.content], "usage": _usage(r.usage),
            "old_style_budget_tokens": old_result}


# 7 ─ ERRORS & RETRIES ───────────────────────────────────────────────────────────
def errors() -> list[dict]:
    """Provoke real errors and catch them most-specific-first."""
    trials = [
        ("Wrong model id", lambda: client.messages.create(
            model="claude-haiku-9-9", max_tokens=10, messages=[{"role": "user", "content": "hi"}])),
        ("Bad request (empty messages)", lambda: client.messages.create(
            model=MODEL, max_tokens=10, messages=[])),
        ("Bad API key", lambda: anthropic.Anthropic(api_key="sk-ant-wrong", max_retries=0).messages.create(
            model=MODEL, max_tokens=10, messages=[{"role": "user", "content": "hi"}])),
        ("Network down (no server)", lambda: anthropic.Anthropic(
            base_url="http://127.0.0.1:9", max_retries=0, timeout=3).messages.create(
            model=MODEL, max_tokens=10, messages=[{"role": "user", "content": "hi"}])),
    ]
    out = []
    for name, call in trials:
        try:
            call()
            caught, status, retry = "no error", None, "-"
        except anthropic.NotFoundError as e:
            caught, status, retry = "NotFoundError", e.status_code, "No: fix the model id"
        except anthropic.AuthenticationError as e:
            caught, status, retry = "AuthenticationError", e.status_code, "No: fix the key"
        except anthropic.BadRequestError as e:
            caught, status, retry = "BadRequestError", e.status_code, "No: fix the request"
        except anthropic.RateLimitError as e:
            caught, status, retry = "RateLimitError", e.status_code, "Yes: honour retry-after"
        except anthropic.APIStatusError as e:  # 500, 529 overloaded, ...
            caught, status, retry = type(e).__name__, e.status_code, "Yes if >= 500: backoff"
        except anthropic.APIConnectionError as e:
            caught, status, retry = type(e).__name__, None, "Yes: backoff (SDK retries by default)"
        out.append({"trial": name, "caught": caught, "status": status, "retry?": retry})
    return out


# 8 ─ VISION / PDF ───────────────────────────────────────────────────────────────
def vision(data: bytes, media_type: str, question: str) -> dict:
    kind = "document" if media_type == "application/pdf" else "image"
    block = {"type": kind, "source": {"type": "base64", "media_type": media_type,
                                      "data": base64.standard_b64encode(data).decode()}}
    r = client.messages.create(model=MODEL, max_tokens=600, output_config={"effort": "low"},
                               messages=[{"role": "user", "content": [block, {"type": "text", "text": question}]}])
    return {"block_type": kind, "answer": _text(r), "usage": _usage(r.usage),
            "lesson": "File block first, then the question. Images cost about width x height / 750 tokens."}


if __name__ == "__main__":
    if sys.argv[1:] == ["batch"]:
        bid = batch_submit()
        print("submitted", bid)
        while (s := batch_status(bid))["processing_status"] != "ended":
            print(s["processing_status"], s["request_counts"])
            time.sleep(15)
        print(json.dumps(s, indent=2))
        sys.exit()
    for name, fn in [("STOP REASONS", stop_reasons), ("CACHING", caching), ("ERRORS", errors),
                     ("COUNT TOKENS", lambda: count_tokens("How do I enable prompt caching?")),
                     ("THINKING", thinking)]:
        print(f"\n===== {name}")
        print(json.dumps(fn(), indent=2, default=str))
    print("\n===== STREAMING")
    print(json.dumps(streaming(lambda t, d: print(f"  {t:<40} {d}")), indent=2, default=str))
