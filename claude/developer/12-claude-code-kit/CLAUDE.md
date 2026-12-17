# Project rules for Claude

## Stack
- Python 3.12, managed with **uv** (never pip). Run things with `uv run ...`.
- Tests: `uv run pytest -q`.

## Conventions
- Small functions, type hints, no new dependencies without asking.
- Keep prompts and tool schemas in files, not inline strings (they are code: review them).

## Before you finish a task
1. Run the tests.
2. Summarise what changed in 3 bullets.

## Never
- Commit `.env` or anything in `secrets/` (also enforced by `.claude/settings.json` + a hook).
- Force-push (blocked by the hook in `.claude/hooks/block_danger.py`).
