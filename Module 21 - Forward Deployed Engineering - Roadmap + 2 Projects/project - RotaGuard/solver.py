"""The rostering engine: OR-Tools CP-SAT.

Hard rules (coverage, skill mix, rest, weekly hours, runs, approved leave) are
constraints the solver can't break. Requests are weighted penalties it trades
off. The LLM never builds the rota; it only feeds this (session 2).

    uv run python solver.py customers/hospital
    uv run python solver.py customers/hospital --add customers/hospital/scenario_xmas_leave.jsonl
    uv run python solver.py customers/hospital --sick n09 2026-12-15 2026-12-17
"""
import argparse
import time
from dataclasses import dataclass, field
from datetime import date

from ortools.sat.python import cp_model

from model import AvoidPairing, Assign, DayOff, PreferShift, Request, Rules, day_off_days, load_customer, load_requests
from verify import report


@dataclass
class Built:
    model: cp_model.CpModel
    x: dict                                     # (person, day, shift) -> BoolVar
    groups: dict = field(default_factory=dict)  # human-readable rule name -> enforcement literal


def rest_pairs(rules: Rules) -> list[tuple[str, str]]:
    """(s, t): working s on day d then t on day d+1 leaves less than min_rest_hours."""
    return [(s, t) for s, a in rules.shifts.items() for t, b in rules.shifts.items()
            if 24 + b.start - (a.start + a.hours) < rules.min_rest_hours]


