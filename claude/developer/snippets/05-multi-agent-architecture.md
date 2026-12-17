# 05-multi-agent-architecture — code snippets

## 1. Why more than one agent?

```
            ┌──────────── Orchestrator ────────────┐
            │ holds the goal, plans, delegates,     │
            │ checks results, writes the answer     │
            └─────┬─────────────┬─────────────┬────┘
                  ▼             ▼             ▼
             Worker         Worker        Checker (read-only)
          returns SUMMARY returns SUMMARY  returns verdict
```

```markdown
---
name: code-reviewer
description: Reviews diffs for bugs and security issues. Use after code changes.
tools: Read, Grep, Glob
model: sonnet
---
You are a senior reviewer. Report findings as a numbered list with file:line.
```

## 4. The project: Research Brief Crew

```
A · MODEL DECIDES (crew_sdk.py)               B · CODE DECIDES (crew_graph.py)

          Orchestrator (Haiku)                 START → plan
       "here is my team + the goal"                     │ Send × N  (parallel)
        │      │       │        │                       ▼
        ▼      ▼       ▼        ▼                    research ×N
   researcher  …  fact-checker  writer                  │ (fan-in: waits for all)
   (it picks how many, which, what order)               ▼
                                                    fact_check
                                                        │ route_after_check()  ← Python
                                              >50% bad &│& no retry yet?
                                                 yes ▼          ▼ no
                                                   replan ─Send→ research   write → END
```

```bash
cd research-crew
cp .env.example .env            # paste your ANTHROPIC_API_KEY
uv sync

uv run streamlit run app.py                         # the playground UI (recommended)
uv run python crew_sdk.py   "Is uv faster than pip?"  # A in the terminal
uv run python crew_graph.py "Is uv faster than pip?"  # B in the terminal
uv run python crew_graph.py --selftest                # tests the routing logic, no API call, free
```

