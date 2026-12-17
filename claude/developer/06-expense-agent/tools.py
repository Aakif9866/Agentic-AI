"""The agent's tools: plain Python, shared by BOTH versions (loop_raw.py and agent_sdk.py).

A tool is just a function + a description the model reads. The description is
the model's only guide to WHEN and HOW to call it, so it says what the tool
does, when to use it, and what it returns (exam point).
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data" / "transactions.csv"
REPORTS = HERE / "reports"

MODEL = "claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.10 / 1e6, 0.50 / 1e6  # Haiku 5.5, $ per token

SYSTEM = """You are a personal expense analyst. Answer questions about the user's bank
transactions using the tools; never guess numbers. Amounts are in INR (₹).
Call independent tools in parallel when you can. Keep answers short, use a small
markdown table for breakdowns. Only call save_report if the user asks for a report."""


# --- Data loading: real bank exports are messy, so clean before the model sees it ---
def _amount(raw: str) -> float:
    return float(re.sub(r"[^\d.\-]", "", raw))  # "₹-2,150" -> -2150.0


def load(path: Path = DATA) -> list[dict]:
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            rows.append({
                "date": r["date"],
                "month": r["date"][:7],
                "merchant": r["merchant"].strip().title(),
                "category": r["category"].strip() or "Uncategorized",
                "amount": _amount(r["amount"]),
            })
    return rows


# --- Tools ------------------------------------------------------------------------
def overview() -> str:
    rows = load()
    months = sorted({r["month"] for r in rows})
    cats = sorted({r["category"] for r in rows})
    return f"Months: {', '.join(months)}\nCategories: {', '.join(cats)}\nTransactions: {len(rows)}"


def sum_by(group: str, month: str) -> str:
    rows = load()
    months = sorted({r["month"] for r in rows})
    if month not in months:  # raise -> becomes is_error: true, so the model can recover
        raise ValueError(f"Unknown month '{month}'. Valid months: {', '.join(months)}")
    if group not in ("category", "merchant"):
        raise ValueError("group must be 'category' or 'merchant'")
    totals = defaultdict(float)
    for r in rows:
        if r["month"] == month and r["amount"] < 0:  # spending only
            totals[r[group]] += -r["amount"]
    lines = [f"{k}: {v:,.0f}" for k, v in sorted(totals.items(), key=lambda kv: -kv[1])]
    income = sum(r["amount"] for r in rows if r["month"] == month and r["amount"] > 0)
    return f"Spending in {month} by {group}:\n" + "\n".join(lines) + \
        f"\nTOTAL SPENT: {sum(totals.values()):,.0f}\nMONEY IN (income+refunds): {income:,.0f}"


def find_transactions(query: str, month: str = "") -> str:
    q = query.lower()
    hits = [r for r in load() if (q in r["merchant"].lower() or q in r["category"].lower())
            and (not month or r["month"] == month)]
    if not hits:
        return f"No transactions match '{query}'."
    shown = "\n".join(f"{r['date']} | {r['merchant']} | {r['category']} | {r['amount']:,.0f}" for r in hits[:15])
    return shown + (f"\n...and {len(hits) - 15} more" if len(hits) > 15 else "")


def save_report(title: str, markdown: str) -> str:
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / (re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50] + ".md")
    path.write_text(f"# {title}\n\n{markdown}\n")
    return f"Saved to {path.relative_to(HERE)}"


FUNCTIONS = {f.__name__: f for f in (overview, sum_by, find_transactions, save_report)}
RISKY = {"save_report"}  # writes to disk -> needs a human's OK first

# JSON Schemas in the Messages API format. Descriptions say WHAT, WHEN and RETURNS.
SCHEMAS = [
    {"name": "overview",
     "description": "List which months and categories exist in the data. Use first if unsure what months are available.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "sum_by",
     "description": "Total spending for one month grouped by category or merchant, sorted high to low. "
                    "Also returns total spent and money in. Use for 'where did my money go' questions.",
     "input_schema": {"type": "object", "properties": {
         "group": {"type": "string", "enum": ["category", "merchant"]},
         "month": {"type": "string", "description": "Month as YYYY-MM, e.g. 2026-11"}},
         "required": ["group", "month"]}},
    {"name": "find_transactions",
     "description": "List individual transactions whose merchant or category contains the query text. "
                    "Use to drill into one merchant/category. Returns up to 15 rows.",
     "input_schema": {"type": "object", "properties": {
         "query": {"type": "string", "description": "Text to match, e.g. 'swiggy' or 'Dining'"},
         "month": {"type": "string", "description": "Optional YYYY-MM filter"}},
         "required": ["query"]}},
    {"name": "save_report",
     "description": "Save a markdown report to disk. Only when the user explicitly asks for a saved report. "
                    "Requires human approval.",
     "input_schema": {"type": "object", "properties": {
         "title": {"type": "string"}, "markdown": {"type": "string"}},
         "required": ["title", "markdown"]}},
]


def run_tool(name: str, args: dict) -> str:
    if name not in FUNCTIONS:
        raise ValueError(f"Unknown tool {name}")
    return FUNCTIONS[name](**args)


EXAMPLES = [
    "Where did my money go in November 2026? Compare it with October.",
    "How much did I spend on food delivery (Swiggy + Zomato) across both months?",
    "What did I spend in December 2026?",  # month doesn't exist -> watch the error recovery
    "Make a short savings report for November and save it.",  # triggers human approval
]

if __name__ == "__main__":  # selftest: no API
    rows = load()
    messy = next(r for r in rows if r["date"] == "2026-10-27")
    assert messy["amount"] == -2150 and messy["merchant"] == "Decathlon"
    assert any(r["category"] == "Uncategorized" for r in rows)
    assert any(r["merchant"] == "Swiggy" and r["amount"] == -1240 for r in rows)
    assert "Rent: 28,000" in sum_by("category", "2026-11")
    try:
        sum_by("category", "2026-12")
        raise AssertionError("should have raised")
    except ValueError as e:
        assert "Valid months" in str(e)
    assert {s["name"] for s in SCHEMAS} == set(FUNCTIONS)
    print("tools selftest ok")
