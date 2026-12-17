"""Streamlit playground: the same expense agent, hand-written loop vs Agent SDK.

Run:  uv run streamlit run app.py
"""

import asyncio
import json
from pathlib import Path

import streamlit as st

import agent_sdk
import klyro
import loop_raw
import tools

klyro.setup("Expense", "Analyst",
            "Ask about a sample bank statement (Oct–Nov 2026). <b>Raw loop</b>: we wrote the agent loop by hand on "
            "the Messages API. <b>Agent SDK</b>: Claude Code's harness runs the loop for us. Same tools, same model (Haiku 5.5).",
            "💸")

if "q" not in st.session_state:
    st.session_state.q = tools.EXAMPLES[0]
    st.session_state.lanes = {}  # lane -> {"rows": [...html], "done": event|None, "pending": event|None}


def _pick():
    if st.session_state.example:
        st.session_state.q = st.session_state.example


st.pills("Try an example (the last two show error recovery and human approval)", tools.EXAMPLES,
         key="example", on_change=_pick)
question = st.text_area("Your question", key="q", height=70)
c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
mode = c1.segmented_control("Run", ["Raw loop", "Agent SDK", "Both"], default="Both")
sdk_ok = c2.toggle("Agent SDK may save reports", value=False,
                   help="The SDK asks a can_use_tool callback before save_report. Here the callback answers with this "
                        "switch; in the terminal (agent_sdk.py) it really asks you.")
go = c3.button("Run agent", type="primary", use_container_width=True)
with st.expander("📄 The data the agent can see (data/transactions.csv, messy rows included)"):
    st.code(tools.DATA.read_text(), language="text")


# --- rendering ------------------------------------------------------------------
def render_event(e: dict, rows: list):
    if e["kind"] == "tool":
        if not rows or f'turn {e["turn"]}' not in rows[-1]:
            label = f'turn {e["turn"]}' + (" · tools called in parallel" if e.get("parallel") else "")
            rows.append(f'<div class="turn">{label}</div>')
        tone = "red" if e["is_error"] else ("amber" if e["name"] in tools.RISKY else "cyan")
        args = json.dumps(e["input"], ensure_ascii=False)
        rows.append(klyro.event(("is_error · " if e["is_error"] else "") + e["name"],
                                f"{args}\n→ {e['output']}", tone))
    elif e["kind"] == "text":
        rows.append(klyro.event("claude", e["text"], "violet", 160))


def show_done(lane: str, e: dict):
    s = e["stats"]
    m = st.columns(4)
    m[0].metric("Cost", f"${s['cost_usd']:.4f}")
    m[1].metric("Turns", s["turns"])
    m[2].metric("Tool calls", s["tool_calls"])
    m[3].metric("Tokens", f"{s['in'] + s['out']:,}")
    with st.container(key=f"card_{lane}"):
        st.markdown(e["text"] or "_(no text)_")


def consume_raw(gen, state: dict, box):
    for e in gen:
        if e["kind"] == "needs_approval":
            state["pending"] = e
            break
        if e["kind"] == "done":
            state["done"] = e
        else:
            render_event(e, state["rows"])
            box.markdown("".join(state["rows"]), unsafe_allow_html=True)


async def consume_sdk(q: str, state: dict, box, allow: bool):
    async def approver(_name, _args):
        return allow

    async for e in agent_sdk.run(q, approver):
        if e["kind"] == "done":
            state["done"] = e
        else:
            render_event(e, state["rows"])
            box.markdown("".join(state["rows"]), unsafe_allow_html=True)


# --- layout ---------------------------------------------------------------------
LANES = {"Raw loop": ("raw", "Raw loop · you write it", "anthropic SDK · while stop_reason == 'tool_use'", "violet"),
         "Agent SDK": ("sdk", "Agent SDK · it runs for you", "claude-agent-sdk · @tool + can_use_tool", "cyan")}
active = ["Raw loop", "Agent SDK"] if mode == "Both" else [mode or "Raw loop"]
cols = st.columns(len(active), gap="large")
boxes = {}
for name, col in zip(active, cols):
    key, title, sub, tone = LANES[name]
    with col:
        klyro.lane(title, sub, tone)
        boxes[key] = (st.empty(), st.container())

if go and question.strip():
    st.session_state.lanes = {LANES[n][0]: {"rows": [], "done": None, "pending": None} for n in active}
    with st.spinner("Agent working…"):
        for n in active:  # one after the other: easy to follow, ~10 s each
            key = LANES[n][0]
            state, (box, _) = st.session_state.lanes[key], boxes[key]
            try:
                if key == "raw":
                    consume_raw(loop_raw.run(question.strip()), state, box)
                else:
                    asyncio.run(consume_sdk(question.strip(), state, box, sdk_ok))
            except Exception as ex:
                state["done"] = None
                state["rows"].append(klyro.event("error", f"{type(ex).__name__}: {ex}", "red"))

# Approval resume for the raw loop (a button click = a Streamlit rerun, so the loop
# must be resumable from saved `messages`: that's the whole lesson).
for key, (box, below) in boxes.items():
    state = st.session_state.lanes.get(key)
    if not state:
        continue
    box.markdown("".join(state["rows"]), unsafe_allow_html=True)
    with below:
        if key == "raw" and state["pending"]:
            p = state["pending"]
            st.markdown(f'<div class="card tone-amber"><b>⏸ Paused: Claude wants to run <code>{p["tool"]}</code></b>'
                        f'<br><small>Nothing has been written yet. The loop is frozen in <code>messages</code> '
                        f'({len(p["messages"])} messages saved in session state).</small></div>', unsafe_allow_html=True)
            with st.expander("What it wants to save"):
                st.markdown(p["input"].get("markdown", ""))
            a, r = st.columns(2)
            decision = True if a.button("Approve", type="primary", use_container_width=True) else \
                False if r.button("Reject", use_container_width=True) else None
            if decision is not None:
                state["pending"] = None
                with st.spinner("Resuming the loop…"):
                    consume_raw(loop_raw.run(messages=p["messages"], stats=p["stats"], decision=decision), state, box)
                st.rerun()
        elif state["done"]:
            show_done(key, state["done"])

# --- why it matters ---------------------------------------------------------------
if any(s.get("done") for s in st.session_state.lanes.values()):
    def code_lines(path: str) -> int:
        return sum(1 for l in Path(path).read_text().splitlines()
                   if l.strip() and not l.strip().startswith(("#", '"', "'")))
    st.markdown("### What each version cost you to write")
    st.table({"": ["Lines of agent code (excl. tools.py)", "Loop, history, tool dispatch", "Approval gate",
                   "Built-in extras"],
              "Raw loop": [str(code_lines(loop_raw.__file__)), "you write it", "you pause/resume `messages`",
                           "none"],
              "Agent SDK": [str(code_lines(agent_sdk.__file__)), "the SDK", "a `can_use_tool` callback",
                            "permissions, hooks, sub-agents, compaction, MCP"]})
    reports = sorted((tools.REPORTS).glob("*.md")) if tools.REPORTS.exists() else []
    if reports:
        st.caption("Saved reports: " + ", ".join(r.name for r in reports))
