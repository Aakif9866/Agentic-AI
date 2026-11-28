# NOTES: RotaGuard (Module 21, FDE project 3)

An agentic rostering engine. **The LLM negotiates; a solver guarantees the schedule; independent code verifies it.** The full FDE write-up, [CASE_STUDY.md](CASE_STUDY.md), arrives in session 4.

| Session | Scope | Status |
|---|---|---|
| 1 | Engine, no LLM: model, 2 customers, CP-SAT solver, verifier, repair, conflict core, tests | ✅ 2026-11-28 |
| 2 | Agents: parser + validator, clarify (HITL), explainer, `why`, LangGraph, parser eval | ✅ 2026-11-28 |
| 3 | Evals: LLM-only baseline vs RotaGuard, held-out parser set, ops metrics | 🟡 paused 2026-11-28: held-out + ops done, **LLM baseline not yet run** |
| 4 | Product: API, console UI, Neon audit log, Vercel deploy, case study | |

## Run it

```bash
uv sync
uv run python test_solver.py                                   # engine, no key, ~35s
env -u GROQ_API_KEY -u DEEPSEEK_API_KEY uv run python test_agents.py   # agents with LLM stubbed, no key, ~9s
uv run python solver.py customers/hospital                     # engine only
uv run python solver.py customers/hospital --sick n01 2026-12-15 2026-12-17

# with the LLM (DeepSeek first: Groq's free tier is ~8k tokens/minute)
GATEWAY_ORDER=deepseek,groq uv run python graph.py customers/hospital --add customers/hospital/scenario_xmas_leave.jsonl
GATEWAY_ORDER=deepseek,groq uv run python evals/run_parser_eval.py
```

## How it fits together

```
WhatsApp-style messages ─► parser.py  (LLM proposes constraints, json via Module 17 gateway)
                       ─► validate()  (CODE decides: auto-apply, or put it in front of the manager)
                       ─► clarify     [interrupt: manager approves leave / drops unclear items]
                       ─► solver.py   (CP-SAT) ─ feasible ─► published rota + verify report
                                        └ infeasible ─► conflict core ─► options (CODE, ranked by disruption)
                                                        ─► explain.py (LLM writes the why)
                                                        ─► decide [interrupt: manager picks] ─► solve again (max 3)
"why am I on so many nights?" ─► explain.why()  (LLM, only from facts code computed)
```

## The ideas, in beginner terms

- **A solver, not an LLM, builds the rota.** You describe the rules; CP-SAT searches for a rota that obeys all of them while breaking as few wishes as possible. Rostering is NP-hard, which LLMs fake and solvers do properly.
- **Hard vs soft.** Hard = law, safety, approved leave: never broken. Soft = wishes, each costing penalty points (`weights` in `model.py`).
- **Don't trust the solver either.** `verify.py` re-checks every rule with *different* logic.
- **"Why is it impossible?"** Each hard rule gets an on/off switch (an assumption literal). CP-SAT reports which switches clash; removing them one at a time and keeping each removal that stays impossible leaves the minimal set.
- **Repair, not re-plan.** After a sick call, the past is frozen and each change costs 50 points.
- **The LLM proposes, code disposes.** The parser *suggests* constraints; `validate()` enforces what no message can talk around: you can only set rules for yourself, "approved leave" needs the manager's click, and every person, date and shift must exist.
- **Options are code, words are LLM.** When a rota is impossible, the choices come from the clash list and are ranked by cost (days of leave given back; agency cover = 3). The LLM only explains. It can't offer an option the engine can't execute.

## Verified (real output, 2026-11-28)

```
engine     hospital OPTIMAL 3.3s, 0 violations, 23/24 soft requests (h26 unmeetable: Lakshmi can't do nights)
           darkstore OPTIMAL 10.4s, 0 violations, 9/9
           xmas scenario: minimal 8-rule core; sick-call repair 4 changes vs 406 for a full re-solve

parser eval (DeepSeek deepseek-flash, gold labels hand-written; this is the TUNING set)
                 exact   precision recall  over-asked under-asked hard-wrong invented-people
  round 1 (45)   35/45   0.882     0.769   7          0           0          0
  round 2 (51)*  45/51   0.951     0.867   4          0           0          0
  * round 2 adds the 6 scenario messages and scores routing (any non-ok label = "send to manager")

graph demo (hospital + xmas scenario, scripted manager)
  clarify: 10 leave claims confirmed, unclear items dropped
  INFEASIBLE -> core -> explainer -> recommends "Arjun gives back 1 day" (cost 1 vs agency 3 vs Priya's 7)
  -> next bottleneck (D/E/N need seniors) -> second decision -> published, verify 0 violations, 20/24 wishes

test_solver.py: all engine checks passed   test_agents.py: all agent checks passed (no keys at all)
```

