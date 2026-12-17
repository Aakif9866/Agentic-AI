"""API Lab UI: one tab per Messages API mechanic. Every button makes a real call.

Run:  uv run streamlit run app.py
"""

import html

import streamlit as st

import klyro
import lab

klyro.setup("API", "Lab",
            "Poke the Claude Messages API and watch what really comes back: stop reasons, raw streaming events, "
            "cache hits, batches, token counting, thinking, errors and vision. Haiku 5.5, fractions of a cent per click.",
            "🧪")

ss = st.session_state
ss.setdefault("res", {})


def lesson(text: str, tone: str = "violet"):
    st.markdown(f'<div class="card tone-{tone}">💡 {text}</div>', unsafe_allow_html=True)


def run_button(key: str, label: str = "Run"):
    return st.button(label, key=f"btn_{key}", type="primary")


tabs = st.tabs(["Stop reasons", "Streaming", "Prompt caching", "Batches", "Count tokens",
                "Thinking", "Errors & retries", "Vision / PDF"])

# 1 ─ stop reasons
with tabs[0]:
    lesson("Your code branches on <code>stop_reason</code> after <b>every</b> call. "
           "Here we trigger four of them on purpose.")
    if run_button("stop"):
        with st.spinner("4 calls…"):
            ss.res["stop"] = lab.stop_reasons()
    for row in ss.res.get("stop", []):
        ok = "✅" if row["got"] == row["expected"] else "❌"
        with st.container(key=f"card_stop_{row['expected']}"):
            st.markdown(f"#### {ok} `{row['got']}`")
            st.caption(row["lesson"])
            l, r = st.columns(2)
            l.markdown("**Request**")
            l.json(row["request"], expanded=False)
            r.markdown("**Response**")
            r.json({k: row[k] for k in ("stop_sequence", "content_types", "text", "tool_calls")})

# 2 ─ streaming
with tabs[1]:
    lesson("<code>stream=True</code> sends Server-Sent Events. The order is "
           "<code>message_start → (content_block_start → deltas → content_block_stop)×N → message_delta → message_stop</code>. "
           "Tool arguments arrive as <b>partial JSON</b>: buffer them and parse at <code>content_block_stop</code>.", "cyan")
    if run_button("stream"):
        box, rows = st.empty(), []

        def show(t, d):
            tone = {"message_start": "violet", "message_stop": "violet", "message_delta": "pink"}.get(
                t, "amber" if "input_json" in t else "cyan" if "text" in t else "slate")
            rows.append(klyro.event(t, d, tone, 200))
            box.markdown("".join(rows), unsafe_allow_html=True)

        ss.res["stream"] = {"summary": lab.streaming(show), "rows": rows}
    elif "stream" in ss.res:
        st.markdown("".join(ss.res["stream"]["rows"]), unsafe_allow_html=True)
    if "stream" in ss.res:
        st.json(ss.res["stream"]["summary"])

# 3 ─ caching
with tabs[2]:
    lesson("The prefix is <b>all 24 course READMEs</b> (~40K tokens) with "
           "<code>cache_control: {type: 'ephemeral'}</code> on it. Call 1 writes the cache, call 2 reads it, and "
           "call 3 puts a timestamp <i>before</i> the breakpoint, which breaks it.", "emerald")
    if run_button("cache", "Run 3 calls"):
        with st.spinner("3 calls with a 40K-token prefix…"):
            ss.res["cache"] = lab.caching()
    for row in ss.res.get("cache", []):
        u = row["usage"]
        st.markdown(f"**{row['call']}**")
        m = st.columns(4)
        m[0].metric("cache write", f"{u['cache_creation_input_tokens'] or 0:,}")
        m[1].metric("cache read", f"{u['cache_read_input_tokens'] or 0:,}")
        m[2].metric("uncached input", f"{u['input_tokens']:,}")
        m[3].metric("output", f"{u['output_tokens']:,}")
        st.caption(row["lesson"])