def build(rules: Rules, people, requests: list[Request], *, prev: dict | None = None,
          freeze_before: int = 0, assume: bool = False, objective: bool = True, relax=()) -> Built:
    m = cp_model.CpModel()
    D, S = range(rules.days), list(rules.shifts)
    P = {p.id: p for p in people}
    x = {(p.id, d, s): m.NewBoolVar(f"{p.id}_{d}_{s}") for p in people for d in D for s in p.shifts if s in rules.shifts}
    b = Built(m, x)

    def hard(expr, name):
        if name in relax:  # the manager explicitly accepted breaking this rule (e.g. agency cover)
            return
        ct = m.Add(expr)
        if assume:  # each named rule gets a switch so we can ask "which rules clash?"
            if name not in b.groups:
                b.groups[name] = m.NewBoolVar(name)
            ct.OnlyEnforceIf(b.groups[name])

    def xs(pid, d, shifts=None):
        return [x[pid, d, s] for s in (shifts or S) if (pid, d, s) in x]

    for p in people:
        for d in D:
            m.Add(sum(xs(p.id, d)) <= 1)  # one shift a day: physics, not a rule

    for d in D:
        day = rules.date(d).strftime("%a %d %b")
        for s in S:
            on = [x[p.id, d, s] for p in people if (p.id, d, s) in x]
            cov = rules.cover(d, s)
            hard(sum(on) >= cov.min, f"coverage: {s} on {day} needs at least {cov.min}")
            if cov.max is not None:
                hard(sum(on) <= cov.max, f"coverage: {s} on {day} allows at most {cov.max}")
            for skill, n in rules.skill_min.get(s, {}).items():
                hard(sum(x[p.id, d, s] for p in people if skill in p.skills and (p.id, d, s) in x) >= n,
                     f"skill: {s} on {day} needs {n} {skill}")

    pairs = rest_pairs(rules)
    for p in people:
        cap = p.max_hours or rules.max_hours_per_week
        for d in D:
            for s, t in pairs:
                if d + 1 < rules.days and (p.id, d, s) in x and (p.id, d + 1, t) in x:
                    hard(x[p.id, d, s] + x[p.id, d + 1, t] <= 1, f"rest: at least {rules.min_rest_hours}h between shifts")
        for w in range(0, rules.days, 7):
            hard(sum(rules.shifts[s].hours * v for (pid, d, s), v in x.items() if pid == p.id and w <= d < w + 7) <= cap,
                 f"hours: {p.name} at most {cap}h/week")
        k = rules.max_consecutive_days
        for d in range(rules.days - k):
            hard(sum(v for dd in range(d, d + k + 1) for v in xs(p.id, dd)) <= k, f"runs: at most {k} days in a row")
        for s, k in rules.max_consecutive.items():
            for d in range(rules.days - k):
                hard(sum(v for dd in range(d, d + k + 1) for v in xs(p.id, dd, [s])) <= k, f"runs: at most {k} {s} shifts in a row")

    penalty = []
    w = rules.weights
    for r in requests:
        if r.status != "ok":
            continue
        for c in r.constraints:
            if c.person not in P:
                continue  # session 2's validator reports these; the engine just ignores them
            if isinstance(c, DayOff):
                hit = [v for d in day_off_days(c, rules) for v in xs(c.person, d, c.shifts or None)]
                if c.hard:
                    hard(sum(hit) == 0, f"leave: {P[c.person].name} ({r.id}: \"{r.message[:60]}\")")
                else:
                    penalty += [w.request * v for v in hit]
            elif isinstance(c, PreferShift):
                for d in D:
                    if (c.person, d, c.shift) in x:
                        v = x[c.person, d, c.shift]
                        penalty.append(w.prefer * v if c.avoid else w.prefer * (sum(xs(c.person, d)) - v))
            elif isinstance(c, AvoidPairing) and c.other in P:
                for d in D:
                    for s in c.shifts or S:
                        if (c.person, d, s) in x and (c.other, d, s) in x:
                            y = m.NewBoolVar("")
                            m.Add(y >= x[c.person, d, s] + x[c.other, d, s] - 1)
                            penalty.append(w.request * y)
            elif isinstance(c, Assign):
                d = rules.day_index(c.date)
                if d is not None and (c.person, d, c.shift) in x:
                    penalty.append(w.request * (1 - x[c.person, d, c.shift]))

    if prev:  # repair: past days are history; future changes cost w.change each
        for p in people:
            for d in D:
                was = prev.get(p.id, [None] * rules.days)[d]
                for s in S:
                    if (p.id, d, s) not in x:
                        continue
                    v = x[p.id, d, s]
                    if d < freeze_before:
                        m.Add(v == int(was == s))
                    else:
                        penalty.append(w.change * ((1 - v) if was == s else v))

    if objective:
        for p in people:
            hours = sum(rules.shifts[s].hours * v for (pid, _, s), v in x.items() if pid == p.id)
            dev = m.NewIntVar(0, 24 * rules.days, "")
            target = round(p.contract_hours * rules.days / 7)
            m.Add(dev >= hours - target)
            m.Add(dev >= target - hours)
            penalty.append(w.hours_dev * dev)
        for f in rules.fair_shifts:  # minimise the busiest person's load of nights / weekends
            top = m.NewIntVar(0, rules.days, "")
            for p in people:
                load = [v for (pid, d, s), v in x.items() if pid == p.id and
                        (rules.weekday(d) in ("sat", "sun") if f == "weekend" else s == f)]
                if load:
                    m.Add(top >= sum(load))
            penalty.append(w.fairness * top)
        penalty.append(w.overstaff * sum(x.values()))
        m.Minimize(sum(penalty))
    return b


def _rota(solver, b: Built, rules: Rules, people) -> dict:
    rota = {p.id: [None] * rules.days for p in people}
    for (pid, d, s), v in b.x.items():
        if solver.Value(v):
            rota[pid][d] = s
    return rota


def solve(rules: Rules, people, requests, *, time_limit: float = 20, prev=None, freeze_before=0, workers=8,
          relax=()) -> dict:
    t0 = time.time()
    b = build(rules, people, requests, prev=prev, freeze_before=freeze_before, relax=relax)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    st = solver.Solve(b.model)
    ok = st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    return {"status": solver.StatusName(st), "seconds": round(time.time() - t0, 1),
            "objective": solver.ObjectiveValue() if ok else None,
            "bound": solver.BestObjectiveBound() if ok else None,
            "rota": _rota(solver, b, rules, people) if ok else None}


