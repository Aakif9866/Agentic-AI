# 03.2 — Claude Managed Agents

**Domain:** D1 Agents & Workflows · **Code:** [`agent.py`](agent.py) · **Status:** beta

> **One line:** With Managed Agents, Anthropic runs **both the agent loop and the computer it works on**. You save an **Agent** config once. Each run is a **Session** with its own sandbox container, and you talk to it through an **event stream**.

---

## 1. Agent SDK vs Managed Agents

```
 AGENT SDK (../1-agent-sdk)                 MANAGED AGENTS (this folder)
┌──────── your machine / CI ───────┐      ┌──────── your app ────────┐
│ script → SDK → Claude Code CLI   │      │ send events / read stream│
│          loop runs HERE          │      └────────────┬─────────────┘
│          tools act on YOUR files │                   │ HTTPS (events)
└───────────────┬──────────────────┘      ┌────────────▼──── Anthropic ─────────┐
                │ model calls             │ orchestration: loop runs HERE        │
                ▼                         │        │ tool calls                  │
          Claude API                      │        ▼                             │
                                          │ per-session sandbox container        │
                                          │ (bash, files, code, packages)        │
                                          └──────────────────────────────────────┘
```

| | Agent SDK | Managed Agents |
|---|---|---|
| Who writes the loop | The SDK (Claude Code harness) | Anthropic |
| Where the loop runs | **Your** process | **Anthropic's** servers |
| Where tools run | Your filesystem and shell | An isolated sandbox for each session |
| Configuration | `ClaudeAgentOptions` passed on every call | **Saved, versioned** Agent object reused by ID |
| State between runs | You manage `resume` | Sessions and history are stored by Anthropic |
| Long-running work, schedules | You build them | Built in (sessions, scheduled deployments) |
| Billing | Tokens | Tokens **plus session runtime** |
| Data residency | Code stays on your machines | Code and files go into Anthropic's sandbox; not eligible for ZDR or HIPAA |

---

## 2. The four objects

```
  ┌─────────────┐   ┌─────────────┐
  │ ENVIRONMENT │   │    AGENT    │      created ONCE, reused by ID
  │ sandbox     │   │ model       │      (agent is VERSIONED: v1, v2…)
  │ template:   │   │ system      │
  │ networking, │   │ tools       │
  │ packages    │   │ (toolset +  │
  └──────┬──────┘   │  custom)    │
         │          └──────┬──────┘
         └───────┬─────────┘
                 ▼
          ┌─────────────┐
          │   SESSION   │   created EVERY RUN
          │ agent@ver + │   → gets its own container
          │ environment │   → has an event stream
          └──────┬──────┘
                 ▼
          ┌─────────────┐
          │   EVENTS    │   user.message → agent.message / agent.tool_use
          │ (SSE stream)│   → session.status_idle
          └─────────────┘
```

| Object | API | How often | Holds |
|---|---|---|---|
| Environment | `client.beta.environments.create` | Once | Sandbox type, networking (`limited` or `unrestricted`), package access |
| Agent | `client.beta.agents.create` | Once (update to make a new version) | `model`, `system`, `tools` |
| Session | `client.beta.sessions.create` | **Every run** | Agent and version, environment, mounted resources |
| Events | `sessions.events.stream` / `.send` | Continuous | Messages, tool calls, results, status |

> ⚠️ **Exam trap:** never call `agents.create()` once per user request. Agents are persistent config. Create them once (in code or with `ant apply`), store the ID, and pass it to every `sessions.create`.

---

## 3. A session, event by event (what `agent.py` does)

```
 your app (agent.py)                         Anthropic
 ───────────────────                         ─────────
 open stream ─────────────────────────────▶ (stream-first: no missed events)
 send user.message ───────────────────────▶ "get fav number, square it in Python"
                         ◀──── agent.custom_tool_use  get_favourite_number {}
 run_custom_tool() → "7"
 send user.custom_tool_result ────────────▶
                         ◀──── agent.tool_use  bash  (runs IN SANDBOX, not on you)
                         ◀──── agent.message "7² = 49"
                         ◀──── session.status_idle (stop_reason ≠ requires_action)
 break ✔
```

**Real output from our run:**
```
Custom tool: get_favourite_number {}
Tool: bash
Your favourite number is 7, and its square is 49. I got that by running `print(7**2)` in the sandbox.
--- done ---
```

### Event types to handle

