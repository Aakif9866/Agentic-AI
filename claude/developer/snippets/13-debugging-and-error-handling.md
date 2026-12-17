# 13-debugging-and-error-handling — code snippets

## 1. First question: where did it break?

```
Something's wrong
 ├─ Errors, crashes, broken JSON, HTTP codes ─▶ INTEGRATION layer → fix your code
 └─ Well-formed but wrong / off-topic answer ─▶ MODEL OUTPUT     → fix prompt, tools, context, model
```

## 4. Recovery strategies

```python
import random, time, anthropic
client = anthropic.Anthropic(max_retries=0)   # doing it by hand to show the pattern (the SDK does this for you)
def call_with_backoff(**kw):
    for attempt in range(5):
        try:
            return client.messages.create(**kw)
        except (anthropic.RateLimitError, anthropic.InternalServerError, anthropic.APIConnectionError):
            time.sleep(min(2 ** attempt, 30) + random.random())   # backoff + jitter
        # other errors (400/401/403/404/413) propagate → don't retry
    raise RuntimeError("gave up after retries")
```

