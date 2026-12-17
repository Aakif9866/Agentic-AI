# Claude Certified Developer — Hands-On Course Workspace

Build-along workspace for the **"Claude Certified Developer – Full Course"** playlist by *Peace Of Code*
(16 videos). Goal: clear the **Claude Certified Developer** exam by building every agent/demo yourself.

- Playlist: https://www.youtube.com/playlist?list=PLYrYhzAmVyKU
- Workflow: **one video → one folder → watch, build, run, take notes, tick the box below.**
- Nothing in this repo has been executed yet. Every folder has a `README.md` (concepts, steps, exercises,
  exam questions) and, for hands-on episodes, a `starter.py` with `TODO`s for you to fill in while watching.

> Note on accuracy: per-folder notes are written from the video titles + the current Claude docs (Nov 2026).
> The instructor's code may differ in details. When it does, **the video's working code + official docs win** —
> write the difference into the "My notes" section of that folder.

---

## 0. One-time setup

```bash
# 1. Python env (already initialised with uv — deps are in pyproject.toml / uv.lock)
uv sync

# 2. API key
cp .env.example .env          # then paste your key into .env
#    or: `ant auth login` (Anthropic CLI) — SDKs pick up that profile automatically

# 3. Claude Code CLI (the Agent SDK drives it; recent claude-agent-sdk versions bundle it)
claude --version               # optional check

# 4. Run any lesson
uv run python 04-ep01-raw-messages-api/starter.py
```

Rules for this repo (also for Claude Code working here):
- Always `uv` — never `pip`. Add deps with `uv add <pkg>`, run with `uv run ...`.
- Secrets only in `.env` (git-ignored). Never hardcode keys.
- Default model: `claude-opus-5-5`. Cheap model for subagents/bulk: `claude-haiku-5-5`. Mid tier: `claude-sonnet-5-5`.
- Don't run lesson code on the user's behalf unless asked — the user executes lessons one by one.

Installed versions (at setup): `anthropic 2.14`, `claude-agent-sdk 0.2.189`, `mcp 2.3`, `pydantic 2.14`, `python-dotenv`.

---

## 1. Progress tracker

| # | Folder | Video | Type | Done |
|---|--------|-------|------|------|
| 01 | [01-cert-updates-dec7](01-cert-updates-dec7/) | Certification Updates Dec 7 – Developer Pro exam | Notes | [ ] |
| 02 | [02-new-certifications-confirmed](02-new-certifications-confirmed/) | New Claude Certifications: what's confirmed | Notes | [ ] |
| 03 | [03-sdk-vs-api-vs-managed](03-sdk-vs-api-vs-managed/) | Agent SDK vs API vs Managed Agents | Notes + compare | [ ] |
| 04 | [04-ep01-raw-messages-api](04-ep01-raw-messages-api/) | Ep 01 – First agent on the raw Messages API | Build | [ ] |
| 05 | [05-ep02-agent-sdk-basics](05-ep02-agent-sdk-basics/) | Ep 02 – Claude Agent SDK from zero | Build | [ ] |
| 06 | [06-ep03-custom-tools-mcp](06-ep03-custom-tools-mcp/) | Ep 03 – Custom tools & MCP | Build | [ ] |
| 07 | [07-ep04-hooks-guardrails](07-ep04-hooks-guardrails/) | Ep 04 – Hooks, guardrails & security | Build | [ ] |
| 08 | [08-ep05-subagents](08-ep05-subagents/) | Ep 05 – Subagents & multi-agent orchestration | Build | [ ] |
| 09 | [09-ep06-memory-sessions](09-ep06-memory-sessions/) | Ep 06 – Memory, sessions, resume & forking | Build | [ ] |
| 10 | [10-ep07-structured-output](10-ep07-structured-output/) | Ep 07 – Structured output handling | Build | [ ] |
| 11 | [11-ep08-agent-skills](11-ep08-agent-skills/) | Ep 08 – Agent Skills: build & chain two skills | Build | [ ] |
| 12 | [12-ep09-agents-and-mcp](12-ep09-agents-and-mcp/) | Ep 09 – How agents actually use MCP | Build | [ ] |
| 13 | [13-architect-vs-developer](13-architect-vs-developer/) | Certified Architect vs Developer | Notes | [ ] |
| 14 | [14-ep10-models-thinking-effort](14-ep10-models-thinking-effort/) | Ep 10 – Opus vs Sonnet vs Haiku, thinking & effort | Build | [ ] |
| 15 | [15-ep11-caching-costs-errors](15-ep11-caching-costs-errors/) | Ep 11 – Prompt caching, token costs, error handling | Build | [ ] |
| 16 | [16-ep12-managed-agents](16-ep12-managed-agents/) | Ep 12 – Claude Managed Agents | Build | [ ] |

