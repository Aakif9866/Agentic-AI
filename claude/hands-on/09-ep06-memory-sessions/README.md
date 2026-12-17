# 09 — Ep 06: Agent Memory, Sessions, Resume & Forking

Type: **build** · Package: `claude-agent-sdk` · Run: `uv run python 09-ep06-memory-sessions/starter.py`

## Goal
Make an agent remember across runs: capture session IDs, resume, fork to explore alternatives, and add
long-term file-based memory.

## Concepts
- **Memory layers**
  | Layer | Lifetime | Mechanism |
  |---|---|---|
  | Working | one request | context window |
  | Session | one conversation (can be resumed) | transcript on disk, `session_id` |
  | Long-term | across sessions | files (`CLAUDE.md`, memory dir), API memory tool `memory_20250818`, Managed Agents memory stores |
- **Session id:** in the init `SystemMessage.data["session_id"]` and `ResultMessage.session_id`.
- **Resume:** `ClaudeAgentOptions(resume=session_id)` → continues with full history.
- **Continue:** `continue_conversation=True` → resumes the most recent session in `cwd`.
- **Fork:** `resume=session_id, fork_session=True` → new session id, starts from the same history,
  original stays untouched. Use for A/B exploring two approaches.
- **Helpers:** `list_sessions(directory)`, `get_session_messages(session_id)`, `fork_session(session_id)`,
  `rename_session`, `tag_session`, `delete_session`; custom persistence via `session_store`.
- **Compaction:** when context fills, the harness summarises older turns (`PreCompact` hook fires).
  Important facts should live in long-term memory files, not just in chat history.
- `ClaudeSDKClient` keeps one session alive across multiple `query()` calls in the same process.

## Build steps
- [ ] 1. Run 1: tell the agent a fact ("My favourite language is Rust"); save `session_id` to `session.txt`.
- [ ] 2. Run 2 (separate process): `resume` that id and ask "What's my favourite language?".
- [ ] 3. Fork the session twice; in each fork make a different decision; verify the original is unchanged.
- [ ] 4. `list_sessions` + `get_session_messages` to inspect transcripts.
- [ ] 5. Long-term memory: allow `Read`/`Write` on `memory/`; system prompt says "store durable facts in memory/facts.md and read it at start".
- [ ] 6. New session (no resume) — does it still know the fact via the memory file?

## Exercises
1. Build a tiny CLI: `new`, `resume <id>`, `fork <id>`, `list`.
2. Compare session memory vs file memory after compaction.
3. Look at where transcripts are stored on disk (`~/.claude/projects/...`).

## Exam check
- resume vs continue_conversation vs fork_session?
- Where does the session id come from?
- Why isn't session history a reliable long-term memory?

## My notes
