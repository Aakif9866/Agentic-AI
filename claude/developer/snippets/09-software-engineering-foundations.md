# 09-software-engineering-foundations — code snippets

## 2. Async & concurrency

```python
import asyncio, anthropic
client = anthropic.AsyncAnthropic()
sem = asyncio.Semaphore(5)                       # cap concurrency → avoids 429s

async def classify(text):
    async with sem:
        r = await client.messages.create(model="claude-haiku-5-5", max_tokens=50,
            messages=[{"role": "user", "content": f"Sentiment (pos/neg/neu), one word: {text}"}])
        return next(b.text for b in r.content if b.type == "text")

async def main(texts):
    return await asyncio.gather(*(classify(t) for t in texts))

print(asyncio.run(main(["Loved it", "Terrible", "Meh"])))
```

