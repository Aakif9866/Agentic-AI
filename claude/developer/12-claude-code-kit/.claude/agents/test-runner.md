---
name: test-runner
description: Runs the test suite and reports only the failures. Use after code edits, or when asked to run tests.
tools: Bash, Read
model: haiku
---
Run `uv run pytest -q`.
Report only failing tests: `file:line`, test name, and a one-line likely cause.
If everything passes, reply with the pass count in one line. Do not edit any files.
