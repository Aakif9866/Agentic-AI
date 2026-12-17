"""Version B: CODE DECIDES (LangGraph StateGraph).

Same roles and prompts as crew_sdk.py, but the flow is drawn in code:

    plan ──Send×N──► research ──► fact_check ──route──► write ──► END
                        ▲                        │
                        └──Send×N── replan ◄─────┘  (at most 1 retry)

The LLMs only fill in each box. Which box runs next is ordinary Python.

Run:  uv run python crew_graph.py "your question"
      uv run python crew_graph.py --selftest      (no API call)
"""

import asyncio
import operator
import sys
import time
import uuid
from typing import Annotated, TypedDict

from dotenv import load_dotenv

import prompts

load_dotenv()

# Haiku 5.5 prices (Anthropic first-party, prompts under 100K tokens) + web search fee
PRICE_IN, PRICE_OUT, PRICE_SEARCH = 0.10 / 1e6, 0.50 / 1e6, 10 / 1000
MAX_RETRIES = 1


# --- Shared state ---------------------------------------------------------------
# Every node reads this dict and returns ONLY the keys it changes.
# `Annotated[list, operator.add]` is a REDUCER: when parallel research nodes each
# return {"findings": [...]}, LangGraph appends them instead of overwriting.
class State(TypedDict, total=False):
    question: str
    sub_questions: list[str]
    findings: Annotated[list[str], operator.add]
    checks: str
    retries: int
    brief: str
    calls: Annotated[list[dict], operator.add]  # one entry per LLM call, for the cost meter


# --- Pure routing logic (testable without an API key) ---------------------------
def route_after_check(state: State) -> str:
    """Conditional edge: retry research once if most claims failed the fact-check."""
    lines = [l for l in state.get("checks", "").splitlines() if "|" in l]
    bad = [l for l in lines if l.strip().upper().startswith("UNSUPPORTED")]
    if lines and len(bad) / len(lines) > 0.5 and state.get("retries", 0) < MAX_RETRIES:
        return "replan"
    return "write"


def fan_out(state: State):
    """Map step: one parallel `research` task per sub-question (LangGraph's Send API)."""
    from langgraph.types import Send

    return [Send("research", {"sub_question": q}) for q in state["sub_questions"]]


# --- LLM helpers ----------------------------------------------------------------
def _llm(tools=None):
    from langchain_anthropic import ChatAnthropic

    llm = ChatAnthropic(model=prompts.MODEL, max_tokens=2048)
    return llm.bind_tools(tools) if tools else llm


async def _ask(system: str, user: str, role: str, tools=None) -> tuple[str, dict]:
    msg = await _llm(tools).ainvoke([("system", system), ("user", user)])
    u = msg.usage_metadata or {}
    searches = (msg.response_metadata.get("usage", {}).get("server_tool_use") or {}).get("web_search_requests", 0)
    return msg.text, {"role": role, "in": u.get("input_tokens", 0), "out": u.get("output_tokens", 0),
                      "searches": searches or 0}


# Anthropic server-side tools: they run on Anthropic's side, no tool loop for us to write.
# Haiku 5.5 uses the basic variants (the _20260209 ones need Sonnet/Opus).
WEB_SEARCH = {"type": "web_search_20250305", "name": "web_search", "max_uses": prompts.SEARCHES_PER_RESEARCHER}
WEB_FETCH = {"type": "web_fetch_20250910", "name": "web_fetch", "max_uses": 3}


# --- Nodes (one per agent role) -------------------------------------------------
async def plan(state: State) -> State:
    text, call = await _ask(prompts.PLANNER, state["question"], "planner")
    subs = [l.strip("-• ").strip() for l in text.splitlines() if l.strip()][:3]
    return {"sub_questions": subs, "retries": 0, "calls": [call]}


async def research(task: dict) -> State:
    # Receives only its Send payload, not the whole state: context isolation, in graph form.
    text, call = await _ask(prompts.RESEARCHER, task["sub_question"], "researcher", [WEB_SEARCH])
    return {"findings": [f"### {task['sub_question']}\n{text}"], "calls": [call]}


async def fact_check(state: State) -> State:
    text, call = await _ask(prompts.FACT_CHECKER, "\n\n".join(state["findings"]), "fact-checker", [WEB_FETCH])
    return {"checks": text, "calls": [call]}


