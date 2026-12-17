# 03.1 — Claude Agent SDK

**Domain:** D1 Agents & Workflows · **Code:** [`my-agent/`](my-agent/) · [`sdk-reference/`](sdk-reference/)

> **One line:** The Agent SDK packages the **Claude Code harness as a library**. You give it a prompt and options. It runs the whole agent loop **on your machine**, with built-in tools (Read, Edit, Bash, Grep and more), permissions, hooks, sessions and MCP.

---

## 1. Where the Agent SDK fits

There are four ways to build an agent with Claude. On the exam, the question to ask is: **who writes the loop, and who hosts it?**

```
                    WHO WRITES THE LOOP?
                You ◀───────────────────────▶ Anthropic
              ┌───────────────────────┬────────────────────────┐
   WHO   You  │ 1. Messages API       │ 4. Agent SDK  ◀── HERE │
   HOSTS      │    manual loop        │    (Claude Code lib)   │
   IT?        │ 2. Tool Runner        │                        │
              │    (SDK helper)       │                        │
              ├───────────────────────┼────────────────────────┤
     Anthropic│          —            │ 3. Managed Agents      │
              │                       │    (../2-managed-agents)│
              └───────────────────────┴────────────────────────┘
```

| # | Approach | You write | Built-in tools | Hosting |
|---|---|---|---|---|
| 1 | Messages API, manual loop | The `while stop_reason == "tool_use"` loop | None | You |
| 2 | Tool Runner (`anthropic` package) | Only the tool functions | None | You |
| 3 | Managed Agents | Agent config and the event handling | Sandbox bash, files and code, plus yours | **Anthropic** |
| 4 | **Agent SDK** (`claude-agent-sdk`) | A prompt and `ClaudeAgentOptions` | **Read/Write/Edit/Bash/Glob/Grep/Web…** | You |

> ⚠️ **Exam trap:** the **Tool Runner** and the **Agent SDK** are different products. The Tool Runner is a thin loop over tools *you* define, inside the `anthropic` package. The Agent SDK is the full Claude Code harness, with built-in tools, sessions, hooks and subagents. Neither one hosts anything for you.

---

## 2. Architecture: what happens when you call `query()`

```
 your_script.py                    claude-agent-sdk                Claude API
┌──────────────┐   prompt +     ┌─────────────────────┐  messages  ┌──────────┐
│ async for m  │──options──────▶│ spawns Claude Code  │───────────▶│  model   │
│  in query(): │                │ CLI subprocess      │◀───────────│(sonnet…) │
│   print(m)   │◀──Message──────│                     │  tool_use  └──────────┘
└──────────────┘   stream       │  ┌───────────────┐  │
                                │  │ Permission    │  │  allowed_tools?
                                │  │ check + hooks │  │  permission_mode?
                                │  └──────┬────────┘  │  PreToolUse hook?
                                │         ▼           │
                                │  ┌───────────────┐  │
                                │  │ Tool executes │──┼──▶ YOUR filesystem,
                                │  │ Read/Edit/Bash│  │    shell, MCP servers
                                │  └───────────────┘  │
                                └─────────────────────┘
          loop until the model stops calling tools → ResultMessage
```

**Key point:** the tools act on **your** machine. An `Edit` really edits your file and `Bash` really runs on your shell. That's why permissions matter so much.

### The message stream

| Message type | When | What to do with it |
|---|---|---|
| `SystemMessage` | Start of the session (`init`) | Session ID, tools and model in use |
| `AssistantMessage` | Every model turn | `.content` holds `TextBlock` and `ToolUseBlock` |
| `UserMessage` | Tool results go back to the model | Usually ignored |
| `ResultMessage` | **Last message** | `subtype` (`success` or an error), cost, turns, `session_id` |

---

## 3. `query()` vs `ClaudeSDKClient`

```
query()  ── one-shot ─────────────────────────────────────────
  call 1: [prompt] → loop → Result      (new session)
  call 2: [prompt] → loop → Result      (new session, remembers NOTHING)

ClaudeSDKClient  ── one session, many turns ──────────────────
  async with client:
     query("My number is 7")  → loop → Result ┐ same
     query("Double it")       → loop → Result ┘ context → "14"
     interrupt()  ✅   (stop a running turn)
```

| | `query()` | `ClaudeSDKClient` |
|---|---|---|
| Session | New one on every call | Same one reused |
| Multi-turn memory | Only with `resume` or `continue_conversation` | Automatic |
| Interrupts | ❌ | ✅ |
| Hooks and custom tools | ✅ | ✅ |
| Best for | CI jobs, scripts, one-off tasks | Chat UIs, steps that depend on the previous reply |

Code: [`sdk-reference/query_options.py`](sdk-reference/query_options.py), [`sdk-reference/client_chat.py`](sdk-reference/client_chat.py)

---

## 4. `ClaudeAgentOptions`: the levers that matter