| Event | Meaning | Your response |
|---|---|---|
| `agent.message` | Text from the agent | Display it |
| `agent.tool_use` | Built-in tool runs **in the sandbox** | Nothing, unless `evaluated_permission == "ask"`; then send `user.tool_confirmation` (allow or deny) |
| `agent.custom_tool_use` | The agent wants **your** tool | Run it locally, send `user.custom_tool_result` |
| `session.status_idle` + `requires_action` | Waiting on you | Answer, keep streaming |
| `session.status_idle` (other reason) | Turn finished | Stop reading |
| `session.status_terminated` | Session ended | Stop reading |

---

## 4. Tools: built-in vs custom vs MCP

```
 ┌──────────────────── tools on the Agent ────────────────────┐
 │ agent_toolset_20260401   → bash, file read/write/edit, ... │ runs in SANDBOX
 │   configs: web_search off, web_fetch off                   │
 │ custom: get_favourite_number                               │ runs in YOUR app
 │ MCP servers                                                │ external services
 └────────────────────────────────────────────────────────────┘
```

**Why custom tools exist:** the sandbox can't reach your private database or internal API. A custom tool lets the agent *ask*, while **your** code (with your credentials and network) does the work.

### Permission policies (per tool)

| Policy | Behaviour | Use for |
|---|---|---|
| `always_allow` | Runs without asking | Safe, read-only tools |
| `always_ask` | Pauses for `user.tool_confirmation` | Irreversible actions (deploy, delete, pay) |
| `auto` | The server judges each call: run, deny as high-risk, or pause if unsure | Sensible default |

> **Unattended rule:** if no human is watching, answer paused calls with **deny**, never a blanket allow. `agent.py` does this.

### Secrets: vaults
Store credentials in a **vault** (`environment_variable` credentials). Anthropic substitutes the real secret when traffic leaves the sandbox, so the sandbox itself only ever sees a placeholder. Don't paste API keys into prompts or files.

---

## 5. Advanced features (know what each one is for)

| Feature | What it does | Trigger words in a question |
|---|---|---|
| **Outcomes** (`user.define_outcome` + rubric) | A grader checks each attempt against your rubric, and the agent revises until it passes | "until it meets the bar", "one deliverable", "don't stop at a first draft" |
| **Multiagent / workflows** | A lead agent fans work out to subagents, often on cheaper models | "research N sources", "per-file work", "team of agents" |
| **Scheduled deployments** | Starts sessions on a cron schedule | "every night", "weekly report" |
| **Memory stores** | Memory that lasts across sessions | "remember across runs" |
| **Networking `limited`** + `allowed_hosts` | Egress allowlist | Security, least privilege |
| **Session budgets** | Hard dollar cap per session | "cap spend per run" |

---

## 6. Case study: "ShopNest" nightly data-quality agent

**Scenario.** ShopNest, an e-commerce company with a 3-person team, wants an agent that:
1. **Every night** pulls yesterday's orders from their **internal** orders API (behind their VPN).
2. Uses Python and pandas to find anomalies such as duplicate orders, negative totals and price spikes.
3. Writes `report.md` that **must** include a summary table and cite every flagged order ID.
4. **Refunding** a duplicate order needs human approval.
5. They **don't want to run servers** or maintain a scheduler.

**Design decisions.**

| Requirement | Decision | Why |
|---|---|---|
| No servers, no scheduler | **Managed Agents** + **scheduled deployment** | Anthropic hosts the loop, the sandbox and the cron |
| Run pandas | Built-in toolset (bash and code in the sandbox) | Packages allowed through `allow_package_managers` |
| Internal API behind the VPN | **Custom tool** `fetch_orders`, run by ShopNest's own code | The sandbox can't reach a private network |
| API key for any public services | **Vault** credential | The secret never sits inside the sandbox |
| Report **must** meet a bar | **Outcome** with a rubric (table present, every ID cited, no TODOs) | The grader makes it iterate until the report passes |
| Refunds need a human | `issue_refund` tool with `always_ask` | The run pauses for `user.tool_confirmation` |
| Least privilege | `limited` networking, web tools off | Nothing outside the allowlist |
| Cost | `claude-sonnet-5-5`, session budget | Predictable spend |

```
 02:00 cron (scheduled deployment)
        │
        ▼
 Session ─▶ agent.custom_tool_use fetch_orders ─▶ ShopNest worker calls internal API
        │◀──────────────── user.custom_tool_result (orders JSON) ◀────┘
        ▼
 sandbox: pandas anomaly scan ─▶ report.md
        ▼
 grader checks rubric ─fail─▶ agent revises ─pass─▶ done
        ▼
 issue_refund? (always_ask) ─▶ pauses ─▶ on-call human: allow / deny
```