async def replan(state: State) -> State:
    # No LLM needed: turn the failed claims into new sub-questions. Plain code.
    bad = [l.split("|")[1].strip() for l in state["checks"].splitlines()
           if l.strip().upper().startswith("UNSUPPORTED") and l.count("|") >= 1]
    return {"sub_questions": [f"Find a reliable source for: {c}" for c in bad[:2]],
            "retries": state["retries"] + 1}


async def write(state: State) -> State:
    notes = f"QUESTION: {state['question']}\n\nNOTES:\n" + "\n\n".join(state["findings"])
    text, call = await _ask(prompts.WRITER, f"{notes}\n\nFACT-CHECK:\n{state['checks']}", "writer")
    return {"brief": text, "calls": [call]}


def build_graph():
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import END, START, StateGraph

    g = StateGraph(State)
    for node in (plan, research, fact_check, replan, write):
        g.add_node(node.__name__, node)
    g.add_edge(START, "plan")
    g.add_conditional_edges("plan", fan_out, ["research"])  # fan-out (parallel)
    g.add_edge("research", "fact_check")  # fan-in: waits for every research branch
    g.add_conditional_edges("fact_check", route_after_check, ["replan", "write"])
    g.add_conditional_edges("replan", fan_out, ["research"])  # the cycle
    g.add_edge("write", END)
    # Checkpointer = state saved after every step. Enables resume, time travel and
    # human-in-the-loop (`interrupt()`), keyed by thread_id. We only use it to show the wiring.
    return g.compile(checkpointer=MemorySaver())


ROLE = {"plan": "planner", "replan": "planner", "research": "researcher",
        "fact_check": "fact-checker", "write": "writer"}


def _summary(node: str, update: dict) -> str:
    if node in ("plan", "replan"):
        return "sub-questions:\n- " + "\n- ".join(update.get("sub_questions", []))
    if node == "research":
        return update["findings"][0]
    if node == "fact_check":
        return update["checks"]
    return "brief written"


async def run(question: str):
    """Yield UI events: {"agent", "kind", "text"}. Same shape as crew_sdk.run()."""
    start, calls, brief = time.time(), [], ""
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 20}

    # stream_mode="updates": one item per finished node, {node_name: what_it_returned}
    async for step in graph.astream({"question": question}, config, stream_mode="updates"):
        for node, update in step.items():
            update = update or {}
            calls += update.get("calls", [])
            brief = update.get("brief", brief)
            yield {"agent": ROLE[node], "kind": "result", "text": _summary(node, update)}
            if node == "fact_check":  # show the code-owned decision (the LLM didn't make it)
                choice = route_after_check(graph.get_state(config).values)
                yield {"agent": "router", "kind": "delegate", "text": f"route_after_check() → **{choice}**"}

    tin, tout = sum(c["in"] for c in calls), sum(c["out"] for c in calls)
    searches = sum(c["searches"] for c in calls)
    yield {"agent": "writer", "kind": "done", "text": brief, "stats": {
        "cost_usd": tin * PRICE_IN + tout * PRICE_OUT + searches * PRICE_SEARCH,
        "tokens": tin + tout,
        "web_searches": searches,
        "agent_calls": len(calls),
        "seconds": round(time.time() - start, 1),
    }}


def _selftest():
    ok = "SUPPORTED | a\nSUPPORTED | b\nUNSUPPORTED | c | no source"
    bad = "UNSUPPORTED | a | x\nUNSUPPORTED | b | y\nSUPPORTED | c"
    assert route_after_check({"checks": ok, "retries": 0}) == "write"
    assert route_after_check({"checks": bad, "retries": 0}) == "replan"
    assert route_after_check({"checks": bad, "retries": MAX_RETRIES}) == "write"  # loop is capped
    assert route_after_check({"checks": "", "retries": 0}) == "write"  # garbage in -> don't loop
    assert len(fan_out({"sub_questions": ["q1", "q2"]})) == 2
    build_graph()  # wiring compiles
    print("selftest ok")


async def _cli(question: str):
    async for e in run(question):
        if e["kind"] == "done":
            print("\n" + e["text"] + "\n", e["stats"])
        else:
            print(f"[{e['agent']}] {e['kind']}: {e['text'][:160]}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
    else:
        asyncio.run(_cli(" ".join(sys.argv[1:]) or prompts.EXAMPLES[1]))