Suggested order: 01 → 03 for context, then 04 → 16 in order (13 can be watched any time).

---

## 2. The big picture (read this before Ep 01)

Everything Claude does goes through **one endpoint**: `POST /v1/messages`. Tools, thinking, structured
output, caching are *parameters* of that endpoint, not separate APIs. On top of it there are four ways to
build an agent — the exam expects you to pick the right one:

| Approach | You write | Who runs the loop | Who hosts | Built-in tools | Pick when |
|---|---|---|---|---|---|
| **Messages API, manual loop** (Ep 01) | the `while stop_reason == "tool_use"` loop | you | you | none — you define all | full control, no beta deps |
| **Messages API, Tool Runner** | tool functions only (`@beta_tool`) | SDK helper | you | none | own hosting, no loop boilerplate |
| **Claude Agent SDK** (Ep 02–09) | prompt + `ClaudeAgentOptions` | SDK (= Claude Code harness) | you | Read/Write/Edit/Bash/Glob/Grep/WebSearch/WebFetch, MCP, subagents, hooks, sessions | batteries-included file/coding agent on your infra |
| **Managed Agents** (Ep 12) | agent config + session events | Anthropic | Anthropic (per-session sandbox) | bash, files, code exec, web, Skills, MCP | don't want to host a harness; long-running, versioned agents |

Mental model of an agent: **model + tools + loop + context management + guardrails.**
Each episode adds one layer.

---

## 3. Video-by-video guide

### 01 — Certification Updates (Dec 7): what changed, the Developer Pro exam
Notes-only. Capture: exam name/code (`ccdv-f` foundational vs new **Developer Pro**), domains + weightings,
format (questions, duration, passing score), price, prerequisites, recert window, what moved between exams.
Use the template in the folder. This sets your study priority for everything after.

### 02 — New Claude Certifications: what's actually confirmed
Notes-only. Capture the certification ladder (Developer / Architect / others), which are live vs announced,
official prep resources (Anthropic Academy / docs), and anything "rumoured" vs "confirmed".

### 03 — Agent SDK vs API vs Managed Agents
The decision framework in §2. Key exam framing — two independent questions:
1. **Who supplies the harness?** (loop + context management) — you / SDK / Anthropic
2. **Who supplies the deployment?** — you / Anthropic
Start simple: single call → workflow (code-controlled steps) → agent (model-controlled steps).
Only build an agent if the task is complex, valuable, viable for Claude, and errors are recoverable.

### 04 — Ep 01: Your first agent on the raw Messages API
Build an agent with zero frameworks so you understand what every SDK hides.
- `client.messages.create(model, max_tokens, system, messages, tools)`
- `messages` is the full conversation — the API is **stateless**; you resend history every turn.
- Response `content` is a list of blocks: `text`, `thinking`, `tool_use`. Always check `block.type`.
- `stop_reason`: `end_turn` | `tool_use` | `max_tokens` | `pause_turn` | `refusal` | `stop_sequence`.
- **The agent loop:** call → if `stop_reason == "tool_use"` run each `tool_use` block → append the assistant
  `response.content` as-is → append ONE user message containing ALL `tool_result` blocks
  (`tool_use_id` must match) → call again → until `end_turn`.
