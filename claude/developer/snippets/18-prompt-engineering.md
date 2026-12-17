# 18-prompt-engineering — code snippets

## 2. Template

```text
SYSTEM:
You are a support assistant for Acme's billing product. Answers go to non-technical
customers, so use plain language and stay under 120 words. If the answer is not in
<policy>, say you'll escalate. Never invent refund amounts (finance must approve them).

USER:
<policy>
...long policy text...
</policy>

<customer_message>
{user_input}
</customer_message>

Answer the customer using only <policy>.
```

## 3. Structured output: the reliability ladder

```python
from pydantic import BaseModel
import json

class Invoice(BaseModel):
    vendor: str
    total: float
    currency: str

schema = {**Invoice.model_json_schema(), "additionalProperties": False}
r = client.messages.create(
    model="claude-haiku-5-5", max_tokens=500,
    output_config={"format": {"type": "json_schema", "schema": schema}},
    messages=[{"role": "user", "content": "<invoice>Acme Ltd ... Total $450</invoice>"}])
if r.stop_reason == "max_tokens":
    raise RuntimeError("truncated JSON")          # check before parsing
text = next(b.text for b in r.content if b.type == "text")
inv = Invoice.model_validate(json.loads(text))     # ALWAYS validate the values too
```

