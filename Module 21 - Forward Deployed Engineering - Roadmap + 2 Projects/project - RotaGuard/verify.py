"""Independent checker. Re-derives every hard rule from scratch.

Deliberately shares NO logic with solver.py (rest is checked from absolute clock
times, not the solver's shift-pair table), so a bug in the solver's model can't
hide here. It also scores any rota, including one an LLM wrote (evals).

Rota format everywhere: {person_id: [shift_code or None, ...one per day]}
"""
from model import AvoidPairing, Assign, DayOff, Person, PreferShift, Request, Rules


def _matches(c: DayOff, rules: Rules, d: int) -> bool:
    day = rules.date(d)
    return day in c.dates or day.strftime("%a").lower() in c.weekdays


def violations(rules: Rules, people: list[Person], rota: dict, requests: list[Request] = ()) -> list[str]:
    P = {p.id: p for p in people}
    out = []
    for pid, row in rota.items():
        if pid not in P:
            out.append(f"unknown person {pid} on rota")
            continue
        if len(row) != rules.days:
            out.append(f"{P[pid].name}: row has {len(row)} days, expected {rules.days}")
    rota = {pid: row for pid, row in rota.items() if pid in P and len(row) == rules.days}

    for pid, row in rota.items():
        p = P[pid]
        for d, s in enumerate(row):
            if s is not None and s not in rules.shifts:
                out.append(f"{p.name}: unknown shift '{s}' on {rules.date(d)}")
            elif s is not None and s not in p.shifts:
                out.append(f"{p.name}: not allowed to work {s} ({rules.date(d)})")

    # coverage and skill mix, per day and shift
    for d in range(rules.days):
        for s in rules.shifts:
            on = [P[pid] for pid, row in rota.items() if row[d] == s]
            cov = rules.cover(d, s)
            if len(on) < cov.min or (cov.max is not None and len(on) > cov.max):
                out.append(f"coverage: {s} on {rules.date(d)} has {len(on)}, needs {cov.min}-{cov.max}")
            for skill, n in rules.skill_min.get(s, {}).items():
                have = sum(skill in p.skills for p in on)
                if have < n:
                    out.append(f"skill: {s} on {rules.date(d)} has {have} {skill}, needs {n}")

    for pid, row in rota.items():
        p = P[pid]
        # rest: absolute start/end hours of every assignment, in time order
        spans = sorted((d * 24 + rules.shifts[s].start, d * 24 + rules.shifts[s].start + rules.shifts[s].hours)
                       for d, s in enumerate(row) if s in rules.shifts)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            if start - end < rules.min_rest_hours:
                out.append(f"rest: {p.name} has {start - end}h rest before day {start // 24 + 1}")
        # weekly hours, per 7-day block
        cap = p.max_hours or rules.max_hours_per_week
        for w in range(0, rules.days, 7):
            h = sum(rules.shifts[s].hours for s in row[w:w + 7] if s in rules.shifts)
            if h > cap:
                out.append(f"hours: {p.name} works {h}h in week {w // 7 + 1}, cap {cap}h")
        # runs of consecutive working days / same shift
        run, same, prev = 0, 0, None
        for d, s in enumerate(row):
            run = run + 1 if s else 0
            same = same + 1 if s and s == prev else (1 if s else 0)
            prev = s
            if run == rules.max_consecutive_days + 1:
                out.append(f"consecutive: {p.name} works {run}+ days in a row ending {rules.date(d)}")
            if s in rules.max_consecutive and same == rules.max_consecutive[s] + 1:
                out.append(f"consecutive: {p.name} works {same}+ {s} shifts in a row ending {rules.date(d)}")

    # approved leave (hard requests)
    for r in requests:
        for c in r.constraints:
            if isinstance(c, DayOff) and c.hard and c.person in rota:
                for d, s in enumerate(rota[c.person]):
                    if s and _matches(c, rules, d) and (not c.shifts or s in c.shifts):
                        out.append(f"leave: {P[c.person].name} rostered {s} on {rules.date(d)} despite request {r.id}")
    return out


def satisfied(c, rules: Rules, rota: dict) -> bool:
    row = rota.get(c.person)
    if row is None or len(row) != rules.days:  # malformed rows (e.g. an LLM-written rota) count as unmet
        return False
    if isinstance(c, DayOff):
        return not any(s and _matches(c, rules, d) and (not c.shifts or s in c.shifts) for d, s in enumerate(row))
    if isinstance(c, PreferShift):
        n = row.count(c.shift)
        if c.avoid:
            return n == 0
        # "prefers X" = at least as much X as the average person who works X
        # (was ">= half my shifts", which marked "happy to do extra nights" unmet on the ward's top night-worker)
        others = [r.count(c.shift) for r in rota.values() if c.shift in r]
        return n > 0 and n * len(others) >= sum(others)
    if isinstance(c, AvoidPairing):
        other = rota.get(c.other, [None] * len(row))
        return not any(a and a == b and (not c.shifts or a in c.shifts) for a, b in zip(row, other))
    if isinstance(c, Assign):
        d = rules.day_index(c.date)
        return d is not None and row[d] == c.shift
    return False


def report(rules: Rules, people: list[Person], rota: dict, requests: list[Request]) -> dict:
    """Violations + how well the people's wishes and fairness were served."""
    soft = [(r, c) for r in requests if r.status == "ok" for c in r.constraints if not getattr(c, "hard", False)]
    unmet = [f"{r.id} ({c.type}, {c.person})" for r, c in soft if not satisfied(c, rules, rota)]
    hours = {p.id: sum(rules.shifts[s].hours for s in rota.get(p.id, []) if s) for p in people}
    target = {p.id: round(p.contract_hours * rules.days / 7) for p in people}
    fair = {}
    for f in rules.fair_shifts:
        counts = [sum(1 for d, s in enumerate(rota.get(p.id, [])) if s and
                      (rules.weekday(d) in ("sat", "sun") if f == "weekend" else s == f))
                  for p in people if f == "weekend" or f in p.shifts]
        fair[f] = {"min": min(counts), "max": max(counts)}
    return {
        "violations": violations(rules, people, rota, requests),
        "soft_requests_met": f"{len(soft) - len(unmet)}/{len(soft)}",
        "unmet": unmet,
        "hours_off_contract_total": sum(abs(hours[i] - target[i]) for i in hours),
        "fairness": fair,
    }
