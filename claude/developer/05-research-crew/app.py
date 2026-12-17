"""Streamlit playground: run the same research crew two ways and compare.

Run:  uv run streamlit run app.py
"""

import asyncio
import html

import streamlit as st

import crew_graph
import crew_sdk
import prompts

st.set_page_config(page_title="Research Crew", page_icon="🔎", layout="wide")

# --- Klyro (Spectrum vibe): pitch black, colourful accents, borders over shadows ---
st.markdown("""
<style>
:root{
  --bg:#000; --surface:#0a0a0a; --surface-2:#151515; --border:rgba(255,255,255,.10);
  --text:#e5e7eb; --heading:#fff; --muted:#9ca3af;
  --violet:#c084fc; --cyan:#22d3ee; --amber:#fbbf24; --pink:#f472b6; --emerald:#34d399; --slate:#94a3b8;
  --grad:linear-gradient(90deg,#6d28d9,#be185d);          /* deep: white text sits on it */
  --bright:linear-gradient(90deg,#c084fc,#f472b6,#22d3ee); /* bright: strips & glow only */
}
.stApp{background:var(--bg); color:var(--text);}
.stApp::before{content:"";position:fixed;inset:0 0 auto 0;height:4px;background:var(--bright);z-index:1000;}
header[data-testid="stHeader"]{background:transparent;}
.block-container{max-width:1240px;padding-top:2.5rem;}

.hero{position:relative;overflow:hidden;background:var(--surface);border:1px solid var(--border);
  border-radius:28px 0 28px 0;padding:28px 32px;margin-bottom:24px;}
.hero::after{content:"";position:absolute;right:-60px;top:-60px;width:260px;height:260px;
  background:var(--bright);filter:blur(70px);opacity:.28;pointer-events:none;}
.hero h1{font-size:2.1rem;font-weight:800;color:var(--heading);margin:0 0 6px;}
@media (min-width:1024px){.hero h1{font-size:3.4rem;}}
.grad-word{background:var(--bright);-webkit-background-clip:text;background-clip:text;color:transparent;}
.hero p{color:var(--muted);margin:0;max-width:720px;}

.lane{background:var(--surface);border:1px solid var(--border);border-radius:20px 0 20px 0;
  padding:16px 18px 6px;margin-bottom:14px;
  background-image:var(--g);background-size:100% 3px;background-repeat:no-repeat;background-position:top;}
.lane h3{margin:0;color:var(--heading);font-size:1.15rem;}
.lane small{color:var(--muted);}
.lane.a{--g:linear-gradient(90deg,#c084fc,#f472b6);} .lane.b{--g:linear-gradient(90deg,#22d3ee,#34d399);}

.ev{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:1px solid var(--border);}
.chip{flex:none;font-size:.72rem;font-weight:700;letter-spacing:.02em;padding:2px 9px;
  border:1px solid currentColor;border-radius:10px 0 10px 0;color:var(--c);}
.ev .t{font-size:.86rem;color:var(--text);white-space:pre-wrap;word-break:break-word;}
.ev details summary{cursor:pointer;color:var(--muted);font-size:.78rem;}
.r-orchestrator,.r-planner{--c:var(--violet);} .r-researcher,.r-general-purpose{--c:var(--cyan);}
.r-fact-checker{--c:var(--amber);} .r-writer{--c:var(--pink);} .r-router{--c:var(--emerald);} .r-agent{--c:var(--slate);}

[class*="st-key-brief"]{background:var(--surface);border:1px solid var(--border);border-radius:20px 0 20px 0;
  padding:18px 20px;background-image:var(--bright);background-size:100% 3px;background-repeat:no-repeat;}
[data-testid="stMetric"]{background:var(--surface-2);border:1px solid var(--border);border-radius:14px 0 14px 0;padding:10px 12px;}
[data-testid="stMetricLabel"] p{color:var(--muted);}

.stButton>button[kind="primary"]{background:var(--grad);border:0;color:#fff;font-weight:700;
  border-radius:14px 0 14px 0;transition:transform .15s ease-out,filter .15s;}
.stButton>button[kind="primary"]:hover{filter:brightness(1.15);}
.stButton>button[kind="primary"]:active{transform:scale(.96);}
@media (prefers-reduced-motion:no-preference){
  .ev{animation:fadeUp .3s ease-out both;}
  @keyframes fadeUp{from{opacity:0;transform:translateY(6px);}to{opacity:1;transform:none;}}
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>Research <span class="grad-word">Crew</span></h1>
  <p>One question, two multi-agent architectures. <b>A</b>: the model decides who works next
  (Claude Agent SDK sub-agents). <b>B</b>: your code decides (a LangGraph graph).
  Same prompts, same cheap model (Haiku 5.5). Watch how they differ.</p>
</div>
""", unsafe_allow_html=True)

