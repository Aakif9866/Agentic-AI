# 14 — Ep 10: Opus vs Sonnet vs Haiku, Thinking & Effort

Type: **build** · Package: `anthropic` · Run: `uv run python 14-ep10-models-thinking-effort/starter.py`

## Goal
Measure (not guess) how model choice, thinking and effort change quality, latency and cost on the same tasks.

## Concepts
| Model | ID | Input / Output $ per 1M | Context | Notes |
|---|---|---|---|---|
| Fable 5.2 | `claude-fable-5-2` | 8 / 40 | 1M | most capable; thinking always on |
| Opus 5.5 | `claude-opus-5-5` | 4 / 20 | 1M | default; thinking can't be disabled; effort default `medium` |
| Sonnet 5.5 | `claude-sonnet-5-5` | 2 / 10 | 1M | speed + capability; effort default `high` |
| Haiku 5.5 | `claude-haiku-5-5` | 0.10 / 0.50 | 1M | cheapest; subagents, classification |
(Prices Nov 2026 — check the pricing page.)

- **Adaptive thinking:** `thinking={"type": "adaptive"}` — the model decides when/how much to think.
  The old `{"type": "enabled", "budget_tokens": N}` is removed on current models (400).
- **Thinking display:** default `"omitted"` (thinking blocks arrive empty); `{"type": "adaptive", "display": "summarized"}`
  to read summaries. Thinking is billed as output tokens either way.
- **Effort:** `output_config={"effort": "low" | "medium" | "high" | "xhigh" | "max"}`. Main dial for
  thinking depth + token spend. Coding/agentic → `high`/`xhigh`; chat/classification → `low`.
- **No `temperature`/`top_p`** on current models (400) — control behaviour via prompt + effort.
- **Choosing:** judge **cost per completed task**. Try "best model at lower effort" before a multi-model cascade
  (caches are per-model). Use cheap models for subagents/bulk.
- `max_tokens`: don't lowball (truncation); use streaming for big outputs.
- Models API: `client.models.retrieve(id)` → `max_input_tokens`, `max_tokens`, `capabilities`.

## Build steps
- [ ] 1. Run the starter's benchmark: 3 tasks × 3 models, record latency, tokens, cost, answer.
- [ ] 2. Add effort sweep (`low`/`medium`/`high`) on Opus for the hardest task.
- [ ] 3. Show summarized thinking for one run and read it.
- [ ] 4. Fill in the results table below and pick a model+effort per task type.

| Task | Model | Effort | Latency s | In tok | Out tok | $ | Correct? |
|---|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |  |

## Exercises
1. Use `client.models.list()` to print every model's context window.
2. Router: Haiku classifies difficulty → send hard ones to Opus. Compare to Opus@low for everything.

## Exam check
- What replaced `budget_tokens`?
- Where does `effort` go in the request?
- Which model for a high-volume classification subagent?

## My notes
