# NOTES: RotaGuard (Module 21, FDE project 3)

An agentic rostering engine. **The LLM negotiates; a solver guarantees the schedule; independent code verifies it.** The plan and why it's built this way: [CASE_STUDY.md](CASE_STUDY.md) (written in session 4).

| Session | Scope | Status |
|---|---|---|
| 1 | Engine, no LLM: model, 2 customers, CP-SAT solver, verifier, repair, conflict core, tests | ✅ done 2026-11-28 |
| 2 | Agents: request parser, clarify (HITL), explainer, LangGraph | next |
| 3 | Evals: LLM-only baseline vs RotaGuard, parser accuracy, ops metrics, held-out | |
| 4 | Product: API, console UI, Neon audit log, Vercel deploy, case study | |

## Run it (session 1, no API key needed)

```bash
uv sync
uv run python test_solver.py                                   # ~35s, all engine checks
uv run python solver.py customers/hospital                     # 25 nurses x 28 days
uv run python solver.py customers/darkstore                    # same engine, customer #2
uv run python solver.py customers/hospital --add customers/hospital/scenario_xmas_leave.jsonl   # impossible -> why
uv run python solver.py customers/hospital --sick n01 2026-12-15 2026-12-17                     # repair
```

## The ideas, in beginner terms

- **A solver, not an LLM, builds the rota.** You *describe* the rules (every shift needs ≥1 senior, 11h rest, ≤48h a week) and CP-SAT *searches* for a rota that satisfies all of them while breaking as few wishes as possible. Rostering is NP-hard, which is exactly the kind of job LLMs fake and solvers do properly.
- **Hard vs soft.** Hard = law, safety and approved leave: never broken. Soft = wishes ("I prefer mornings"): each costs penalty points when broken (`weights` in `model.py`), and the solver minimises the total.
- **Don't trust the solver either.** `verify.py` re-checks every rule using *different* logic (rest from absolute clock times, not the solver's shift-pair table). If I mis-model a rule in `solver.py`, the verifier disagrees.
- **"Why is it impossible?"** Each hard rule gets an on/off switch (an *assumption literal*). When there's no solution, CP-SAT reports which switches clash. Then I remove them one at a time and keep each removal that stays impossible, so every rule left is genuinely needed. That list is what the LLM will explain to the manager in session 2.
- **Repair, not re-plan.** When someone calls in sick, past days are frozen and every change costs 50 points, so the solver moves as few people as possible.
- **One engine, many customers.** Nothing in the code knows about nurses. The dark store is just another folder with `rules.yaml`, `people.csv` and `requests.jsonl`.

## Verified (real output, 2026-11-28)

```
hospital  : OPTIMAL in 6.5s, verify 0 violations, soft requests 22/24
            unmet: h15 (Meera prefers nights; fairness capped her), h26 (Lakshmi asked
            for a night but isn't eligible for nights: unmeetable by design)
xmas      : INFEASIBLE in 0.2s; minimal core (1.5s) = 7 seniors' approved leave
            + "skill: N on Fri 25 Dec needs 1 senior"   (the only other senior can't do nights)
sick n01  : repair OPTIMAL in 0.4s, 4 assignments changed vs 406 for a full re-solve,
            verify 0; it cost one soft request (h13: Nisha gets a weekday)
darkstore : FEASIBLE at the 20s limit (objective 481, proven bound 478 = within 0.6%),
            verify 0 violations, soft requests 9/9
test_solver.py: all engine checks passed (33s)
```

## Gotchas hit

- My own test was wrong first time: a seeded 5-day row for a 7-day rota. The verifier correctly flagged it as malformed *before* checking runs, so the run check never fired. Suspect the test first.
- `SufficientAssumptionsForInfeasibility()` needs `num_workers = 1`, and it returns a *sufficient* set, not a minimal one. The deletion loop is what makes it minimal.
- The dark store doesn't prove optimality in 20s (hospital does in 6.5s). Weekend peaks plus part-timers make it a harder search. 0.6% from the bound is fine for a rota; more seconds only shave penalty points.

## Not verified yet

- No LLM in the loop yet: requests in `requests.jsonl` carry *hand-written* gold constraints. Session 2's parser must reproduce them from the message text alone.
- Fairness is "minimise the busiest person's nights/weekends", not normalised for part-timers.
