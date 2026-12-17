"""Exam Quiz Coach: quizzes you on THIS course's chapter READMEs.

Each agent pattern from chapter 07 is one small, labelled function:

  MEMORY              load_memory / record / memory_summary   (memory.json, survives restarts)
  PLANNING            make_plan          (pick the next chapters, weak ones first)
  HUMAN-IN-THE-LOOP   (in app.py)        you approve or edit the plan before anything runs
  CONTEXT MANAGEMENT  load_chapter + trim_history   (load only what's needed, cap the chat)
  STRUCTURED OUTPUT   _json_call         (output_config.format = JSON schema, no parsing guesswork)
  REFLECTION          critique           (a second call checks each question; regenerate once)

Run:  uv run python coach.py              (one quiz question in the terminal)
      uv run python coach.py --selftest   (pure logic, no API)
"""

import json
import re
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

HERE = Path(__file__).parent
# The course root, where 01-…/README.md … 24-…/README.md live. Copied into the Agentic AI repo,
# so it points back at the original course; override with COURSE_DIR.
COURSE = Path(os.getenv("COURSE_DIR", "~/Documents/AI/courses/Claude Courses/Claude Certified Developer")).expanduser()
MEMORY = HERE / "memory.json"
MODEL = "claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.10 / 1e6, 0.50 / 1e6

load_dotenv(HERE / ".env")
_client = None


def client():
    global _client
    _client = _client or anthropic.Anthropic()
    return _client


# =========================== CONTEXT MANAGEMENT ===============================
def chapters() -> dict[str, tuple[str, Path]]:
    """{"05": ("Multi Agent Architecture", path)} for every chapter README with real content."""
    out = {}
    for d in sorted(COURSE.glob("[0-9][0-9]-*")):
        readme = d / "README.md"
        if readme.exists() and readme.stat().st_size > 1500 and d.name[:2] not in ("01", "02"):
            out[d.name[:2]] = (d.name[3:].replace("-", " ").title(), readme)
    return out


def load_chapter(num: str) -> str:
    """Load ONLY the chapter being quizzed, not all 24 (~95 KB). Practice answers are cut
    so the question writer can't just copy them."""
    text = chapters()[num][1].read_text()
    return re.sub(r"<details>.*?</details>", "", text, flags=re.S)[:12000]


def trim_history(history: list[dict], keep: int = 4) -> list[dict]:
    """Keep the last `keep` chat messages; older ones collapse into one note.
    Stops a long tutoring chat from growing the prompt forever."""
    if len(history) <= keep:
        return history
    dropped = len(history) - keep
    note = {"role": "user", "content": f"(Earlier: {dropped} messages about this question were trimmed.)"}
    rest = history[-keep:]
    if rest[0]["role"] == "user":  # roles must alternate: merge the note into the first user turn
        rest = [{"role": "user", "content": note["content"] + "\n" + rest[0]["content"]}] + rest[1:]
    else:
        rest = [note] + rest
    return rest


# ================================== MEMORY ====================================
def load_memory() -> dict:
    return json.loads(MEMORY.read_text()) if MEMORY.exists() else {"chapters": {}}


def save_memory(mem: dict):
    MEMORY.write_text(json.dumps(mem, indent=2))


def record(mem: dict, num: str, score: float, missed: str) -> dict:
    c = mem["chapters"].setdefault(num, {"asked": 0, "score_sum": 0.0, "misses": []})
    c["asked"] += 1
    c["score_sum"] += score
    if missed and score < 0.8:
        c["misses"] = (c["misses"] + [missed])[-3:]  # keep only the last 3: memory needs pruning too
    return mem


def mastery(mem: dict, num: str) -> float | None:
    c = mem["chapters"].get(num)
    return c["score_sum"] / c["asked"] if c and c["asked"] else None


def memory_summary(mem: dict) -> str:
    """A compact digest goes into the prompt, never the raw history (context management + memory)."""
    lines = []
    for num, (title, _) in chapters().items():
        m = mastery(mem, num)
        if m is None:
            lines.append(f"{num} {title}: never quizzed")
        else:
            miss = mem["chapters"][num]["misses"]
            lines.append(f"{num} {title}: {m:.0%} over {mem['chapters'][num]['asked']} q"
                         + (f"; weak on: {'; '.join(miss)}" if miss else ""))
    return "\n".join(lines)


# ============================ STRUCTURED OUTPUT ===============================
USAGE = {"calls": 0, "in": 0, "out": 0}


