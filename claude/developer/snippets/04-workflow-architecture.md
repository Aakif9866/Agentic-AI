# 04-workflow-architecture — code snippets

## 1. Prompt chaining

```
draft outline ─▶ [code: has 5 sections?] ─▶ write article ─▶ [code: length ok?] ─▶ done
```

## 2. Routing

```
ticket ─▶ Haiku classifier ─┬─▶ billing prompt
                            ├─▶ tech-support prompt (Sonnet)
                            └─▶ refund prompt
```

## Minimal chaining code (optional, ~$0.001)

```python
import anthropic
c = anthropic.Anthropic()

def ask(prompt, model="claude-haiku-5-5"):
    r = c.messages.create(model=model, max_tokens=800,
                          messages=[{"role": "user", "content": prompt}])
    return next(b.text for b in r.content if b.type == "text")   # skip thinking blocks

outline = ask("Outline a blog post on prompt caching, 5 bullet points.")
assert outline.count("\n") >= 4, "gate failed: outline too short"   # code gate
post = ask(f"Write the post from this outline:\n{outline}")
```

