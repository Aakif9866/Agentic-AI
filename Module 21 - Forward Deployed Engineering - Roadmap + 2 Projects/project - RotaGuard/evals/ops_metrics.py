"""Operations metrics: what the manager feels, per customer.

    uv run python evals/ops_metrics.py      # no LLM; ~5 min (40 solves)

- base rota: solve time, violations, wishes met, fairness, hours off contract
- 10 random sick calls (fixed seed): repair (history frozen, changes penalised)
  vs a full re-solve; how many shifts move, how long, still valid? A failed repair
  records its conflict core. NB a full re-solve may rewrite days that already happened.
- skill capacity: skilled shifts needed per week vs what skilled people can supply
"""

import json
import pathlib
import random
import statistics
import sys
from datetime import timedelta

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from model import DayOff, Request, load_customer  # noqa: E402
from solver import conflict_core, diff, solve  # noqa: E402
from verify import report  # noqa: E402

def capacity(rules, people):
    """Per skill: shifts/week the rules demand vs shifts/week skilled staff can give (6 days max each)."""
    out = {}
    for skill in {k for d in rules.skill_min.values() for k in d}:
        need = sum(n for d in rules.skill_min.values() for k, n in d.items() if k == skill) * 7
        staff = [p for p in people if skill in p.skills]
        supply = len(staff) * min(rules.max_consecutive_days, 7)
        out[skill] = {"people": len(staff), "needed_per_week": need, "max_supply_per_week": supply,
                      "utilisation": round(need / supply, 2),
                      "supply_with_one_off": (len(staff) - 1) * min(rules.max_consecutive_days, 7)}
    return out


N_SICK, TIME = 10, 10
out = {}
for customer in ["hospital", "darkstore"]:
    rules, people, requests = load_customer(ROOT / "customers" / customer)
    base = solve(rules, people, requests, time_limit=20)
    rep = report(rules, people, base["rota"], requests)
    rng = random.Random(7)
    sick_runs = []
    for i in range(N_SICK):
        p = rng.choice([p for p in people if any(base["rota"][p.id])])
        start, length = rng.randint(3, rules.days - 4), rng.randint(1, 3)
        dates = [rules.date(start) + timedelta(days=k) for k in range(length)]
        sick = Request(id=f"sick{i}", person=p.id, message="sick", constraints=[DayOff(person=p.id, dates=dates, hard=True)])
        reqs = requests + [sick]
        rep_ = solve(rules, people, reqs, time_limit=TIME, prev=base["rota"], freeze_before=start)
        fresh = solve(rules, people, reqs, time_limit=TIME)
        sick_runs.append({
            "person": p.name, "from": str(dates[0]), "days": length,
            "shifts_lost": sum(1 for d in range(start, start + length) if base["rota"][p.id][d]),
            "repair_changes": len(diff(rules, people, base["rota"], rep_["rota"])) if rep_["rota"] else None,
            "fresh_changes": len(diff(rules, people, base["rota"], fresh["rota"])) if fresh["rota"] else None,
            "repair_seconds": rep_["seconds"],
            "repair_violations": len(report(rules, people, rep_["rota"], reqs)["violations"]) if rep_["rota"] else None,
            "core": None if rep_["rota"] else conflict_core(rules, people, reqs, prev=base["rota"], freeze_before=start)})
        print(customer, sick_runs[-1], flush=True)
    ok = [r for r in sick_runs if r["repair_changes"] is not None]
    out[customer] = {
        "solve": {"status": base["status"], "seconds": base["seconds"], "gap_to_bound": base["objective"] - base["bound"]},
        "capacity": capacity(rules, people),
        "violations": len(rep["violations"]), "soft_requests_met": rep["soft_requests_met"],
        "hours_off_contract_total": rep["hours_off_contract_total"], "fairness": rep["fairness"],
        "sick_calls": {"runs": N_SICK, "repaired": len(ok),
                       "median_repair_changes": statistics.median(r["repair_changes"] for r in ok),
                       "median_fresh_changes": statistics.median(r["fresh_changes"] for r in ok if r["fresh_changes"] is not None),
                       "max_repair_seconds": max(r["repair_seconds"] for r in ok),
                       "repairs_with_violations": sum(bool(r["repair_violations"]) for r in ok),
                       "unrepairable_core_rules": sorted({c.split(" on ")[0].split(" (")[0] for r in sick_runs
                                                          if r["core"] for c in r["core"]})},
        "sick_runs": sick_runs}
summary = {c: {k: v for k, v in d.items() if k != "sick_runs"} for c, d in out.items()}
print(json.dumps(summary, indent=2))
(ROOT / "evals" / "ops_metrics.json").write_text(json.dumps(out, indent=2))