def _json_call(system: str, user: str, schema: dict, effort: str = "low") -> dict:
    """One Claude call that MUST return JSON matching `schema` (structured outputs)."""
    schema = {**schema, "additionalProperties": False, "required": list(schema["properties"])}
    r = client().messages.create(
        model=MODEL, max_tokens=2048, system=system,
        messages=[{"role": "user", "content": user}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    )
    USAGE["calls"] += 1
    USAGE["in"] += r.usage.input_tokens
    USAGE["out"] += r.usage.output_tokens
    if r.stop_reason != "end_turn":  # e.g. max_tokens: the JSON would be cut off
        raise RuntimeError(f"Claude stopped early: {r.stop_reason}")
    return json.loads(next(b.text for b in r.content if b.type == "text"))


def cost() -> float:
    return USAGE["in"] * PRICE_IN + USAGE["out"] * PRICE_OUT


# ================================= PLANNING ===================================
def make_plan(mem: dict, n: int = 3) -> dict:
    """Plan before acting: choose which chapters to quiz and say why."""
    return _json_call(
        "You plan study sessions for the Claude Certified Developer exam. Prioritise chapters "
        "never quizzed or with low scores; mix in one strong chapter for spaced review.",
        f"Student memory:\n{memory_summary(mem)}\n\nPick exactly {n} chapter numbers to quiz now.",
        {"type": "object", "properties": {
            "chapters": {"type": "array", "items": {"type": "string"}, "description": "two-digit numbers"},
            "why": {"type": "string", "description": "one sentence"}}},
    )


# ============================== ACTING (+ memory) ==============================
QUESTION = {"type": "object", "properties": {
    "question": {"type": "string"},
    "answer_key": {"type": "string", "description": "the ideal short answer"},
    "concept": {"type": "string", "description": "the concept tested, 2-5 words"}}}


def write_question(num: str, mem: dict, feedback: str = "") -> dict:
    weak = "; ".join(mem["chapters"].get(num, {}).get("misses", []))
    return _json_call(
        "You write ONE exam-style question from the chapter notes. Scenario-based, one clear correct "
        "answer, answerable from the notes alone. Answer key: 1-3 sentences.",
        f"CHAPTER NOTES:\n{load_chapter(num)}\n\n"
        + (f"The student was weak on: {weak}. Prefer testing that.\n" if weak else "")
        + (f"Your previous attempt was rejected: {feedback}. Fix that.\n" if feedback else ""),
        QUESTION,
    )


# ================================= REFLECTION =================================
def critique(q: dict, num: str) -> dict:
    """A second, independent check of the first call's output (evaluator / reflection)."""
    return _json_call(
        "You are a strict exam editor. Reject a question if it is ambiguous, has more than one "
        "defensible answer, gives the answer away, or is not answerable from the notes.",
        f"NOTES:\n{load_chapter(num)}\n\nQUESTION: {q['question']}\nANSWER KEY: {q['answer_key']}",
        {"type": "object", "properties": {"ok": {"type": "boolean"}, "problem": {"type": "string"}}},
    )


def next_question(num: str, mem: dict) -> dict:
    """Write -> critique -> regenerate at most once. Returns the question plus the reflection trace."""
    q = write_question(num, mem)
    check = critique(q, num)
    trace = [{"attempt": 1, **check}]
    if not check["ok"]:
        q = write_question(num, mem, feedback=check["problem"])
        trace.append({"attempt": 2, "ok": True, "problem": "(regenerated with the editor's feedback)"})
    return {**q, "chapter": num, "reflection": trace}


def grade(q: dict, answer: str) -> dict:
    return _json_call(
        "Grade a student's exam answer against the key. Be fair: accept different wording. "
        "score 0..1. feedback: 1-2 sentences. missed_concept: the concept they missed in 3-8 words, '' if nothing.",
        f"QUESTION: {q['question']}\nKEY: {q['answer_key']}\nSTUDENT: {answer}",
        {"type": "object", "properties": {
            "score": {"type": "number"}, "feedback": {"type": "string"}, "missed_concept": {"type": "string"}}},
    )


def tutor(q: dict, history: list[dict], answer: str = "", result: dict | None = None) -> str:
    """Follow-up chat about the current question. History is trimmed before every call."""
    r = client().messages.create(
        model=MODEL, max_tokens=1024, output_config={"effort": "low"},
        system=f"You are a concise exam tutor. Explain using these notes.\n\n{load_chapter(q['chapter'])}\n\n"
               f"Current question: {q['question']}\nKey: {q['answer_key']}\n"
               f"Student's answer: {answer}\nGrade: {result or 'not graded yet'}",
        messages=trim_history(history),
    )
    USAGE["calls"] += 1
    USAGE["in"] += r.usage.input_tokens
    USAGE["out"] += r.usage.output_tokens
    return next(b.text for b in r.content if b.type == "text")


# =================================== CLI ======================================
def _selftest():
    assert "05" in chapters() and "01" not in chapters()
    assert "<details>" not in load_chapter("05")
    mem = {"chapters": {}}
    record(mem, "05", 0.4, "context isolation")
    record(mem, "05", 1.0, "")
    assert abs(mastery(mem, "05") - 0.7) < 1e-9 and mem["chapters"]["05"]["misses"] == ["context isolation"]
    for i in range(5):
        record(mem, "06", 0.0, f"miss {i}")
    assert mem["chapters"]["06"]["misses"] == ["miss 2", "miss 3", "miss 4"]  # pruned to 3
    assert "never quizzed" in memory_summary(mem) and "70%" in memory_summary(mem)
    h = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"} for i in range(7)]
    t = trim_history(h, 4)
    assert len(t) == 4 and t[0]["role"] == "assistant" or t[0]["content"].startswith("(Earlier")
    roles = [m["role"] for m in t]
    assert all(a != b for a, b in zip(roles, roles[1:])), roles  # still alternating
    assert t[-1]["content"] == "m6"
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
        sys.exit()
    mem = load_memory()
    plan = make_plan(mem)
    print("PLAN:", plan["chapters"], "-", plan["why"])
    q = next_question(plan["chapters"][0], mem)
    print("REFLECTION:", q["reflection"])
    print(f"\nQ ({q['chapter']}): {q['question']}")
    g = grade(q, input("Your answer: "))
    print(f"\nScore {g['score']:.0%}: {g['feedback']}\nKey: {q['answer_key']}")
    save_memory(record(mem, q["chapter"], g["score"], g["missed_concept"]))
    print(f"\n{USAGE['calls']} calls, ${cost():.4f}")
