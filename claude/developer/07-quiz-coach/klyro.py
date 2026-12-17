"""Klyro (Spectrum vibe) look for Streamlit: pitch black, colourful accents,
opposite-corner cards, borders over shadows, gradient only on title + primary button."""

import html

import streamlit as st

CSS = """
<style>
:root{
  --bg:#000; --surface:#0a0a0a; --surface-2:#151515; --border:rgba(255,255,255,.10);
  --text:#e5e7eb; --heading:#fff; --muted:#9ca3af;
  --violet:#c084fc; --cyan:#22d3ee; --amber:#fbbf24; --pink:#f472b6; --emerald:#34d399; --red:#f87171; --slate:#94a3b8;
  --grad:linear-gradient(90deg,#6d28d9,#be185d);
  --bright:linear-gradient(90deg,#c084fc,#f472b6,#22d3ee);
}
.stApp{background:var(--bg);color:var(--text);}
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
.hero p{color:var(--muted);margin:0;max-width:760px;}
.lane{background:var(--surface);border:1px solid var(--border);border-radius:20px 0 20px 0;
  padding:16px 18px 6px;margin-bottom:14px;
  background-image:var(--g,var(--bright));background-size:100% 3px;background-repeat:no-repeat;}
.lane h3{margin:0;color:var(--heading);font-size:1.15rem;} .lane small{color:var(--muted);}
.tone-violet{--g:linear-gradient(90deg,#c084fc,#f472b6);--c:var(--violet);}
.tone-cyan{--g:linear-gradient(90deg,#22d3ee,#34d399);--c:var(--cyan);}
.tone-amber{--g:linear-gradient(90deg,#fbbf24,#fb923c);--c:var(--amber);}
.tone-pink{--g:linear-gradient(90deg,#f472b6,#c084fc);--c:var(--pink);}
.tone-emerald{--g:linear-gradient(90deg,#34d399,#22d3ee);--c:var(--emerald);}
.tone-red{--c:var(--red);} .tone-slate{--c:var(--slate);}
.ev{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:1px solid var(--border);}
.chip{flex:none;font-size:.72rem;font-weight:700;padding:2px 9px;border:1px solid currentColor;
  border-radius:10px 0 10px 0;color:var(--c,var(--slate));}
.ev .t{font-size:.86rem;white-space:pre-wrap;word-break:break-word;}
.ev details summary{cursor:pointer;color:var(--muted);font-size:.78rem;}
.turn{color:var(--muted);font-size:.75rem;letter-spacing:.06em;text-transform:uppercase;margin:12px 0 2px;}
.card{background:var(--surface);border:1px solid var(--border);border-radius:20px 0 20px 0;padding:16px 18px;margin:10px 0;
  background-image:var(--g,var(--bright));background-size:100% 3px;background-repeat:no-repeat;}
[class*="st-key-card"]{background:var(--surface);border:1px solid var(--border);border-radius:20px 0 20px 0;
  padding:18px 20px;background-image:var(--bright);background-size:100% 3px;background-repeat:no-repeat;}
[data-testid="stMetric"]{background:var(--surface-2);border:1px solid var(--border);border-radius:14px 0 14px 0;padding:10px 12px;}
[data-testid="stMetricLabel"] p{color:var(--muted);}
.stButton>button[kind="primary"]{background:var(--grad);border:0;color:#fff;font-weight:700;
  border-radius:14px 0 14px 0;transition:transform .15s ease-out,filter .15s;}
.stButton>button[kind="primary"]:hover{filter:brightness(1.15);}
.stButton>button[kind="primary"]:active{transform:scale(.96);}
@media (prefers-reduced-motion:no-preference){
  .ev,.card{animation:fadeUp .3s ease-out both;}
  @keyframes fadeUp{from{opacity:0;transform:translateY(6px);}to{opacity:1;transform:none;}}
}
</style>
"""


def setup(title: str, word: str, blurb: str, icon: str = "✦"):
    st.set_page_config(page_title=f"{title} {word}", page_icon=icon, layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="hero"><h1>{title} <span class="grad-word">{word}</span></h1><p>{blurb}</p></div>',
                unsafe_allow_html=True)


def lane(title: str, sub: str, tone: str):
    st.markdown(f'<div class="lane tone-{tone}"><h3>{title}</h3><small>{sub}</small></div>', unsafe_allow_html=True)


def event(chip: str, text: str, tone: str = "slate", limit: int = 240) -> str:
    short = html.escape(text[:limit])
    more = f"<details><summary>show all</summary>{html.escape(text)}</details>" if len(text) > limit else ""
    return f'<div class="ev tone-{tone}"><span class="chip">{html.escape(chip)}</span><div class="t">{short}{more}</div></div>'
