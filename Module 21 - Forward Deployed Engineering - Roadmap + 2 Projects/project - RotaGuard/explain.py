"""Explainer agent: turns solver facts into plain language. Never invents options.

Options come from code (one per rule in the conflict core), so every choice the
manager sees is something the engine can actually execute. Code also ranks them
by disruption and picks the recommendation; the LLM only explains. (First version
let the LLM recommend: it chose cancelling a 7-day holiday over a 1-day one.)
"""
import re
from typing import Literal

from pydantic import BaseModel

import gateway
from model import DayOff, Person, Request, Rules, day_off_days
from verify import satisfied


class Option(BaseModel):
    id: str
    label: str
    action: Literal["soften", "relax"]   # soften = request becomes a wish; relax = manager accepts breaking a rule
    target: str                          # request id (soften) or rule name (relax)
    cost: int                            # disruption: leave days given up, or RELAX_COST for agency cover

# ponytail: one agency/bank shift ~ asking 3 people-days of approved leave back. A customer
# knob: a ward where agency is a last resort sets it higher (CASE_STUDY.md).
RELAX_COST = 3


def options_for(core: list[str], requests: list[Request], rules: Rules) -> list[Option]:
    """One executable option per non-legal rule in the core, cheapest first."""
    leave_days = {r.id: sum(len(day_off_days(c, rules)) for c in r.constraints if isinstance(c, DayOff) and c.hard)
                  for r in requests}
    out = []
    for i, rule in enumerate(core, 1):
        m = re.match(r'leave: (.+?) \((\w+):', rule)
        if m:
            days = leave_days.get(m.group(2), 1)
            out.append(Option(id=f"o{i}", action="soften", target=m.group(2), cost=days,
                              label=f"Ask {m.group(1)} to give back {days} day(s) of approved leave (it becomes a wish)"))
        elif rule.startswith(("skill:", "coverage:")):
            out.append(Option(id=f"o{i}", action="relax", target=rule, cost=RELAX_COST,
                              label=f"Book bank/agency cover for: {rule.split(': ', 1)[1]}"))
        # rest / hours / runs are law: never offered as options
    return sorted(out, key=lambda o: o.cost)


class Explanation(BaseModel):
    summary: str              # 2-3 sentences for the manager
    reason: str               # why the code-picked option is the least disruptive
    recommended: str = ""     # set by code, never by the model


EXPLAIN = """You are helping the manager of "{ward}" fix a rota that cannot be built.
The scheduling solver proved that these rules cannot all hold at the same time:
{core}

The options, cheapest first (cost = days of approved leave given up; agency cover counts as {relax}):
{options}

The system recommends: {rec}

Return json with exactly these fields:
- "summary": 2-3 plain sentences explaining why the rota is impossible, naming the people and dates involved
- "reason": one sentence explaining why the recommended option is the least disruptive, using the costs above
Use only the facts above. Legal limits (rest, weekly hours, runs of days) cannot be broken."""


def explain(core: list[str], options: list[Option], rules: Rules) -> Explanation:
    if not options:
        return Explanation(summary="The clash involves only legal limits, so a manager must change staffing.",
                           recommended="", reason="No safe automatic option exists.")
    rec = options[0]
    e = gateway.structured(Explanation, EXPLAIN.format(
        ward=rules.name, core="\n".join(f"- {c}" for c in core), relax=RELAX_COST, rec=f"{rec.id}: {rec.label}",
        options="\n".join(f"- {o.id} (cost {o.cost}): {o.label}" for o in options)), temperature=0).value
    e.recommended = rec.id
    return e


WHY = """Answer a staff member's question about their rota for "{ward}" using ONLY these facts.
If the facts don't answer it, say so. 3 sentences max, friendly, no promises of changes.

Facts:
- Person: {name}; shifts they may work: {eligible}; contract {contract}h/week
- Their rota: {row}
- Totals: {totals}
- Their requests: {reqs}
- Rules: {rules_summary}
- {fair} shifts that must be filled this period: {need}; staff eligible for {fair}: {eligible_n} (average {avg:.1f} each)
- Highest number of {fair} shifts anyone has: {fair_max}

Question: <<<{question}>>>"""


def why(question: str, person: Person, rules: Rules, people: list[Person], rota: dict, requests: list[Request]) -> str:
    row = rota[person.id]
    days = ", ".join(f"{rules.date(d):%d %b} {s}" for d, s in enumerate(row) if s)
    totals = {s: row.count(s) for s in rules.shifts}
    mine = [f'"{r.message}" -> {"met" if all(satisfied(c, rules, rota) for c in r.constraints) else "not met"}'
            for r in requests if r.person == person.id and r.constraints]
    fair = rules.fair_shifts[0] if rules.fair_shifts else next(iter(rules.shifts))
    fair_max = max(rota[p.id].count(fair) for p in people)
    need = sum(rules.cover(d, fair).min for d in range(rules.days)) if fair in rules.shifts else 0
    eligible_n = sum(fair in p.shifts for p in people) or 1
    summary = (f"every shift needs {rules.coverage} staff with skill mix {rules.skill_min}; at least "
               f"{rules.min_rest_hours}h rest; max {rules.max_hours_per_week}h/week; max {rules.max_consecutive_days} days in a row; "
               f"the solver spreads {', '.join(rules.fair_shifts)} as evenly as it can")
    return gateway.chat(WHY.format(ward=rules.name, name=person.name, eligible=",".join(person.shifts),
                                   contract=person.contract_hours, row=days, totals=totals, reqs="; ".join(mine) or "none",
                                   rules_summary=summary, fair=fair, fair_max=fair_max, need=need,
                                   eligible_n=eligible_n, avg=need / eligible_n, question=question),
                        temperature=0).value
