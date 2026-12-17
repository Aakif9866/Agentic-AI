# Claude: code-only companion

The runnable parts of two Claude courses, copied here without the theory:

- **developer/**: projects from *Claude Certified Developer – Foundations* (24 chapters), plus `snippets/`, which holds every code block from the chapter READMEs.
- **hands-on/**: the episode starters from *Claude Certified Developer, hands on*. They share one `pyproject.toml` at `hands-on/`.

The theory, exam notes and PDFs stay in `~/Documents/AI/courses/Claude Courses/`. quiz-coach and api-lab read those chapter READMEs from there (`COURSE_DIR` overrides the path).

## 💰 Before you run anything

- Every project already uses `claude-haiku-5-5` ($0.10 / $0.50 per 1M tokens) unless it is *about* model choice.
- Run the free check first (`--selftest`, or `fake_api_check.py` below). Errors like 401 and 404 are rejected before generation, so they cost nothing.
- Each project keeps its own `.env` (gitignored). Sign in with `ant auth login`, or set `ANTHROPIC_API_KEY`.
- **Offline check, $0:** `uv run --project developer/06-expense-agent python fake_api_check.py` drives the hand-written agent loop against a fake API and scans every file for stale model IDs.

## Projects

| Project | Area | What it builds | Cost | Run |
|---|---|---|---|---|
| [03-agent-sdk](developer/03-agent-sdk/) | Agent SDK | Claude Code as a library: a bug-fixing agent plus `query()` / client / custom-tool references | Sonnet, a few cents | `cd my-agent && uv run python agent.py` |
| [03-managed-agents](developer/03-managed-agents/) | Managed Agents | Environment → agent → session, with Anthropic hosting the loop and sandbox | tokens + session runtime | `uv run python agent.py` |
| [05-research-crew](developer/05-research-crew/) | Multi-agent | Planner → parallel web researchers → writer, built twice (LangGraph and Agent SDK) and compared | ~$0.13 per "Both" run | `uv run streamlit run app.py` |
| [06-expense-agent](developer/06-expense-agent/) | Agent loop | Agent over a transactions CSV: the loop written by hand vs the Agent SDK, with human approval for risky tools | ~$0.001 / question | `uv run python loop_raw.py` |
| [07-quiz-coach](developer/07-quiz-coach/) | Agent patterns | Quiz coach using memory, planning, human-in-the-loop, structured output and reflection | ~$0.001 / question | `uv run streamlit run app.py` |
| [08-api-lab](developer/08-api-lab/) | Messages API | One click per API feature: streaming, tools, caching, batches, `count_tokens`, thinking, errors, vision | < $0.001 / click | `uv run streamlit run app.py` |
| [08-streaming-demo](developer/08-streaming-demo/) | Messages API | Raw Claude streaming events side by side with LangGraph stream modes | < $0.001 | `uv run python claude_stream.py` |
| [12-claude-code-kit](developer/12-claude-code-kit/) | Claude Code | CLAUDE.md, a PreToolUse safety hook, a subagent, a slash command and a skill | $0 | `python3 .claude/hooks/block_danger.py --selftest` |
| [16-cost-calculator](developer/16-cost-calculator/) | Cost | Token cost maths per model, including caching and batch discounts | $0 | `uv run streamlit run calc.py` |
| [21-secret-scanner](developer/21-secret-scanner/) | Security | Finds API keys before they reach git; works as a pre-commit hook | $0 | `python3 scan_secrets.py --selftest` |
| [23-notes-mcp](developer/23-notes-mcp/) | MCP | MCP server with all three primitives: a tool, a resource and a prompt | $0 | `uv run python server.py --selftest` |
| [demos](developer/demos/) | Tool use | Tool calling step by step against a fake Claude, plus a read-only DB tool | $0 | `python3 simple_tool_call.py` |
| [snippets](developer/snippets/) | Reference | Every code block from the 22 chapter READMEs, grouped by heading | $0 | read only |
| [ep01-raw-messages-api](hands-on/04-ep01-raw-messages-api/) | Messages API | First agent on the raw API: the tool loop with TODOs | Opus, cents | `uv run python 04-ep01-raw-messages-api/starter.py` |
| [ep02-agent-sdk-basics](hands-on/05-ep02-agent-sdk-basics/) | Agent SDK | `query()`, built-in tools, permissions, in a sandbox folder | Opus, cents | `uv run python 05-ep02-agent-sdk-basics/starter.py` |
| [ep03-custom-tools-mcp](hands-on/06-ep03-custom-tools-mcp/) | MCP | Custom tools as an in-process MCP server | cents | `uv run python 06-ep03-custom-tools-mcp/starter.py` |
| [ep04-hooks-guardrails](hands-on/07-ep04-hooks-guardrails/) | Safety | Hooks that block dangerous calls, whatever the prompt says | cents | `uv run python 07-ep04-hooks-guardrails/starter.py` |
| [ep05-subagents](hands-on/08-ep05-subagents/) | Multi-agent | Orchestrator plus Haiku/Sonnet subagents | cents | `uv run python 08-ep05-subagents/starter.py` |
| [ep06-memory-sessions](hands-on/09-ep06-memory-sessions/) | Agent SDK | Sessions: resume and fork | cents | `uv run python 09-ep06-memory-sessions/starter.py` |
| [ep07-structured-output](hands-on/10-ep07-structured-output/) | Messages API | Four ways to get JSON: `parse()`, json_schema, a strict tool, the Agent SDK | cents | `uv run python 10-ep07-structured-output/starter.py` |
| [ep08-agent-skills](hands-on/11-ep08-agent-skills/) | Skills | Two SKILL.md skills chained into one workflow | cents | `uv run python 11-ep08-agent-skills/starter.py` |
| [ep09-agents-and-mcp](hands-on/12-ep09-agents-and-mcp/) | MCP | An agent talking to a separate MCP server process | cents | `uv run python 12-ep09-agents-and-mcp/agent.py` |
| [ep10-models-thinking-effort](hands-on/14-ep10-models-thinking-effort/) | Models | Opus vs Sonnet vs Haiku, adaptive thinking and an effort sweep | ~$0.10 | `uv run python 14-ep10-models-thinking-effort/starter.py` |
| [ep11-caching-costs-errors](hands-on/15-ep11-caching-costs-errors/) | Cost | Prompt caching, `count_tokens` and the error-handling chain | cents | `uv run python 15-ep11-caching-costs-errors/starter.py` |
| [ep12-managed-agents](hands-on/16-ep12-managed-agents/) | Managed Agents | Set up once, then a session per run, streamed | tokens + runtime | `uv run python 16-ep12-managed-agents/starter.py setup` |

The hands-on commands run from `hands-on/`, and the developer commands run from each project folder.

## Versions (updated 2026-12-17)

`anthropic` 2.22, `claude-agent-sdk` 0.2.198, `langgraph` 1.3.4, `langchain-anthropic` 1.9.1, `streamlit` 1.68. Locks were refreshed with `uv lock --upgrade`. Model IDs are all from the current family (Opus/Sonnet/Haiku 5.5). research-crew keeps the basic `web_search_20250305` / `web_fetch_20250910` tools, the variants its original author found work with Haiku.
