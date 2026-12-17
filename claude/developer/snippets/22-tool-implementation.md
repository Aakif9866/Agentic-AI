# 22-tool-implementation — code snippets

## 4. Tool errors

```python
{"type": "tool_result", "tool_use_id": b.id, "is_error": True,
 "content": "City 'Bombay' not found. Try the official name, e.g. 'Mumbai'."}
```

## 5. Writing good tool descriptions (the #1 lever)

```python
{
  "name": "search_orders",
  "description": (
    "Search a customer's past orders by order ID, date range or status. "
    "Use when the user asks about an existing order (tracking, delivery, refunds). "
    "Do NOT use for customer profile details; use get_customer for that. "
    "Returns up to 10 orders with id, date, status and total."
  ),
  "input_schema": {
    "type": "object",
    "properties": {
      "customer_id": {"type": "string", "description": "Customer ID like C-1234"},
      "status": {"type": "string", "enum": ["pending", "shipped", "delivered", "refunded"]},
      "since": {"type": "string", "description": "ISO date, e.g. 2026-01-31"}
    },
    "required": ["customer_id"]
  }
}
```

