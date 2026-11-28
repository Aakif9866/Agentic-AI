"""Key-free checks for the engine. No LLM anywhere.

    uv run python test_solver.py
"""
from datetime import date

from model import Assign, DayOff, Person, Request, Rules, load_customer
from solver import conflict_core, diff, solve
from verify import report, violations

# --- a tiny ward: 6 people, 7 days, day + night shifts ---------------------------
rules = Rules(name="tiny", start_date=date(2026, 12, 7), days=7,
              shifts={"D": {"start": 7, "hours": 12}, "N": {"start": 19, "hours": 12}},
              coverage={"D": {"min": 1, "max": 2}, "N": {"min": 1, "max": 1}},
              skill_min={"N": {"senior": 1}}, min_rest_hours=11, max_hours_per_week=48,
              max_consecutive_days=4, max_consecutive={"N": 3}, fair_shifts=["N"])
people = [Person(id=f"p{i}", name=f"P{i}", skills=["senior"] if i < 3 else [], contract_hours=36, shifts=["D", "N"])
          for i in range(6)]

# 1. a feasible solve passes the independent verifier
res = solve(rules, people, [], time_limit=10)
assert res["status"] == "OPTIMAL", res["status"]
assert violations(rules, people, res["rota"]) == []

# 2. the verifier catches seeded breaks of each rule
bad = {p.id: [None] * 7 for p in people}
bad["p0"][:2] = ["N", "D"]                 # night then day: 0h rest
assert any(v.startswith("rest:") for v in violations(rules, people, bad))
assert any(v.startswith("coverage:") for v in violations(rules, people, bad))
bad["p3"][2] = "N"                         # night with no senior
assert any(v.startswith("skill:") for v in violations(rules, people, bad))
run = {p.id: [None] * 7 for p in people}
run["p1"] = ["D"] * 5 + [None] * 2         # 5 days in a row, max 4
assert any(v.startswith("consecutive:") for v in violations(rules, people, run))
leave = [Request(id="r1", person="p0", message="leave",
                 constraints=[DayOff(person="p0", dates=[date(2026, 12, 7)], hard=True)])]
assert any(v.startswith("leave:") for v in violations(rules, people, bad, leave))
# malformed rota (an LLM returned a short row): reported, never a crash
short = {**{p.id: [None] * 7 for p in people}, "p0": ["D"] * 3}
assign = [Request(id="a", person="p0", message="m", constraints=[Assign(person="p0", date=date(2026, 12, 13), shift="D")])]
rep = report(rules, people, short, assign)
assert any("row has 3 days" in v for v in rep["violations"]) and rep["soft_requests_met"] == "0/1"

# 3. impossible leave -> a minimal, readable conflict core
all_seniors_off = [Request(id=f"x{i}", person=f"p{i}", message="leave",
                           constraints=[DayOff(person=f"p{i}", dates=[date(2026, 12, 9)], hard=True)]) for i in range(3)]
assert solve(rules, people, all_seniors_off, time_limit=10)["rota"] is None
core = conflict_core(rules, people, all_seniors_off)
assert len(core) == 4 and sum(c.startswith("leave:") for c in core) == 3, core
assert any(c.startswith("skill: N on Wed 09 Dec") for c in core), core

# 4. repair after a sick call: few changes, history frozen, sick person off, still valid
base = res["rota"]
sick = Request(id="s", person="p0", message="sick",
               constraints=[DayOff(person="p0", dates=[date(2026, 12, 10), date(2026, 12, 11)], hard=True)])
rep = solve(rules, people, [sick], time_limit=10, prev=base, freeze_before=3)["rota"]
assert rep["p0"][3] is None and rep["p0"][4] is None
assert all(rep[p.id][:3] == base[p.id][:3] for p in people)
assert violations(rules, people, rep, [sick]) == []
assert len(diff(rules, people, base, rep)) <= 6

# 5. both real customers: valid rotas from the same engine
for c in ["hospital", "darkstore"]:
    r, p, q = load_customer(f"customers/{c}")
    out = solve(r, p, q, time_limit=15)
    assert out["rota"] is not None, (c, out["status"])
    assert report(r, p, out["rota"], q)["violations"] == [], c

print("all engine checks passed")
