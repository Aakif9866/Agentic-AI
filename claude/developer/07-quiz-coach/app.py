"""Streamlit UI for the Exam Quiz Coach. Every step shows which agent pattern it uses.

Run:  uv run streamlit run app.py
"""

import html

import streamlit as st

import coach
import klyro

klyro.setup("Quiz", "Coach",
            "Quizzes you on <b>this course's</b> chapter notes and remembers what you get wrong. "
            "Every step is labelled with the agent pattern from chapter 07 that powers it.", "🎓")

st.markdown("""<style>
.badges{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 10px;}
.pring{--p:0;width:46px;height:46px;border-radius:50%;flex:none;display:grid;place-items:center;
  background:conic-gradient(var(--c) calc(var(--p)*1%), var(--surface-2) 0);}
.pring span{width:36px;height:36px;border-radius:50%;background:var(--surface);display:grid;place-items:center;
  font-size:.7rem;font-weight:700;color:var(--heading);}
.mrow{display:flex;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--border);font-size:.82rem;}
.mrow small{color:var(--muted);display:block;}
.big{font-size:1.05rem;color:var(--heading);line-height:1.55;}
section[data-testid="stSidebar"]{background:var(--surface);border-right:1px solid var(--border);}
</style>""", unsafe_allow_html=True)

PATTERN_TONE = {"PLANNING": "violet", "MEMORY": "emerald", "HUMAN-IN-THE-LOOP": "amber",
                "CONTEXT MGMT": "cyan", "STRUCTURED OUTPUT": "pink", "REFLECTION": "violet"}


def badges(*names):
    chips = "".join(f'<span class="chip tone-{PATTERN_TONE[n]}">{n}</span>' for n in names)
    st.markdown(f'<div class="badges">{chips}</div>', unsafe_allow_html=True)


ss = st.session_state
ss.setdefault("mem", coach.load_memory())
ss.setdefault("plan", None)       # {"chapters": [...], "why": ...} from the planner
ss.setdefault("queue", [])        # approved chapters still to quiz
ss.setdefault("q", None)          # current question
ss.setdefault("result", None)     # grade of current question
ss.setdefault("chat", [])         # tutor chat for current question
chapters = coach.chapters()

# --- Sidebar: MEMORY ----------------------------------------------------------
with st.sidebar:
    st.markdown("### 🧠 Memory")
    badges("MEMORY")
    st.caption("Saved in memory.json. It survives restarts. Only a short summary goes into prompts.")
    rows = []
    for num, (title, _) in chapters.items():
        m = coach.mastery(ss.mem, num)
        if m is None:
            continue
        tone = "emerald" if m >= 0.8 else "amber" if m >= 0.5 else "red"
        miss = ss.mem["chapters"][num]["misses"]
        rows.append(f'<div class="mrow tone-{tone}"><div class="pring" style="--p:{m*100:.0f}"><span>{m:.0%}</span></div>'
                    f'<div><b>{num} · {html.escape(title)}</b><small>{ss.mem["chapters"][num]["asked"]} asked'
                    + (f' · weak: {html.escape(miss[-1])}' if miss else "") + "</small></div></div>")
    st.markdown("".join(rows) or "<small>Nothing yet. Answer a question!</small>", unsafe_allow_html=True)
    st.divider()
    st.metric("Claude calls this session", coach.USAGE["calls"])
    st.metric("Spent this session", f"${coach.cost():.4f}")
    if st.button("Reset memory"):
        ss.mem = {"chapters": {}}
        coach.save_memory(ss.mem)
        st.rerun()

# --- Step 1: PLANNING + HUMAN-IN-THE-LOOP -------------------------------------
st.markdown("### 1 · Plan the session")
badges("PLANNING", "MEMORY", "STRUCTURED OUTPUT")
if st.button("Make a plan", type="primary" if not ss.plan else "secondary"):
    with st.spinner("Planning from your memory…"):
        ss.plan, ss.queue, ss.q, ss.result = coach.make_plan(ss.mem), [], None, None
        ss.plan["chapters"] = [c for c in ss.plan["chapters"] if c in chapters]
if ss.plan and not ss.queue and not ss.q:
    st.markdown(f'<div class="card tone-violet"><b>Proposed:</b> '
                f'{", ".join(f"{c} {chapters[c][0]}" for c in ss.plan["chapters"])}<br>'
                f'<small>{html.escape(ss.plan["why"])}</small></div>', unsafe_allow_html=True)
    badges("HUMAN-IN-THE-LOOP")
    picked = st.multiselect("Approve or edit the plan before anything runs", list(chapters),
                            default=ss.plan["chapters"], format_func=lambda n: f"{n} · {chapters[n][0]}")
    if st.button("Approve plan", type="primary", disabled=not picked):
        ss.queue = list(picked)
        st.rerun()

