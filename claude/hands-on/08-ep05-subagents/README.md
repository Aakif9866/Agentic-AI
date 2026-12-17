# 08 — Ep 05: Subagents & Multi-Agent Orchestration

Type: **build** · Package: `claude-agent-sdk` · Run: `uv run python 08-ep05-subagents/starter.py`

## Goal
Build an orchestrator that delegates to specialist subagents (researcher, writer, reviewer) and understand when
multi-agent is worth the cost.

## Concepts
- **Subagent** = a child agent with its **own context window**, prompt, tools and (optionally) cheaper model.
  Only its final answer returns to the parent → keeps the parent's context clean.
- **Defining in the SDK:**
  ```python
  agents={"researcher": AgentDefinition(
      description="Use for finding facts in local files.",   # parent uses this to decide when to delegate
      prompt="You are a research specialist...",
      tools=["Read", "Glob", "Grep"],
      model="haiku")}                                         # "sonnet" | "opus" | "haiku" | "inherit"
  ```
  Parent needs the delegation tool allowed (`"Task"` — newer builds may call it `"Agent"`; check the init message's tool list).
- Also definable as files: `.claude/agents/<name>.md` (frontmatter + prompt) with `setting_sources=["project"]`.
- **Why subagents:** context isolation · parallel work · specialisation · cheaper model for grunt work · least privilege per agent.
- **Patterns (Anthropic "Building effective agents"):** prompt chaining · routing · parallelisation
  (sectioning / voting) · orchestrator–workers · evaluator–optimizer.
- **Cost:** multi-agent can use many times the tokens of single-agent. Use when the work is parallelisable or
  context-heavy, not by default.
- Hooks `SubagentStart` / `SubagentStop` let you observe delegation.

## Build steps
- [ ] 1. Define `researcher` (read-only, haiku) and `writer` (Write, sonnet) — starter has both.
- [ ] 2. Orchestrator prompt: "research X in ./docs then have the writer produce report.md".
- [ ] 3. Print which subagent ran (look for `ToolUseBlock` with name `Task`/`Agent` and its `subagent_type`).
- [ ] 4. Add a `reviewer` subagent → evaluator–optimizer loop (writer revises until reviewer approves, max 2 rounds).
- [ ] 5. Ask for parallel research on two topics — observe concurrent delegations.
- [ ] 6. Compare `total_cost_usd` vs doing it with a single agent.

## Exercises
1. Move one agent definition to `.claude/agents/reviewer.md` and load it with `setting_sources`.
2. Add `SubagentStop` hook logging each subagent's duration.
3. Give the researcher a tool it shouldn't have — then remove it (least privilege).

## Exam check
- Main benefit of subagents for context management?
- What field tells the parent *when* to use a subagent?
- When is multi-agent the wrong choice?

## My notes
