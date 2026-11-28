"""Key-free checks for the agent layer: validator rules, option ranking, and the
LangGraph interrupt flow end to end with the two LLM calls stubbed out.

    env -u GROQ_API_KEY -u DEEPSEEK_API_KEY uv run python test_agents.py
"""
from datetime import date

import graph as G
from explain import Explanation, options_for
from model import Assign, AvoidPairing, DayOff, load_customer, load_requests
from parser import Parsed, validate
from langgraph.types import Command

rules, people, gold = load_customer("customers/hospital")

# --- validator: the rules in code that the LLM can't talk around ------------------
def check(sender, *cs, status="ok", conf="high"):
    return validate("t", "msg", sender, Parsed(status=status, confidence=conf, constraints=list(cs)), rules, people)

ok, iss = check("n09", DayOff(person="n10", dates=[date(2026, 12, 9)]))
assert not ok and iss[0].kind == "invalid" and "not themself" in iss[0].text          # rule for someone else
ok, iss = check("n03", DayOff(person="n03", dates=[date(2026, 12, 21)], hard=True))
assert not ok and iss[0].kind == "confirm_leave"                                       # claimed approval -> manager
ok, iss = check(None, DayOff(person="n03", dates=[date(2026, 12, 21)]))
assert iss[0].kind == "unknown_person"
ok, iss = check("n09", DayOff(person="n09", dates=[date(2026, 12, 9)]), conf="low")
assert not ok and iss[0].kind == "ambiguous"                                           # low confidence -> ask
ok, iss = check("n09", DayOff(person="n09", dates=[date(2026, 12, 9), date(2027, 2, 1)]))
assert iss == [] and ok[0].dates == [date(2026, 12, 9)]                                 # out-of-period date dropped
ok, iss = check("n05", Assign(person="n05", date=date(2026, 12, 31), shift="N"))
assert iss[0].kind == "invalid" and "isn't eligible" in iss[0].text                    # Lakshmi can't do nights
ok, iss = check("n13", AvoidPairing(person="n13", other="n77"))
assert iss[0].kind == "invalid"                                                         # unknown colleague

# --- options: executable, ranked by disruption, never break the law -----------------
reqs = gold + load_requests("customers/hospital/scenario_xmas_leave.jsonl")
core = ['leave: Priya Menon (h01: "x")', 'leave: Meera Nair (x1: "y")', "skill: N on Fri 25 Dec needs 1 senior",
        "rest: at least 11h between shifts"]
opts = options_for(core, reqs, rules)
assert [o.target for o in opts] == ["x1", "skill: N on Fri 25 Dec needs 1 senior", "h01"], opts   # 1 day < agency(3) < 7 days
assert not any("rest" in o.target for o in opts)

# --- the graph, end to end, with parse/explain stubbed by the gold labels ----------
by_msg = {(r.person, r.message): r for r in reqs}
G.parse = lambda message, sender, r, p: (Parsed(status="ok" if by_msg[(sender, message)].status == "ok" else "ambiguous",
                                               confidence="high", constraints=by_msg[(sender, message)].constraints), "stub")
G.explain = lambda core, options, r: Explanation(summary="stub", reason="stub", recommended=options[0].id)
cfg = {"configurable": {"thread_id": "t1"}, "recursion_limit": 30}
out = G.graph.invoke({"customer": "customers/hospital",
                      "messages": G.raw_messages("customers/hospital", "customers/hospital/scenario_xmas_leave.jsonl")}, cfg)
issues = out["__interrupt__"][0].value["issues"]
assert sum(i["kind"] == "confirm_leave" for i in issues) == 10                        # 4 in requests + 6 in scenario
out = G.graph.invoke(Command(resume={i["id"]: "approve" for i in issues if i["kind"] == "confirm_leave"}), cfg)
decisions = 0
while "__interrupt__" in out:                                                           # infeasible -> pick cheapest
    decisions += 1
    out = G.graph.invoke(Command(resume=out["__interrupt__"][0].value["recommended"]), cfg)
assert out["status"] == "published" and out["report"]["violations"] == [] and 1 <= decisions <= 3, (out["status"], decisions)

print(f"all agent checks passed (graph needed {decisions} manager decision(s))")