| Option | What it controls | Exam angle |
|---|---|---|
| `model` | Which Claude model runs | Sonnet for everyday work, Haiku for cheap subagents, Opus for the hardest tasks |
| `system_prompt` | Role and instructions | The agent's persona and rules |
| `allowed_tools` | Tools **approved automatically** | Least privilege: list only what's needed |
| `disallowed_tools` | Tools **blocked** outright | Hard deny, for example `Bash` in a read-only reviewer |
| `permission_mode` | `default` / `acceptEdits` / `plan` / `bypassPermissions` | `plan` = no changes; `bypassPermissions` = sandboxes only |
| `max_turns` | Iteration cap | **Guardrail against runaway loops** |
| `mcp_servers` | External or in-process tool servers | Custom tools |
| `hooks` | Callbacks such as `PreToolUse` / `PostToolUse` | Deterministic policy, audit logs, blocking dangerous commands |
| `agents` | Subagent definitions | Context isolation, parallel work, a cheaper model per subagent |
| `resume` / `continue_conversation` | Pick up an earlier session | Memory across `query()` calls |
| `cwd` | Working directory | Where the file tools operate |

### The permission decision flow

```
 model wants to call tool X
            │
            ▼
   X in disallowed_tools? ──yes──▶ ❌ DENY
            │ no
            ▼
   PreToolUse hook says deny? ──yes──▶ ❌ DENY (with a reason sent back to the model)
            │ no
            ▼
   X in allowed_tools? ──yes──▶ ✅ RUN
            │ no
            ▼
   permission_mode allows it?  (acceptEdits → edits OK, bypass → all OK)
            │ yes ─▶ ✅ RUN        │ no ─▶ ask can_use_tool callback / deny
```

> **Exam rule:** a **prompt instruction** ("never delete files") is a *suggestion*. A **hook or a permission setting** is *enforcement*. When the question says "must never" or "guarantee", pick the deterministic control.

---

## 5. Custom tools: `@tool` and in-process MCP

```
@tool("add", "Add two ints", schema)  ─┐
@tool("greet", ...)                    ├─▶ create_sdk_mcp_server("demo", [...])
@tool("get_forecast", ...)            ─┘                │
                                                         ▼
             ClaudeAgentOptions(mcp_servers={"demo": server},
                    allowed_tools=["mcp__demo__add", ...])
                                   ▲
                    naming rule: mcp__<server>__<tool>
```

There are three ways to write the input schema ([`custom_tools.py`](sdk-reference/custom_tools.py)):

| Style | Example | Use when |
|---|---|---|
| Simple mapping | `{"name": str}` | Default choice, simplest |
| `TypedDict` | `NotRequired[...]` for optional fields, `Annotated[...]` for descriptions | Typed arguments, some optional |
| JSON Schema | `{"type": "object", "properties": ..., "required": [...]}` | Validation rules such as `minimum` or `enum` |

A tool returns `{"content": [{"type": "text", "text": "..."}]}`. Set `"is_error": True` to report a failure to the model **without crashing the loop**.

`ToolAnnotations(readOnlyHint=True)` is a **hint** about how the tool behaves. It doesn't enforce anything.

---

## 6. Subagents: context isolation

```
               ┌──────────── main agent (sonnet) ────────────┐
               │ "Audit this repo for security + perf issues" │
               └───────┬──────────────────────────┬───────────┘
          Task tool    │                          │   Task tool
                       ▼                          ▼
        ┌─── security-reviewer ───┐   ┌──── perf-reviewer ────┐
        │ own context window      │   │ own context window    │
        │ tools: Read, Grep only  │   │ tools: Read, Grep     │
        │ model: haiku (cheap)    │   │ model: haiku          │
        └───────────┬─────────────┘   └───────────┬───────────┘
                    └── short summary ──┬── short summary ──┘
                                        ▼
                     main context stays SMALL (only summaries)
```

You'd use subagents to:
1. **Keep the main context small.** A subagent may read 50 files but sends back only a summary.
2. **Restrict tools per role.** A reviewer gets no `Edit` or `Bash`.
3. **Run work in parallel and cut cost** with a cheaper model per subagent.

---

## 7. Case study: "LedgerLine" PR-review bot

**Scenario.** LedgerLine, a fintech, wants a bot that runs in **their own GitHub Actions CI** on every pull request:
1. Read the changed files.
2. Check them against the company's coding rules.
3. Fix lint-level issues automatically.
4. **Never** touch `migrations/` or run `git push`.
5. Post a summary comment.
6. Source code **must not leave their CI runners**, apart from the model API calls.

**Design decisions.**