## Session 3 so far (2026-11-28)

**Held-out parser set** (`customers/*/holdout.jsonl`, 25 messages written after tuning, run ONCE, DeepSeek):
```
exact 22/25   precision 0.857  recall 0.857   over-asked 0   under-asked 0   hard-flag wrong 0   invented people 0
misses all read too broadly, none unsafe:
  q06 "physio at 4pm"            -> blocked E and N (only E touches 16:00)
  q07 "work Christmas Eve day"   -> prefer D every day (lost the date; should be assign 24 Dec D)
  q13 "avoid nights the week after" -> avoid nights all month
traps handled: "give Neha all my night shifts" (rule for someone else) and a per-person limit the
engine can't express were both sent to the manager.
```

**Ops metrics** (`evals/ops_metrics.py` -> `ops_metrics.json`, 10 seeded sick calls per customer, no LLM):
```
hospital : base OPTIMAL 3.1s, 0 violations, 23/24 wishes; sick calls repaired 10/10,
           median 2 shifts moved (full re-solve: 423), max 0.3s, 0 violations
darkstore: base FEASIBLE 20s (gap 3), 0 violations, 9/9; sick calls repaired only 4/10
```
**FDE finding: the dark store is structurally short of leads.** Each day needs a lead on all 3 shifts (21 lead-shifts/week) from 4 leads capped at 6 days in a row. When a lead is sick, the other three would exceed 6 days in a row. Conflict core of a failed repair (p02 sick 12 Dec): `sick leave + runs: at most 6 days in a row + skill: M/A/P on Sat 12 & Sun 13 need 1 lead`. A full re-solve "succeeds" only by rewriting days that already happened. **Recommendation to the customer: a 5th lead or a trained deputy.** Five of the six unrepairable sick calls were leads (the sixth was a 3-day absence even a full re-solve couldn't fix).

**To finish session 3:**
1. Run `uv run python evals/llm_baseline.py` (4 models x 2 customers, rules + already-parsed requests in, rota out, scored by `verify.py`). The first attempt crashed **my verifier** on an LLM row shorter than 28 days; fixed (malformed rows now count as violations / unmet) plus a regression check in `test_solver.py`. The rerun was stopped before the first model returned (the reasoning model is slow), so **there are no baseline numbers yet**.
2. Re-run `evals/ops_metrics.py`: it now also records each failed repair's conflict core and a per-skill capacity table. The committed JSON is from the run before that change.

## Gotchas hit

- **Model names rot, again.** The Module 17 gateway's `deepseek:deepseek-chat` is gone; DeepSeek's `/models` lists only `deepseek-flash` and `deepseek-v4-pro`. The copy here uses `deepseek-flash` with thinking disabled. **Module 17's own gateway still has the dead name.**
- **The first explainer let the LLM recommend, and it chose badly.** It suggested cancelling a 7-day holiday "because it only disturbs one person" over a 1-day leave. Ranking moved into code (`Option.cost`); the LLM now only explains the code's pick.
- **The parser over-asked.** Round 1 sent 7 clear messages ("dentist on the 16th morning", "HR approved Christmas Day leave") to the manager. General reading rules (natural reading first, named holidays, firm vs soft wording, clock times touch shifts) cut it to 4. The remaining 4 are defensible caution (blocking 20 weekdays for "only weekends"). Stopped tuning there to avoid overfitting the tuning set.
- **Same input, different output.** Six identical "HR approved Christmas Day leave" messages: one came back "ambiguous" in two separate runs, even at temperature 0. Never assume determinism; the eval has to count it.
- **My metric was wrong, not the rota.** "Prefers nights" counted as met only if more than half of someone's shifts were nights, so Meera (most nights on the ward) showed as unmet. Now it's "at least the average among people who work that shift". This raised hospital from 22/24 to 23/24 with the **same** rota.

## Not verified yet

- The LLM-only baseline (the headline before/after) has not produced numbers yet.
- Groq as parser: all runs used DeepSeek. Groq is configured as fallback but untested here.
- The "why" answer is grounded but shallow ("I can't say more than that from the facts available"). It refuses to invent, but it doesn't yet explain per-day coverage pressure.
- State lives in `InMemorySaver`; a restart loses an in-progress thread (Postgres in session 4).
