"""Baseline: can an LLM just write the rota? Scored by the same verify.py.

    uv run python evals/llm_baseline.py                    # all models x both customers
    uv run python evals/llm_baseline.py deepseek:deepseek-flash

The model gets every advantage: the rules spelled out, the roster, and the
requests ALREADY parsed into the gold constraints. So this isolates scheduling
from message-reading. One call per model per customer.
"""
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import gateway  # noqa: E402,F401  (bridges GEMINI_API_KEY -> GOOGLE_API_KEY, loads .env)
from langchain.chat_models import init_chat_model  # noqa: E402

from model import load_customer  # noqa: E402
from solver import solve  # noqa: E402
from verify import report  # noqa: E402

MODELS = ["deepseek:deepseek-flash", "deepseek:deepseek-v4-pro", "google_genai:gemini-3.8-flash", "groq:openai/gpt-oss-120b"]

PROMPT = """You are building a {days}-day staff rota for "{name}", starting {start} ({start_wd}).

SHIFTS: {shifts}

HARD RULES (must never be broken):
1. Each person works at most one shift per day, and only shifts listed for them in the roster.
2. Staff per shift, every day: {coverage}{overrides}
3. Skill mix per shift: {skills}
4. At least {rest} hours of rest between the end of one shift and the start of the next.
5. Weekly hours (each 7-day block from the start date) at most {maxh}h, or the person's own max if listed.
6. At most {cons} working days in a row. {cons_shift}
7. Approved leave (marked hard below) must be respected.

SOFT GOALS (break as few as possible): the requests not marked hard; each person close to their weekly
contract hours; spread {fair} shifts fairly.

ROSTER (id | name | skills | contract h/week | max h/week | shifts allowed):
{roster}

REQUESTS (already parsed):
{requests}

Output ONLY a json object mapping every person id to a string of exactly {days} characters, one per day in
order, each a shift code ({codes}) or "." for a day off. Example: {{"{eg}": "{eg_row}"}}"""


def prompt_for(rules, people, requests) -> str:
    over = "".join(f"\n   On {wd}: " + ", ".join(f"{s} {c.min}-{c.max}" for s, c in cv.items())
                   for wd, cv in rules.coverage_overrides.items())
    reqs = [json.dumps({**c.model_dump(mode="json"), "from_message": r.message})
            for r in requests if r.status == "ok" for c in r.constraints]
    return PROMPT.format(
        days=rules.days, name=rules.name, start=rules.start_date, start_wd=rules.start_date.strftime("%A"),
        shifts="; ".join(f"{k} {v.start:02d}:00-{(v.start + v.hours) % 24:02d}:00 ({v.hours}h)" for k, v in rules.shifts.items()),
        coverage=", ".join(f"{s} {c.min}-{c.max}" for s, c in rules.coverage.items()), overrides=over,
        skills=", ".join(f"{s}: at least {n} {k}" for s, d in rules.skill_min.items() for k, n in d.items()) or "none",
        rest=rules.min_rest_hours, maxh=rules.max_hours_per_week, cons=rules.max_consecutive_days,
        cons_shift=" ".join(f"At most {k} {s} shifts in a row." for s, k in rules.max_consecutive.items()),
        fair=", ".join(rules.fair_shifts),
        roster="\n".join(f"{p.id} | {p.name} | {','.join(p.skills) or '-'} | {p.contract_hours} | "
                         f"{p.max_hours or rules.max_hours_per_week} | {','.join(p.shifts)}" for p in people),
        requests="\n".join(reqs), codes=", ".join(rules.shifts), eg=people[0].id, eg_row="." * rules.days)


def to_rota(text: str, rules, people) -> dict:
    """Lenient: take the first {...} block; unknown chars become day off (the verifier still flags bad rows)."""
    m = re.search(r"\{.*\}", text, re.S)
    raw = json.loads(m.group(0)) if m else {}
    rota = {}
    for p in people:
        row = str(raw.get(p.id, ""))
        rota[p.id] = [ch if ch in rules.shifts else None for ch in row]
    return rota


def run(model: str, customer: str) -> dict:
    rules, people, requests = load_customer(ROOT / "customers" / customer)
    kwargs = {"timeout": 900, "max_tokens": 32000}
    llm = init_chat_model(model, temperature=0, **kwargs)
    t0 = time.time()
    try:
        msg = llm.invoke(prompt_for(rules, people, requests))
        rota = to_rota(msg.content if isinstance(msg.content, str) else str(msg.content), rules, people)
        usage = msg.usage_metadata or {}
    except Exception as e:  # noqa: BLE001 - a failed call is recorded, never scored as a rota
        return {"model": model, "customer": customer, "error": str(e)[:200]}
    rep = report(rules, people, rota, requests)
    kinds = {}
    for v in rep["violations"]:
        k = v.split(":")[0]
        kinds[k] = kinds.get(k, 0) + 1
    return {"model": model, "customer": customer, "seconds": round(time.time() - t0),
            "violations": len(rep["violations"]), "by_kind": kinds, "soft_met": rep["soft_requests_met"],
            "malformed_rows": sum(len(r) != rules.days for r in rota.values()),
            "tokens": {k: usage.get(k) for k in ("input_tokens", "output_tokens")}, "examples": rep["violations"][:5]}


if __name__ == "__main__":
    models = sys.argv[1:] or MODELS
    out = []
    for customer in ["hospital", "darkstore"]:
        rules, people, requests = load_customer(ROOT / "customers" / customer)
        t0 = time.time()
        r = solve(rules, people, requests, time_limit=20)
        rep = report(rules, people, r["rota"], requests)
        out.append({"model": "RotaGuard (CP-SAT)", "customer": customer, "seconds": round(time.time() - t0, 1),
                    "violations": len(rep["violations"]), "by_kind": {}, "soft_met": rep["soft_requests_met"]})
        print(json.dumps(out[-1]))
        for m in models:
            out.append(run(m, customer))
            print(json.dumps({k: v for k, v in out[-1].items() if k != "examples"}), flush=True)
    (ROOT / "evals" / "llm_baseline.json").write_text(json.dumps(out, indent=2))
