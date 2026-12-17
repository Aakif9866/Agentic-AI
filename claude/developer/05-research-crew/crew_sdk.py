"""Version A: MODEL DECIDES (Claude Agent SDK, orchestrator + sub-agents).

We never write "first research, then check, then write". We only describe the
team (each sub-agent's `description`) and the goal. The orchestrator model
reads the descriptions and decides who to call, how many times, and in what order.

Run:  uv run python crew_sdk.py "your question"
"""

import asyncio
import sys
import time

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
    query,
)
from dotenv import load_dotenv

import prompts

load_dotenv()

# --- The team -----------------------------------------------------------------
# `description` = WHEN to use this agent. The orchestrator only sees this text
# when it decides whom to delegate to (exam point: description drives delegation).
# `tools` = least privilege: each agent gets only what its job needs.
TEAM = {
    "researcher": AgentDefinition(
        description="Researches ONE sub-question on the web and returns a short summary with source URLs. "
        "Call it once per sub-question; several can run in parallel.",
        prompt=prompts.RESEARCHER,
        tools=["WebSearch", "WebFetch"],
        model="haiku",
        maxTurns=6,  # cap every level
        background=False,  # wait for the result (default here is async/background)
    ),
    "fact-checker": AgentDefinition(
        description="Checks research notes against their cited URLs and marks each claim SUPPORTED or UNSUPPORTED. "
        "Use after research, before writing.",
        prompt=prompts.FACT_CHECKER,
        tools=["WebFetch"],  # can open cited URLs, cannot search for new ones
        model="haiku",
        maxTurns=6,
        background=False,
    ),
    "writer": AgentDefinition(
        description="Turns research notes plus a fact-check list into the final markdown brief. Use last.",
        prompt=prompts.WRITER,
        tools=[],  # needs no tools at all
        model="haiku",
        maxTurns=2,
        background=False,
    ),
}

ORCHESTRATOR = f"""You lead a research team. You cannot search the web yourself:
delegate with the Agent tool. Sub-agents start with an EMPTY context, so put
everything they need (the sub-question, or the full notes) in the prompt you send.
Independent sub-questions can be researched in parallel (several Agent calls in one turn).
Goal: a fact-checked markdown brief with citations. When you have it, reply with the brief only."""


async def run(question: str):
    """Yield UI events: {"agent", "kind", "text"}. The last one has kind == "done"."""
    start = time.time()
    options = ClaudeAgentOptions(
        model="haiku",
        system_prompt=ORCHESTRATOR,
        agents=TEAM,
        # Tools that exist in this session. Sub-agents can only get tools from this pool,
        # so the web tools must be here even though only researchers should use them.
        # (Gotcha: disallowed_tools is session-wide and would block the sub-agents too,
        # so the orchestrator is kept off the web by its prompt instead.)
        tools=["Agent", "WebSearch", "WebFetch"],
        allowed_tools=["Agent", "WebSearch", "WebFetch"],  # auto-approve, no permission prompts
        setting_sources=[],  # don't load ~/.claude settings, hooks or CLAUDE.md: clean, repeatable run
        max_turns=12,
        max_budget_usd=0.30,  # hard money cap for the whole run
    )
    who = {}  # Agent tool_use id -> sub-agent name, so we can label its activity
    final = None

    async for msg in query(prompt=question, options=options):
        parent = getattr(msg, "parent_tool_use_id", None)

        if isinstance(msg, AssistantMessage):
            for block in msg.content:
                if isinstance(block, ToolUseBlock) and block.name in ("Agent", "Task"):
                    name = block.input.get("subagent_type", "agent")
                    who[block.id] = name
                    yield {"agent": "orchestrator", "kind": "delegate",
                           "text": f"→ **{name}**: {block.input.get('description', '')}"}
                elif isinstance(block, ToolUseBlock):  # a sub-agent using its own tool
                    arg = block.input.get("query") or block.input.get("url") or ""
                    yield {"agent": who.get(parent, "orchestrator"), "kind": "tool",
                           "text": f"{block.name}: {arg}"}
                elif isinstance(block, TextBlock) and not parent and block.text.strip():
                    yield {"agent": "orchestrator", "kind": "think", "text": block.text.strip()[:300]}

        elif isinstance(msg, UserMessage) and not parent and isinstance(msg.content, list):
            for block in msg.content:
                if isinstance(block, ToolResultBlock) and block.tool_use_id in who:
                    text = block.content if isinstance(block.content, str) else " ".join(
                        c.get("text", "") for c in block.content or [] if isinstance(c, dict))
                    yield {"agent": who[block.tool_use_id], "kind": "result", "text": text.strip()}

        elif isinstance(msg, ResultMessage):
            final = msg  # can arrive more than once; totals are cumulative, so keep the last

    # model_usage covers the orchestrator AND every sub-agent (msg.usage is the orchestrator only)
    models = (final.model_usage or {}).values()
    yield {"agent": "orchestrator", "kind": "done", "text": final.result or "(no brief: see errors)",
           "stats": {
               "cost_usd": final.total_cost_usd or 0.0,
               "tokens": sum(m.get("inputTokens", 0) + m.get("outputTokens", 0)
                             + m.get("cacheReadInputTokens", 0) + m.get("cacheCreationInputTokens", 0)
                             for m in models),
               "web_searches": sum(m.get("webSearchRequests", 0) for m in models),
               "agent_calls": len(who),
               "seconds": round(time.time() - start, 1),
           }}


async def _cli(question: str):
    async for e in run(question):
        if e["kind"] == "done":
            print("\n" + e["text"] + "\n", e["stats"])
        else:
            print(f"[{e['agent']}] {e['kind']}: {e['text'][:160]}")


if __name__ == "__main__":
    asyncio.run(_cli(" ".join(sys.argv[1:]) or prompts.EXAMPLES[1]))