LANES = {
    "A": ("a", "A · Model decides", "Claude Agent SDK: orchestrator + sub-agents", crew_sdk.run),
    "B": ("b", "B · Code decides", "LangGraph: StateGraph + Send + conditional edge", crew_graph.run),
}

# --- Inputs ---------------------------------------------------------------------
if "q" not in st.session_state:
    st.session_state.q = prompts.EXAMPLES[0]


def _pick():
    if st.session_state.example:
        st.session_state.q = st.session_state.example


st.pills("Try an example", prompts.EXAMPLES, key="example", on_change=_pick)
question = st.text_area("Your question", key="q", height=80)
c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
mode = c1.segmented_control("Run", ["A", "B", "Both side by side"], default="Both side by side")
go = c2.button("Run the crew", type="primary", use_container_width=True)
st.caption("Each run costs real money (roughly $0.02–0.15, mostly web-search fees). Both versions have hard caps.")


# --- Rendering ------------------------------------------------------------------
def event_html(e: dict) -> str:
    text = e["text"]
    short = html.escape(text[:220])
    more = f"<details><summary>show all</summary>{html.escape(text)}</details>" if len(text) > 220 else ""
    return (f'<div class="ev r-{e["agent"]}"><span class="chip">{html.escape(e["agent"])}</span>'
            f'<div class="t">{short}{more}</div></div>')


def show_result(lane: str, result: dict):
    s = result["stats"]
    m = st.columns(4)
    m[0].metric("Cost", f"${s['cost_usd']:.3f}")
    m[1].metric("Tokens", f"{s['tokens']:,}")
    m[2].metric("Agent calls", s["agent_calls"])
    m[3].metric("Seconds", s["seconds"])
    with st.container(key=f"brief_{lane}"):
        st.markdown(result["text"])


async def run_lane(lane: str, q: str, timeline, out):
    _, _, _, runner = LANES[lane]
    rows = []
    try:
        async for e in runner(q):
            if e["kind"] == "done":
                st.session_state.results[lane] = {**e, "timeline": rows}
                with out.container():
                    show_result(lane, e)
            else:
                rows.append(event_html(e))
                timeline.markdown("".join(rows), unsafe_allow_html=True)
    except Exception as ex:  # show the error in its lane instead of killing the other one
        out.error(f"{type(ex).__name__}: {ex}")


lanes = ["A", "B"] if mode == "Both side by side" else [mode or "A"]
cols = st.columns(len(lanes), gap="large")
slots = {}
for lane, col in zip(lanes, cols):
    css, title, sub, _ = LANES[lane]
    with col:
        st.markdown(f'<div class="lane {css}"><h3>{title}</h3><small>{sub}</small></div>', unsafe_allow_html=True)
        slots[lane] = (st.empty(), st.empty())

if go and question.strip():
    st.session_state.results = {}

    async def main():  # both lanes run at the same time
        await asyncio.gather(*(run_lane(l, question.strip(), *slots[l]) for l in lanes))

    with st.spinner("Crew at work…"):
        asyncio.run(main())
else:  # re-show the last run after any widget click
    for lane in lanes:
        if r := st.session_state.get("results", {}).get(lane):
            timeline, out = slots[lane]
            timeline.markdown("".join(r["timeline"]), unsafe_allow_html=True)
            with out.container():
                show_result(lane, r)

# --- Compare panel --------------------------------------------------------------
res = st.session_state.get("results", {})
if len(lanes) == 2 and "A" in res and "B" in res:
    a, b = res["A"]["stats"], res["B"]["stats"]
    st.markdown("### Side-by-side")
    st.table({
        "": ["Who chose the next step", "Cost (USD)", "Tokens", "Web searches", "Agent calls", "Seconds"],
        "A · Model decides": ["the orchestrator LLM", f"{a['cost_usd']:.3f}", f"{a['tokens']:,}",
                              str(a["web_searches"]), str(a["agent_calls"]), str(a["seconds"])],
        "B · Code decides": ["route_after_check() in Python", f"{b['cost_usd']:.3f}", f"{b['tokens']:,}",
                             str(b["web_searches"]), str(b["agent_calls"]), str(b["seconds"])],
    })
    st.caption("Run it twice: A's path usually changes between runs, while B always follows the same graph. "
               "That is the trade-off: flexibility vs predictability.")