def conflict_core(rules: Rules, people, requests, *, time_limit: float = 30, relax=(), prev=None,
                  freeze_before: int = 0) -> list[str] | None:
    """Smallest set of rules that can't all hold at once (None if feasible).

    CP-SAT gives a sufficient set of clashing assumptions; we then delete one at a
    time and keep each deletion that stays infeasible, so every rule left is needed.
    """
    b = build(rules, people, requests, assume=True, objective=False, relax=relax, prev=prev, freeze_before=freeze_before)
    name = {lit.Index(): n for n, lit in b.groups.items()}

    def infeasible(lits) -> tuple[bool, list]:
        b.model.ClearAssumptions()
        b.model.AddAssumptions(lits)
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = time_limit
        s.parameters.num_workers = 1  # needed for the assumption core
        st = s.Solve(b.model)
        if st != cp_model.INFEASIBLE:
            return False, []
        return True, list(s.SufficientAssumptionsForInfeasibility())

    bad, core = infeasible(list(b.groups.values()))
    if not bad:
        return None
    core = [b.groups[name[i]] for i in core]
    for lit in list(core):
        trial = [c for c in core if c is not lit]
        still, _ = infeasible(trial)
        if still:
            core = trial
    return sorted(name[c.Index()] for c in core)


def diff(rules: Rules, people, old: dict, new: dict) -> list[str]:
    names = {p.id: p.name for p in people}
    return [f"{rules.date(d):%a %d %b}  {names[pid]:<18} {old[pid][d] or '-'} -> {new[pid][d] or '-'}"
            for pid in old for d in range(rules.days) if old[pid][d] != new[pid][d]]


def grid(rules: Rules, people, rota: dict) -> str:
    head = " " * 18 + "".join(rules.weekday(d)[0].upper() for d in range(rules.days))
    rows = [f"{p.name[:17]:<18}" + "".join(s or "." for s in rota[p.id]) for p in people]
    return "\n".join([head, *rows])


def _print_report(rules, people, rota, requests):
    rep = report(rules, people, rota, requests)
    print(f"verify: {len(rep['violations'])} violations" + "".join(f"\n  ! {v}" for v in rep["violations"][:10]))
    print(f"soft requests met: {rep['soft_requests_met']}   unmet: {', '.join(rep['unmet']) or '-'}")
    print(f"hours off contract (total): {rep['hours_off_contract_total']}h   fairness: {rep['fairness']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("customer")
    ap.add_argument("--add", help="extra requests .jsonl (e.g. a scenario)")
    ap.add_argument("--sick", nargs=3, metavar=("PERSON", "FROM", "TO"), help="repair after a sick call")
    ap.add_argument("--time", type=float, default=20)
    a = ap.parse_args()

    rules, people, requests = load_customer(a.customer)
    if a.add:
        requests += load_requests(a.add)
    print(f"{rules.name}: {len(people)} people x {rules.days} days x {len(rules.shifts)} shifts, {len(requests)} requests")

    res = solve(rules, people, requests, time_limit=a.time)
    print(f"solve: {res['status']} in {res['seconds']}s  objective={res['objective']} bound={res['bound']}")
    if res["rota"] is None:
        t0 = time.time()
        core = conflict_core(rules, people, requests)
        print(f"\nINFEASIBLE. These {len(core)} rules can't all hold (found in {time.time() - t0:.1f}s):")
        print("\n".join(f"  - {c}" for c in core))
        raise SystemExit(1)
    print(grid(rules, people, res["rota"]))
    _print_report(rules, people, res["rota"], requests)

    if a.sick:
        pid, d0, d1 = a.sick
        days = [rules.date(d) for d in range(rules.days) if date.fromisoformat(d0) <= rules.date(d) <= date.fromisoformat(d1)]
        sick = Request(id="sick", person=pid, message=f"called in sick {d0}..{d1}",
                       constraints=[DayOff(person=pid, dates=days, hard=True)])
        start = rules.day_index(days[0])
        rep = solve(rules, people, requests + [sick], time_limit=a.time, prev=res["rota"], freeze_before=start)
        fresh = solve(rules, people, requests + [sick], time_limit=a.time)
        changes = diff(rules, people, res["rota"], rep["rota"])
        print(f"\nREPAIR after {pid} sick {d0}..{d1}: {rep['status']} in {rep['seconds']}s, "
              f"{len(changes)} assignments changed (a full re-solve changes "
              f"{len(diff(rules, people, res['rota'], fresh['rota']))})")
        print("\n".join(f"  {c}" for c in changes))
        _print_report(rules, people, rep["rota"], requests + [sick])