- Tool definition = `name` + `description` (the model reads this — write it well) + JSON Schema `input_schema`.
  `strict: true` + `additionalProperties: false` guarantees schema-valid inputs.
- Failed tool → still return a `tool_result` with `is_error: true`; never drop it.
- Parse tool input as JSON objects (`block.input`), never string-match.

### 05 — Ep 02: Claude Agent SDK from zero
The Agent SDK = Claude Code packaged as a library (`claude-agent-sdk`). You get the loop, built-in tools,
context management and permissions for free.
- `query(prompt=..., options=ClaudeAgentOptions(...))` → async iterator of messages
  (`SystemMessage` init → `AssistantMessage` → `UserMessage` (tool results) → … → `ResultMessage` with cost/usage).
- `ClaudeSDKClient` → interactive, multi-turn conversation in one session (`connect`, `query`, `receive_response`).
- Key options: `model`, `system_prompt`, `allowed_tools`, `disallowed_tools`, `permission_mode`
  (`default` / `acceptEdits` / `plan` / `bypassPermissions`), `cwd`, `max_turns`, `max_budget_usd`,
  `setting_sources` (load `CLAUDE.md`/settings from disk), `effort`, `thinking`.
- `allowed_tools` = auto-approved list. Least privilege: start read-only (`Read`, `Glob`, `Grep`).

### 06 — Ep 03: Custom tools & MCP
Give the SDK agent your own capabilities.
- In-process tools: `@tool(name, description, input_schema)` on an `async def` returning
  `{"content": [{"type": "text", "text": ...}]}`; bundle with `create_sdk_mcp_server(name, tools=[...])`;
  pass via `mcp_servers={"name": server}`.
- Tool naming inside the SDK: `mcp__<server>__<tool>` — must appear in `allowed_tools`.
- External MCP servers: stdio (`{"command": "...", "args": [...]}`) or HTTP/SSE (`{"type": "http", "url": ...}`).
- MCP = open protocol: **tools** (actions), **resources** (read-only data), **prompts** (templates).

### 07 — Ep 04: Hooks, guardrails & security
Deterministic control around a non-deterministic model.
- Hooks: `hooks={"PreToolUse": [HookMatcher(matcher="Bash", hooks=[fn])], "PostToolUse": [...], ...}`.
  Other events: `UserPromptSubmit`, `Stop`, `SubagentStart/Stop`, `PreCompact`, `Notification`, `SessionStart`.
- `PreToolUse` can **deny/allow/ask** and modify input:
  return `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}`.
- `can_use_tool` callback = programmatic permission prompt → `PermissionResultAllow` / `PermissionResultDeny`.
- Permission evaluation order: hooks → deny rules → permission mode → allow rules → `can_use_tool`.
- Security layers: least-privilege tools, `cwd` scoping, block dangerous commands (`rm -rf`, `curl | sh`),
  protect secrets (`.env`), `sandbox` settings, audit logging via PostToolUse, prompt-injection awareness
  (tool results are data, not instructions).

### 08 — Ep 05: Subagents & multi-agent orchestration
- Define specialists: `agents={"researcher": AgentDefinition(description=..., prompt=..., tools=[...], model="haiku")}`.
  The main agent delegates via the `Task`/`Agent` tool (it must be allowed).
- Why: **context isolation** (subagent reads 50 files, returns a summary), **parallelism**, **specialisation**,
  **cheaper models for grunt work**.
- Patterns: orchestrator–workers, pipeline (sequential), parallel fan-out + aggregate, evaluator–optimizer.
- Cost: multi-agent uses many more tokens — justify it.

### 09 — Ep 06: Agent memory, sessions, resume & forking
- Every SDK run has a `session_id` (in the init `SystemMessage` / `ResultMessage`).
- `resume=session_id` continues it with full history; `continue_conversation=True` = most recent session.
- `fork_session=True` + `resume=...` → branch: new session id, original untouched (try two approaches).
- Helpers: `list_sessions`, `get_session_messages`, `fork_session`, `delete_session`.
- Memory types: short-term (context window), session (transcript on disk), long-term (files like
  `CLAUDE.md`/memory dir, or the API memory tool `memory_20250818`). Compaction summarises when context fills.

