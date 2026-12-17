"""Tool call -> read-only DB query. FREE: fake Claude + sqlite (stands in for Postgres).
Run: python3 bank_spend_tool.py
"""
import sqlite3

# ---- The "bank DB" (in real life: Postgres) ----
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE transactions (customer_id TEXT, month TEXT, merchant TEXT, amount REAL);
INSERT INTO transactions VALUES
 ('C-1001','2026-11','Swiggy',1240), ('C-1001','2026-11','Amazon',3500),
 ('C-1001','2026-11','Uber',800),    ('C-1002','2026-11','Zara',9000);
""")
db.execute("PRAGMA query_only = ON")   # READ-ONLY. Postgres: connect as a SELECT-only user.

# ---- The tool: Claude picks the inputs, OUR code writes the SQL ----
def get_monthly_spend(customer_id, month):
    row = db.execute(
        "SELECT SUM(amount), COUNT(*) FROM transactions WHERE customer_id = ? AND month = ?",
        (customer_id, month),                      # parameterised: no SQL injection
    ).fetchone()
    return f"Total spent: Rs {row[0] or 0:,.0f} across {row[1]} transactions"

TOOLS = [{
    "name": "get_monthly_spend",
    "description": "Get a customer's total spending for one month. Use when the user asks how much "
                   "they spent. Read-only. Returns the total and the number of transactions.",
    "input_schema": {"type": "object", "properties": {
        "customer_id": {"type": "string", "description": "Like C-1001"},
        "month": {"type": "string", "description": "YYYY-MM, e.g. 2026-11"}},
        "required": ["customer_id", "month"]},
}]

# ---- Fake Claude (scripted: what real Claude would reply) ----
def fake_claude(messages):
    if isinstance(messages[-1]["content"], str):
        return {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "toolu_01",
                "name": "get_monthly_spend", "input": {"customer_id": "C-1001", "month": "2026-11"}}]}
    return {"stop_reason": "end_turn", "content": [{"type": "text",
            "text": f"In November 2026 you spent: {messages[-1]['content'][0]['content']}."}]}

# ---- The loop ----
messages = [{"role": "user", "content": "I'm customer C-1001. How much did I spend in Nov 2026?"}]
while True:
    resp = fake_claude(messages)
    if resp["stop_reason"] != "tool_use":
        print("CLAUDE:", resp["content"][0]["text"]); break
    call = resp["content"][0]
    print("CLAUDE asks:", call["name"], call["input"])
    out = get_monthly_spend(**call["input"])
    print("DB returned:", out)
    messages += [{"role": "assistant", "content": resp["content"]},
                 {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call["id"], "content": out}]}]

# ---- Proof it's read-only: an injected DELETE fails at the DB ----
try:
    db.execute("DELETE FROM transactions")
except sqlite3.OperationalError as e:
    print("DELETE blocked by DB:", e)
