"""Claude cost calculator. Pure maths, NO API calls, completely free.

  uv run streamlit run calc.py        # the calculator page
  uv run python calc.py --selftest    # check the maths
"""

import sys

# $ per 1M tokens (Anthropic first-party prices, prompts under 100K tokens; check the pricing page for updates)
MODELS = {
    "Haiku 5.5": (0.10, 0.50),
    "Sonnet 5.5": (2.00, 10.00),
    "Opus 5.5": (4.00, 20.00),
}
CACHE_WRITE, CACHE_READ, BATCH = 1.25, 0.10, 0.50  # multipliers on the input price (5-min cache)
SEARCH_FEE = 10 / 1000  # $ per web search


def cost(model: str, calls: int, prefix: int, fresh_in: int, out: int,
         cache: bool = False, batch: bool = False, searches: int = 0) -> float:
    """Total $ for `calls` requests that share a `prefix` (system prompt / docs) and each add
    `fresh_in` new input tokens and produce `out` output tokens."""
    pin, pout = (p / 1e6 for p in MODELS[model])
    if cache and calls > 0:  # first call writes the cache, the rest read it
        prefix_cost = prefix * pin * (CACHE_WRITE + CACHE_READ * (calls - 1))
    else:
        prefix_cost = prefix * pin * calls
    total = prefix_cost + calls * (fresh_in * pin + out * pout)
    if batch:
        total *= BATCH  # batch discount stacks with caching
    return total + searches * SEARCH_FEE


def ui():
    import streamlit as st

    st.set_page_config(page_title="Cost Calculator", page_icon="💰", layout="wide")
    st.markdown("""<style>
    :root{--bg:#000;--surface:#0a0a0a;--border:rgba(255,255,255,.1);--muted:#9ca3af;
      --bright:linear-gradient(90deg,#c084fc,#f472b6,#22d3ee);}
    .stApp{background:var(--bg);} .stApp::before{content:"";position:fixed;inset:0 0 auto 0;height:4px;background:var(--bright);z-index:9;}
    .block-container{max-width:1100px;padding-top:2.5rem;}
    h1 span{background:var(--bright);-webkit-background-clip:text;background-clip:text;color:transparent;}
    [data-testid="stMetric"]{background:var(--surface);border:1px solid var(--border);border-radius:14px 0 14px 0;padding:10px 12px;}
    </style>""", unsafe_allow_html=True)
    st.markdown("# Cost <span>Calculator</span>", unsafe_allow_html=True)
    st.caption("Plan what a feature costs **before** you call the API. Pure maths, so this page spends nothing.")

    presets = {
        "Custom": None,
        "Support bot: 6K-token policy, 1,000 chats": ("Haiku 5.5", 1000, 6000, 200, 300, 0),
        "Ch 05 research crew run (with web search)": ("Haiku 5.5", 9, 2000, 15000, 500, 9),
        "Ch 07 quiz question (5 calls)": ("Haiku 5.5", 5, 0, 2500, 250, 0),
        "Classify 80,000 reviews overnight": ("Haiku 5.5", 80000, 300, 100, 5, 0),
    }
    pick = st.selectbox("Start from a preset", list(presets))
    d = presets[pick] or ("Haiku 5.5", 100, 2000, 500, 300, 0)

    c1, c2, c3 = st.columns(3)
    model = c1.selectbox("Model", list(MODELS), index=list(MODELS).index(d[0]))
    calls = c1.number_input("Number of calls", 1, 10_000_000, d[1], step=1)
    prefix = c2.number_input("Shared prefix tokens (system prompt, docs)", 0, 1_000_000, d[2], step=500)
    fresh = c2.number_input("New input tokens per call", 0, 1_000_000, d[3], step=100)
    out = c3.number_input("Output tokens per call", 0, 128_000, d[4], step=50)
    searches = c3.number_input("Web searches (total)", 0, 100_000, d[5])
    t1, t2, t3 = st.columns(3)
    cache = t1.toggle("Prompt caching", value=pick.startswith("Support"))
    batch = t2.toggle("Batches API (async, 50% off)", value=pick.startswith("Classify"))
    budget = t3.number_input("My API budget ($)", 0.0, 10_000.0, 4.0, step=1.0)

    total = cost(model, calls, prefix, fresh, out, cache, batch, searches)
    m = st.columns(3)
    m[0].metric("Total cost", f"${total:,.4f}")
    m[1].metric("Per call", f"${total / calls:,.6f}")
    m[2].metric("Share of my budget", f"{total / budget:.1%}" if budget else "-")

    st.markdown("#### Same job, different choices")
    rows = []
    for name in MODELS:
        rows.append({"model": name,
                     "plain": f"${cost(name, calls, prefix, fresh, out, False, False, searches):,.4f}",
                     "+ cache": f"${cost(name, calls, prefix, fresh, out, True, False, searches):,.4f}",
                     "+ batch": f"${cost(name, calls, prefix, fresh, out, False, True, searches):,.4f}",
                     "+ cache + batch": f"${cost(name, calls, prefix, fresh, out, True, True, searches):,.4f}"})
    st.table(rows)
    st.caption("Cache: write costs 1.25x input once, then reads cost 0.1x. Batch halves everything (offline only). "
               "Web search: $10 per 1,000. Streaming changes the speed you feel, not the cost.")


def _selftest():
    # 1M input + 1M output on Haiku = $0.10 + $0.50
    assert abs(cost("Haiku 5.5", 1, 0, 1_000_000, 1_000_000) - 0.60) < 1e-9
    # README example: 10K cached prefix x 1,000 calls, cache saves ~90%
    plain = cost("Sonnet 5.5", 1000, 10_000, 0, 0)
    cached = cost("Sonnet 5.5", 1000, 10_000, 0, 0, cache=True)
    assert 0.89 < 1 - cached / plain < 0.91, cached / plain
    # batch halves token cost but not search fees
    assert abs(cost("Opus 5.5", 1, 0, 1000, 0, batch=True, searches=1) - (1000 * 4e-6 * 0.5 + 0.01)) < 1e-12
    print("selftest ok")


if __name__ == "__main__":  # streamlit runs the file as __main__ too; a plain `import calc` skips this
    if "--selftest" in sys.argv:
        _selftest()
    else:
        ui()