### 10 — Ep 07: Structured output handling
- Messages API: `client.messages.parse(..., output_format=PydanticModel)` → `response.parsed_output`
  (validated). Raw form: `output_config={"format": {"type": "json_schema", "schema": {...}}}`.
- Strict tool use (`strict: true`) as an alternative way to get guaranteed JSON.
- Agent SDK: `ClaudeAgentOptions(output_format={"type": "json_schema", "schema": Model.model_json_schema()})`
  → `ResultMessage.structured_output`.
- Old tricks to know but not use: prefill (removed → 400 on current models), "respond only in JSON" prompts.
- Always still validate (Pydantic) and handle `stop_reason` (`max_tokens`, `refusal`).

### 11 — Ep 08: Claude Agent Skills — build & chain two real skills
- A Skill = folder with `SKILL.md` (YAML frontmatter `name` + `description`, then instructions) + optional
  scripts/resources. **Progressive disclosure:** only name+description are in context until the skill is needed.
- Location: `.claude/skills/<skill-name>/SKILL.md` (project) or `~/.claude/skills/` (user).
- SDK: `setting_sources=["project"]` + allow the `Skill` tool. API: `container={"skills": [...]}` + code execution.
- Chaining: skill A's output (a file) is skill B's input. The description decides *when* it triggers — write it precisely.