# 4 ─ batches
with tabs[3]:
    lesson("Message Batches: <b>50% cheaper</b>, asynchronous (usually minutes, up to 24 h). Results come back "
           "<b>in any order</b>, so match them by <code>custom_id</code>. Never use it for anything a user is waiting on.", "amber")
    c1, c2 = st.columns(2)
    if c1.button("Submit 5 reviews", type="primary"):
        ss.batch_id = lab.batch_submit()
    if ss.get("batch_id") and c2.button("Check status"):
        ss.res["batch"] = lab.batch_status(ss.batch_id)
    if ss.get("batch_id"):
        st.caption(f"Batch id: `{ss.batch_id}`")
    if b := ss.res.get("batch"):
        st.markdown(f"**Status:** `{b['processing_status']}` · {b['request_counts']}")
        if "results" in b:
            st.table(b["results"])
        else:
            st.caption("Still processing. Click 'Check status' again in a minute.")

# 5 ─ count tokens
with tabs[4]:
    lesson("<code>POST /v1/messages/count_tokens</code> is free and generates nothing. Use it to check "
           "limits and estimate cost before sending.", "cyan")
    text = st.text_area("Text to count", "Explain prompt caching to a beginner in three sentences.")
    if run_button("count"):
        ss.res["count"] = lab.count_tokens(text)
    if r := ss.res.get("count"):
        m = st.columns(2)
        m[0].metric("count_tokens said", r["count_tokens_said"])
        m[1].metric("real usage.input_tokens", r["real_input_tokens"])

# 6 ─ thinking
with tabs[5]:
    lesson("Current models use <b>adaptive</b> thinking: <code>thinking={type: 'adaptive'}</code> plus "
           "<code>output_config.effort</code>. The model decides whether and how much to think. The old "
           "<code>budget_tokens</code> style returns a <b>400</b> on Haiku 5.5. We try it to prove it.", "pink")
    effort = st.segmented_control("effort", ["low", "medium", "high"], default="high")
    if run_button("think"):
        with st.spinner("Thinking…"):
            ss.res["think"] = lab.thinking(effort or "high")
    if r := ss.res.get("think"):
        m = st.columns(3)
        m[0].metric("content blocks", " + ".join(r["content_types"]))
        m[1].metric("output tokens (incl. thinking)", r["usage"]["output_tokens"])
        m[2].metric("effort", r["effort"])
        with st.expander("Thinking summary (display: 'summarized')", expanded=True):
            st.write(r["thinking_summary"] or "_The model chose not to think. Try a higher effort._")
        with st.container(key="card_think"):
            st.markdown(r["answer"])
        st.error(f"budget_tokens attempt → {r['old_style_budget_tokens'][:220]}")

# 7 ─ errors
with tabs[6]:
    lesson("Catch errors <b>most specific first</b>. 4xx means fix your request and don't retry (except 429). "
           "429/5xx/529/network errors mean retry with backoff. The SDK already retries those twice by default "
           "(<code>max_retries</code>).", "red")
    if run_button("err", "Provoke 4 errors"):
        with st.spinner("Breaking things on purpose…"):
            ss.res["err"] = lab.errors()
    if r := ss.res.get("err"):
        st.table([{k: str(v) for k, v in row.items()} for row in r])

# 8 ─ vision
with tabs[7]:
    lesson("Images and PDFs go in as content blocks <b>before</b> your question. Image cost ≈ width×height/750 "
           "tokens, so resize big photos first.", "violet")
    up = st.file_uploader("Upload an image (PNG/JPG/GIF/WebP) or a PDF", type=["png", "jpg", "jpeg", "gif", "webp", "pdf"])
    question = st.text_input("Question", "What is in this file? Summarise it in 3 bullets.")
    if up and run_button("vision"):
        mt = "image/jpeg" if up.type == "image/jpg" else up.type
        with st.spinner("Reading the file…"):
            ss.res["vision"] = lab.vision(up.getvalue(), mt, question)
    if r := ss.res.get("vision"):
        st.metric("input tokens", f"{r['usage']['input_tokens']:,}")
        with st.container(key="card_vision"):
            st.markdown(r["answer"])