**Why not the Agent SDK here?** It would work, but ShopNest would have to host the runner, the scheduler and the sandboxing themselves. That's exactly what they said they didn't want. **The constraints in the question decide the answer.**

---

## 7. Exam-style practice questions

**Q1.** A startup wants an autonomous coding agent that runs for hours in an isolated environment, with versioned agent configs, and **no infrastructure to host**. Which surface fits **best**?
- A. Messages API with a manual tool loop
- B. Claude Agent SDK on their own server
- C. Claude Managed Agents
- D. Tool Runner

<details><summary>Answer</summary>

**C.** Managed Agents give you a hosted loop, a sandbox for each session, long-running sessions and versioned agents. A, B and D are all self-hosted.
</details>

**Q2.** A developer's code calls `client.beta.agents.create(...)` at the start of **every** HTTP request, then creates a session. What's the problem, and what's the fix?
- A. Nothing; this is the intended pattern
- B. Agents are persistent and versioned: create once, store the ID, create only a session per request
- C. Sessions should be created once and reused for every user
- D. Switch to `ClaudeSDKClient`

<details><summary>Answer</summary>

**B.** Creating the agent on every request piles up duplicate agents and loses versioning. The flow is Agent (once) → Session (per run).
</details>

**Q3.** A Managed Agent needs data from a database reachable only inside the company VPN. What's the **correct** approach?
- A. Set networking to `unrestricted`
- B. Put the DB password in the system prompt
- C. Define a custom tool; the company's code queries the DB and returns the result as `user.custom_tool_result`
- D. Mount the database as a session file

<details><summary>Answer</summary>

**C.** The sandbox can't reach private networks, and custom tools run on your side. A doesn't help (the VPN is still unreachable) and widens exposure. B leaks a secret.
</details>

**Q4.** A financial-reporting agent must keep revising its report until it meets five specific quality criteria. Which feature is designed for this?
- A. Raise `max_tokens`
- B. Outcomes: `user.define_outcome` with a rubric
- C. A scheduled deployment
- D. Send "please double check" as a second `user.message`

<details><summary>Answer</summary>

**B.** With outcomes, a grader checks each iteration against the rubric and the agent revises until it passes.
</details>

**Q5.** An unattended nightly Managed Agents job receives an `agent.tool_use` event with `evaluated_permission == "ask"`. What should the client do?
- A. Always send `allow` so the job finishes
- B. Send `user.tool_confirmation` with `deny` (or route it to a human if one is on call)
- C. Ignore it; the session continues
- D. Terminate the environment

<details><summary>Answer</summary>

**B.** If nobody is watching, deny. Blanket-allowing paused calls defeats the safety check. With C, the session waits forever.
</details>

**Q6.** A healthcare company that requires a **HIPAA BAA** wants an agent with file tools. Which is the safer recommendation?
- A. Managed Agents
- B. A self-hosted approach (Agent SDK, or the Messages API with tool use) on eligible infrastructure
- C. Managed Agents with `limited` networking
- D. Managed Agents with outcomes

<details><summary>Answer</summary>

**B.** Managed Agents isn't currently eligible for ZDR or HIPAA BAA coverage, so compliance constraints push you to a self-hosted harness.
</details>

**Q7.** In what order should a client do these, to avoid missing early events?
1. Open the event stream · 2. Send `user.message` · 3. Create the session
- A. 3 → 2 → 1
- B. 3 → 1 → 2
- C. 1 → 3 → 2
- D. 2 → 3 → 1

<details><summary>Answer</summary>

**B.** Create the session, open the stream first, then send. The stream only delivers events from the moment it opens.
</details>

---

## 8. Cheat sheet

```
Don't want to host loop or compute?          → Managed Agents
Flow                                         → Environment + Agent (once) → Session (per run) → events
Stream order                                 → open stream FIRST, then send
Private data / internal API?                 → custom tool (your code runs it)
Secrets?                                     → vault credentials, never prompts
Irreversible action?                         → always_ask + user.tool_confirmation
Unattended + paused call?                    → deny
"Until it's good enough" / one deliverable?  → outcomes + rubric
"Every night"?                               → scheduled deployment
Fan-out work?                                → multiagent workflows (cheaper subagents)
ZDR / HIPAA required?                        → NOT Managed Agents → self-host
```

## Run the code

```bash
uv run --env-file .env python agent.py
```

The first run creates the environment and the agent and prints their IDs. Add `ENVIRONMENT_ID=…` and `AGENT_ID=…` to `.env` so later runs reuse them. Every run prints a link to the session trace on platform.claude.com.