### 12 — Ep 09: How AI agents actually use MCP
Under the hood of MCP — build your own server and watch the protocol.
- Architecture: **host** (Claude app/agent) → **client** (1 per server) → **server** (exposes tools/resources/prompts).
- Lifecycle: `initialize` (capability negotiation) → `tools/list` → model chooses → `tools/call` → result.
- Transports: **stdio** (local subprocess) vs **Streamable HTTP** (remote).
- Python SDK v2: `from mcp.server.mcpserver import MCPServer` (v1's `FastMCP` was renamed).
- Debug with the inspector: `uv run mcp dev server.py`.
- API-side alternative: the MCP connector (`mcp_servers=[...]` + `{"type":"mcp_toolset"}` tool, beta `mcp-client-2025-11-20`).
- Tool descriptions are prompts; too many tools hurts selection → tool search / `defer_loading`.

### 13 — Certified Architect vs Developer
Notes-only. Developer = build & ship with SDK/API (code-level). Architect = system design, trade-offs,
governance, cost, scaling, security across an org. Capture which one fits you and overlap of domains.

### 14 — Ep 10: Opus vs Sonnet vs Haiku, thinking & effort
| Model | ID | $/1M in / out | Use for |
|---|---|---|---|
| Opus 5.5 | `claude-opus-5-5` | 4 / 20 | default, hard reasoning, agents, coding |
| Sonnet 5.5 | `claude-sonnet-5-5` | 2 / 10 | everyday coding/agents at speed |
| Haiku 5.5 | `claude-haiku-5-5` | 0.10 / 0.50 | subagents, classification, high volume |
| Fable 5.2 | `claude-fable-5-2` | 8 / 40 | most capable, long-horizon work |
- **Adaptive thinking**: `thinking={"type": "adaptive"}` — model decides how much to think.
  `budget_tokens` is deprecated/removed on current models (400). Opus 5.5: thinking can't be disabled.
- **Effort**: `output_config={"effort": "low"|"medium"|"high"|"xhigh"|"max"}` — the main cost/quality dial.
  Opus 5.5 and Haiku 5.5 default `medium`; others `high`. Coding/agentic → `high`/`xhigh`; chat/classify → `low`.
- `thinking.display`: `"omitted"` (default) or `"summarized"` to see reasoning summaries.
- Judge **cost per completed task**, not per request. Try "best model at lower effort" before multi-model cascades.

### 15 — Ep 11: Prompt caching, token costs & error handling
- Caching = **prefix match**. Order: `tools` → `system` → `messages`. Stable stuff first, volatile last.
  `cache_control={"type": "ephemeral"}` (top-level auto, or on a block; max 4 breakpoints).
  Cache reads ≈ 10% of input price; writes cost a bit more than normal input. Min cacheable prefix 512–4096 tokens.
- Verify: `usage.cache_creation_input_tokens` (write) and `usage.cache_read_input_tokens` (hit).
  Silent invalidators: timestamps in system prompt, unsorted JSON, changing tool list, switching model.
- Token counting: `client.messages.count_tokens(...)` (never tiktoken). Cost = in×price + out×price (thinking billed as output).
- Errors: catch most-specific first — `BadRequestError`(400) / `AuthenticationError`(401) / `PermissionDeniedError`(403) /
  `NotFoundError`(404) / `RateLimitError`(429) / `InternalServerError`(5xx, incl. 529 overloaded) / `APIConnectionError` / `APITimeoutError`.
  Retryable: 429, 5xx, connection, timeout. SDK auto-retries (`max_retries=2` default) with backoff; honour `retry-after`.
- Batches API: 50% cheaper, async, results keyed by `custom_id`.

### 16 — Ep 12: Claude Managed Agents — let Anthropic run it
- Objects: **Environment** (sandbox config, networking) → **Agent** (model, system, tools; persisted & versioned)
  → **Session** (one run; container + event stream) → events (`user.message`, agent messages, tool use, idle).
- SDK: `client.beta.environments.create`, `client.beta.agents.create`, `client.beta.sessions.create`,
  then send events + stream. Beta header `managed-agents-2026-04-01` is set automatically by the SDK.
- Create agents **once**, store the ID; never create per request. `ant apply` = agents-as-files.
- Tools: `agent_toolset_20260401` (bash/files/web), custom tools, MCP, Skills; permission policies
  `always_allow` / `always_ask` / `auto`. Secrets via **vaults**. Extras: outcomes (graded deliverables),
  scheduled deployments, multi-agent workflows, memory stores.
- Trade-off: no infra to run, but beta, billed for session runtime + tokens, history stored until deleted.

---

## 4. Cross-cutting exam checklist
- [ ] Explain the agent loop and stop reasons from memory
- [ ] Tool definition best practices (descriptions, schemas, strict, is_error, parallel results in one message)
- [ ] Choose API vs Tool Runner vs Agent SDK vs Managed Agents for a scenario
- [ ] Permission modes + hook types + evaluation order
- [ ] Subagent use cases and their cost trade-off
- [ ] Session resume vs continue vs fork
- [ ] Structured outputs: parse / json_schema / strict tools / SDK output_format
- [ ] Skills: structure, progressive disclosure, where they live
- [ ] MCP: host/client/server, tools/resources/prompts, stdio vs HTTP
- [ ] Model + effort selection, adaptive thinking
- [ ] Prompt caching rules + how to verify hits
- [ ] Error classes, retryable vs not, rate limits
- [ ] Managed Agents object model (environment / agent / session / events)

## 5. Glossary
**Harness** – the loop + context management around the model. **Tool use** – model emits `tool_use`, you return
`tool_result`. **MCP** – Model Context Protocol, open standard for tool/data servers. **Subagent** – child agent with
its own context window. **Hook** – deterministic callback at a lifecycle event. **Skill** – packaged instructions
loaded on demand. **Session** – persisted conversation transcript. **Compaction** – server/harness summarising old
context. **Effort** – dial for thinking depth/token spend. **Prompt caching** – reuse of a processed prompt prefix.

## 6. Official references
- Claude API docs: https://platform.claude.com/docs
- Agent SDK docs: https://code.claude.com/docs/en/agent-sdk
- MCP spec + Python SDK: https://modelcontextprotocol.io , https://py.sdk.modelcontextprotocol.io
- Anthropic Academy (courses): https://anthropic.skilljar.com
