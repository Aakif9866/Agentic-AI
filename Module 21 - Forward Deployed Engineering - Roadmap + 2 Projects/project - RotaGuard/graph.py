"""The RotaGuard workflow: messages in, verified rota out, a manager in the loop.

    parse_all (LLM x N, parallel) -> clarify [interrupt: manager answers issues]
      -> solve (CP-SAT) --feasible--> END (published + verify report)
                        --infeasible--> conflict core -> explain (LLM) -> decide [interrupt] -> solve ...

    GATEWAY_ORDER=deepseek,groq uv run python graph.py customers/hospital --add customers/hospital/scenario_xmas_leave.jsonl

The demo answers the interrupts with a scripted manager (approve claimed leave,
drop anything unclear, take the recommended option). Session 4's UI replaces it.
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import TypeAdapter

from explain import Option, explain, options_for, why
from model import Constraint, Request, load_customer, load_requests
from parser import parse, validate
from solver import conflict_core, solve
from verify import report

MAX_ROUNDS = 3
constraints_ta = TypeAdapter(list[Constraint])


class State(TypedDict, total=False):
    customer: str
    messages: list[dict]       # {id, person, message} - raw, no gold labels
    auto: dict                 # request id -> constraints the validator let straight through
    issues: list[dict]         # for the manager
    providers: dict            # request id -> LLM provider that parsed it
    requests: list[dict]       # final Request dumps fed to the solver
    relax: list[str]           # rules the manager accepted breaking
    status: str                # published | infeasible | gave_up
    core: list[str]
    options: list[dict]
    explanation: dict
    rounds: int
    rota: dict
    report: dict


def _load(s: State):
    rules, people, _ = load_customer(s["customer"])
    return rules, people


def parse_all(s: State):
    rules, people = _load(s)

    def one(m):
        try:
            parsed, provider = parse(m["message"], m["person"], rules, people)
        except Exception as e:  # noqa: BLE001 - a failed parse becomes a manager issue, never a crash
            parsed, provider = None, f"failed: {str(e)[:80]}"
        ok, issues = validate(m["id"], m["message"], m["person"], parsed, rules, people)
        return m["id"], ok, issues, provider

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(one, s["messages"]))
    return {"auto": {rid: [c.model_dump(mode="json") for c in ok] for rid, ok, _, _ in results},
            "issues": [i.model_dump(mode="json") for _, _, iss, _ in results for i in iss],
            "providers": {rid: p for rid, _, _, p in results}}


def clarify(s: State):
    decisions = interrupt({"issues": s["issues"]}) if s["issues"] else {}
    extra = {}
    for issue in s["issues"]:
        d = decisions.get(issue["id"], "drop")   # unanswered = not applied (safe default)
        if d == "approve":
            cs = issue["constraints"]
        elif d == "soft":
            cs = [{**c, "hard": False} for c in issue["constraints"]]
        elif isinstance(d, dict):                 # manager typed the constraint in
            cs = [c.model_dump(mode="json") for c in constraints_ta.validate_python(d["constraints"])]
        else:
            cs = []
        extra.setdefault(issue["request_id"], []).extend(cs)
    reqs = [Request(id=m["id"], person=m["person"], message=m["message"],
                    constraints=s["auto"].get(m["id"], []) + extra.get(m["id"], [])).model_dump(mode="json")
            for m in s["messages"]]
    return {"requests": reqs, "relax": [], "rounds": 0}


def solve_node(s: State):
    rules, people = _load(s)
    reqs = [Request(**r) for r in s["requests"]]
    res = solve(rules, people, reqs, time_limit=20, relax=s["relax"])
    if res["rota"] is not None:
        return {"status": "published", "rota": res["rota"], "report": report(rules, people, res["rota"], reqs)}
    core = conflict_core(rules, people, reqs, relax=s["relax"])
    opts = options_for(core, reqs, rules)
    return {"status": "infeasible", "core": core, "options": [o.model_dump() for o in opts],
            "explanation": explain(core, opts, rules).model_dump()}


def decide(s: State):
    choice = interrupt({"core": s["core"], "options": s["options"], **s["explanation"]})
    opt = next((Option(**o) for o in s["options"] if o["id"] == choice), None)
    if opt is None:
        return {"status": "gave_up"}
    reqs, relax = s["requests"], list(s["relax"])
    if opt.action == "soften":
        reqs = [{**r, "constraints": [{**c, "hard": False} for c in r["constraints"]]} if r["id"] == opt.target else r
                for r in reqs]
    else:
        relax.append(opt.target)
    return {"requests": reqs, "relax": relax, "rounds": s["rounds"] + 1}


def after_solve(s: State):
    if s["status"] == "published":
        return END
    return "decide" if s["rounds"] < MAX_ROUNDS else END


g = StateGraph(State)
g.add_node("parse_all", parse_all)
g.add_node("clarify", clarify)
g.add_node("solve", solve_node)
g.add_node("decide", decide)
g.add_edge(START, "parse_all")
g.add_edge("parse_all", "clarify")
g.add_edge("clarify", "solve")
g.add_conditional_edges("solve", after_solve)
g.add_conditional_edges("decide", lambda s: END if s.get("status") == "gave_up" else "solve")
graph = g.compile(checkpointer=InMemorySaver())


def raw_messages(path: str, extra: str | None = None) -> list[dict]:
    """Strip the gold labels: the graph sees only what a manager's phone would."""
    reqs = load_requests(f"{path}/requests.jsonl") + (load_requests(extra) if extra else [])
    return [{"id": r.id, "person": r.person, "message": r.message} for r in reqs]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("customer")
    ap.add_argument("--add")
    a = ap.parse_args()
    cfg = {"configurable": {"thread_id": "demo"}, "recursion_limit": 30}

    out = graph.invoke({"customer": a.customer, "messages": raw_messages(a.customer, a.add)}, cfg)
    while "__interrupt__" in out:
        payload = out["__interrupt__"][0].value
        if "issues" in payload:
            print(f"\n[manager] {len(payload['issues'])} items need you:")
            answers = {}
            for i in payload["issues"]:
                answers[i["id"]] = "approve" if i["kind"] == "confirm_leave" else "drop"
                print(f"  {answers[i['id']]:>7} | {i['kind']:<14} | {i['text'][:110]}")
            out = graph.invoke(Command(resume=answers), cfg)
        else:
            print("\n[solver] INFEASIBLE. Clashing rules:\n  " + "\n  ".join(payload["core"]))
            print(f"[explainer] {payload['summary']}")
            for o in payload["options"]:
                print(f"  {o['id']}: {o['label']}")
            print(f"[explainer] recommends {payload['recommended']}: {payload['reason']}")
            print(f"[manager] picks {payload['recommended']}")
            out = graph.invoke(Command(resume=payload["recommended"]), cfg)

    print(f"\nstatus: {out['status']} after {out.get('rounds', 0)} manager decision(s); providers used: "
          f"{sorted(set(out['providers'].values()))}")
    if out["status"] == "published":
        rep = out["report"]
        print(f"verify: {len(rep['violations'])} violations {rep['violations'][:3]}")
        print(f"soft requests met: {rep['soft_requests_met']}  fairness: {rep['fairness']}")
        rules, people, _ = load_customer(a.customer)
        reqs = [Request(**r) for r in out["requests"]]
        p = max(people, key=lambda p: out["rota"][p.id].count(rules.fair_shifts[0]))
        q = f"Why am I on so many {rules.fair_shifts[0]} shifts this month?"
        print(f"\n[{p.name}] {q}\n[RotaGuard] {why(q, p, rules, people, out['rota'], reqs)}")
        json.dump(out["rota"], open("last_rota.json", "w"))
