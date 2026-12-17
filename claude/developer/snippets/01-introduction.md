# 01-introduction — code snippets

## 4. Setup for the labs (optional)

```bash
uv init ccdv-labs && cd ccdv-labs
uv add anthropic python-dotenv
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env      # keep the key in .env, never commit it
echo ".env" >> .gitignore
```

```python
# hello.py, run: uv run python hello.py   (~$0.0001)
import anthropic
from dotenv import load_dotenv
load_dotenv()
client = anthropic.Anthropic()                     # reads ANTHROPIC_API_KEY
r = client.messages.create(
    model="claude-haiku-5-5", max_tokens=200,      # cheapest model for a smoke test
    messages=[{"role": "user", "content": "Say hi in 5 words."}],
)
text = next(b.text for b in r.content if b.type == "text")   # not content[0]: it may be a thinking block
print(text, r.stop_reason, r.usage)
```