| Requirement | Decision | Why |
|---|---|---|
| Runs in their CI, code stays on their runners | **Agent SDK** | Self-hosted harness. Managed Agents would run the work in Anthropic's sandbox. |
| Built-in file tools needed | Agent SDK over the Tool Runner | No need to write Read/Edit/Grep again |
| One-off job for each PR | `query()` | No multi-turn chat needed |
| Auto-fix lint | `allowed_tools=["Read","Grep","Glob","Edit"]`, `permission_mode="acceptEdits"` | Unattended edits |
| **Never** touch `migrations/`, never push | `PreToolUse` **hook** denies Edit on `migrations/**`; `disallowed_tools=["Bash"]` | "Never" means deterministic enforcement, not a prompt |
| A large PR blows up the context | Subagent per area returns summaries | Context isolation |
| Runaway loop costs money | `max_turns=30` | Iteration cap |
| Cost | `model="claude-sonnet-5-5"`, Haiku subagents | Cheap and good enough |

```
 GitHub PR ─▶ Actions runner ─▶ review.py ─▶ query(prompt, options)
                                               │
                    PreToolUse hook ◀──────────┤ Edit migrations/x.sql? → DENY
                                               │ Edit src/app.py?       → allow
                                               ▼
                                     ResultMessage → post PR comment
```

---

## 8. Exam-style practice questions

**Q1.** A team uses the Agent SDK to build a support chatbot. A user asks a follow-up question and the agent has forgotten the previous turn. The code calls `query()` once per user message. What's the **best** fix?
- A. Raise `max_turns`
- B. Switch to `ClaudeSDKClient` and keep one session open across turns
- C. Paste the whole transcript into `system_prompt` on every call
- D. Use `permission_mode="plan"`

<details><summary>Answer</summary>

**B.** `query()` starts a new session on every call. `ClaudeSDKClient` keeps context automatically. C works but wastes tokens and is fragile. A and D are unrelated.
</details>

**Q2.** A coding agent **must never** run `rm -rf` or edit files under `infra/prod/`. Which approach gives a **guarantee**?
- A. Add "Never run rm -rf or edit infra/prod" to the system prompt
- B. A `PreToolUse` hook that inspects tool input and denies matching calls
- C. Use a more capable model
- D. Set `max_turns=5`

<details><summary>Answer</summary>

**B.** Hooks are deterministic code that runs before every tool call. A prompt is probabilistic, and C and D don't enforce anything.
</details>

**Q3.** A company wants a coding agent with file and bash tools, but **doesn't want to host any infrastructure** and needs long-running sessions it can check on later. Which surface?
- A. Agent SDK on a laptop
- B. Messages API with a manual loop
- C. Managed Agents
- D. Tool Runner

<details><summary>Answer</summary>

**C.** Anthropic hosts the loop and a sandbox for each session. The Agent SDK, manual loop and Tool Runner are all self-hosted.
</details>

**Q4.** An agent auditing a 2,000-file monorepo hits context limits partway through, and its answers get worse. What's the **most effective** architectural change?
- A. Switch to a model with a bigger context window
- B. Delegate each package to a subagent that returns a short summary
- C. Lower the temperature
- D. Remove the Grep tool

<details><summary>Answer</summary>

**B.** Subagents isolate context: each one reads a lot and sends back little. A only delays the problem.
</details>

**Q5.** In the Agent SDK, you registered `@tool("lookup", ...)` on an MCP server named `crm`. The agent never calls it even though the prompt asks for a lookup. `allowed_tools=["lookup"]`. What's wrong?
- A. The tool must be synchronous
- B. The allowed tool name must be `mcp__crm__lookup`
- C. MCP tools only work with `ClaudeSDKClient`
- D. You must set `bypassPermissions`

<details><summary>Answer</summary>

**B.** MCP tool names follow `mcp__<server>__<tool>`. C is false (see the comparison table), and D is unsafe and unnecessary.
</details>

**Q6.** Which statement about the Tool Runner and the Agent SDK is **correct**?
- A. Both include built-in Bash and file tools
- B. The Tool Runner loops over tools you define; the Agent SDK is the full Claude Code harness with built-in tools
- C. The Agent SDK is hosted by Anthropic
- D. The Tool Runner supports subagents

<details><summary>Answer</summary>

**B.** Both are harness-only and self-hosted. Only the Agent SDK ships built-in tools, sessions, hooks and subagents.
</details>

---

## 9. Cheat sheet

```
Need built-in file/bash tools + self-hosted?          → Agent SDK
One-off task?                                         → query()
Multi-turn / interrupts?                              → ClaudeSDKClient
"Must never" / "guarantee"?                           → hooks / disallowed_tools (NOT prompt)
Runaway loop risk?                                    → max_turns
Context too big?                                      → subagents (summaries back)
Custom tool name in allowed_tools?                    → mcp__<server>__<tool>
Don't want to host anything?                          → Managed Agents (../2-managed-agents)
```

## Run the code
```bash
cd my-agent && uv run python agent.py            # bug-fix agent on utils.py
cd sdk-reference && uv run python custom_tools.py  # see sdk-reference/README.md
```
