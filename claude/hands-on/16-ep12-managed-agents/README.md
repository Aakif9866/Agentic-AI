# 16 — Ep 12: Claude Managed Agents — Let Anthropic Run It

Type: **build** · Package: `anthropic` (`client.beta.*`) · Run: `uv run python 16-ep12-managed-agents/starter.py <step>`

## Goal
Run an agent where **Anthropic hosts the loop and the sandbox**: create an environment and agent once, start
sessions, stream events, answer custom tool calls and approvals.

## Concepts
- **Object model**
  ```
  Environment (sandbox config: cloud/self-hosted, networking)      ← create once
  Agent (model, system, tools, skills, MCP; persisted + versioned)  ← create once, store ID
  Session (one run: container + event stream)                       ← per task/user
  Events: user.message → agent.message / agent.tool_use / agent.custom_tool_use → session.status_idle
  ```
- **Beta:** header `managed-agents-2026-04-01` — set automatically by `client.beta.{agents,environments,sessions}`.
- **Never** create the agent in the request path. Create once (script or `ant apply` agents-as-files), save the ID.
- **Tools:** `agent_toolset_20260401` (bash, file ops, code exec, web_search, web_fetch — enable only what's needed),
  custom tools (you execute and send `user.custom_tool_result`), MCP servers, Skills.
- **Permission policies:** `always_allow` · `always_ask` · `auto` (server evaluates; may pause → you send
  `user.tool_confirmation` allow/deny; deny when unattended).
- **Streaming pattern:** open `events.stream` first, then `events.send` the user message; break on
  `session.status_idle` unless `stop_reason.type == "requires_action"`; also handle `session.status_terminated`.
- **Secrets:** vaults (`environment_variable` credentials substituted at egress — sandbox never sees the real value).
- **Extras:** outcomes (rubric-graded deliverable loops), scheduled deployments (cron), multi-agent workflows,
  memory stores, session budgets ($ caps).
- **Trade-offs:** no harness/infra to run, versioned configs, long-running sessions — vs beta status,
  session runtime billing + tokens, history retained until deleted, not ZDR/HIPAA eligible, not on Bedrock/Vertex.
- Console session viewer: `https://platform.claude.com/workspaces/default/sessions/<session_id>`.

## Build steps
- [ ] 1. `setup`: create environment + agent; IDs saved to `ids.json` (run once).
- [ ] 2. `run`: start a session, stream a task ("write and run a Python script that prints primes < 50").
- [ ] 3. Open the session in the Console and inspect the trace.
- [ ] 4. Add a custom tool (`get_order_status`) and answer `agent.custom_tool_use` events.
- [ ] 5. Switch permission policy to `always_ask` for bash — approve/deny from your terminal.
- [ ] 6. Update the agent (new system prompt) → new version; pin a session to a version.

## Exercises
1. Compare: same task via Agent SDK (folder 05) vs Managed Agents — code size, cost, latency.
2. Read about outcomes and write a 5-criterion rubric for a "research report" deliverable.
3. Clean-up: list your agents/environments (don't delete until you're done with the course).

## Exam check
- Order of objects you must create, and which are created once?
- How does a custom tool round-trip work in Managed Agents?
- Two reasons you would *not* choose Managed Agents?

## My notes