# --- Step 2: question -> answer -> grade ---------------------------------------
if ss.queue and not ss.q:
    with st.spinner(f"Writing a question on chapter {ss.queue[0]} and having an editor check it…"):
        ss.q, ss.result, ss.chat = coach.next_question(ss.queue[0], ss.mem), None, []

if ss.q:
    q = ss.q
    st.markdown(f"### 2 · Question on chapter {q['chapter']} · {chapters[q['chapter']][0]}")
    badges("CONTEXT MGMT", "REFLECTION", "STRUCTURED OUTPUT")
    rejected = [t for t in q["reflection"] if not t["ok"]]
    st.markdown(f'<div class="card tone-cyan"><div class="big">{html.escape(q["question"])}</div></div>',
                unsafe_allow_html=True)
    with st.expander("🔍 Reflection: " + (f"the editor rejected draft 1, so it was regenerated" if rejected
                                          else "the editor approved the first draft")):
        for t in q["reflection"]:
            st.markdown(f"**Attempt {t['attempt']}:** {'✅ ok' if t['ok'] else '❌ rejected'} {t['problem']}")
        st.caption(f"Context: only chapter {q['chapter']}'s notes were loaded "
                   f"({len(coach.load_chapter(q['chapter'])):,} chars), not the whole course.")

    if not ss.result:
        answer = st.text_area("Your answer", key=f"ans_{q['chapter']}_{len(ss.queue)}", height=110)
        if st.button("Submit answer", type="primary", disabled=not answer.strip()):
            with st.spinner("Grading…"):
                ss.result, ss.answer = coach.grade(q, answer), answer
                coach.save_memory(coach.record(ss.mem, q["chapter"], ss.result["score"], ss.result["missed_concept"]))
            st.rerun()
    else:
        r = ss.result
        tone = "emerald" if r["score"] >= 0.8 else "amber" if r["score"] >= 0.5 else "red"
        badges("STRUCTURED OUTPUT", "MEMORY")
        st.markdown(f'<div class="card tone-{tone}"><div class="mrow tone-{tone}" style="border:0">'
                    f'<div class="pring" style="--p:{r["score"]*100:.0f}"><span>{r["score"]:.0%}</span></div>'
                    f'<div><b>{html.escape(r["feedback"])}</b><small>Key: {html.escape(q["answer_key"])}</small>'
                    + (f'<small>Saved to memory as weak: {html.escape(r["missed_concept"])}</small>'
                       if r["missed_concept"] and r["score"] < 0.8 else "")
                    + "</div></div></div>", unsafe_allow_html=True)

        # Tutor chat: CONTEXT MANAGEMENT via trim_history
        with st.expander("💬 Ask the tutor about this question"):
            badges("CONTEXT MGMT")
            for m in ss.chat:
                st.markdown(f"**{'You' if m['role'] == 'user' else 'Tutor'}:** {m['content']}")
            ask = st.text_input("Follow-up question", key=f"ask_{len(ss.chat)}")
            if st.button("Ask") and ask.strip():
                ss.chat.append({"role": "user", "content": ask})
                with st.spinner("…"):
                    ss.chat.append({"role": "assistant", "content": coach.tutor(q, ss.chat, ss.get("answer", ""), ss.result)})
                st.rerun()
            if ss.chat:
                full = sum(len(m["content"]) for m in ss.chat)
                sent = sum(len(m["content"]) for m in coach.trim_history(ss.chat))
                st.caption(f"History: {len(ss.chat)} messages ({full:,} chars). Sent to Claude: "
                           f"{len(coach.trim_history(ss.chat))} messages ({sent:,} chars). trim_history keeps the last 4.")

        left = ss.queue[1:]
        if st.button(f"Next question ({len(left)} left in plan)" if left else "Finish session", type="primary"):
            ss.queue, ss.q, ss.result = left, None, None
            if not left:
                ss.plan = None
            st.rerun()

if not ss.plan and not ss.q:
    st.markdown('<div class="card tone-violet">👉 Click <b>Make a plan</b>. The coach reads your memory and '
                'proposes which chapters to quiz.</div>', unsafe_allow_html=True)
