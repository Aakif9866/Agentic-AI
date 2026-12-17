# 10-claude-application-design — code snippets

## 1. Reference architecture

```
Browser / mobile ──WebSocket or SSE──▶ Your backend ──HTTPS + SSE──▶ Claude API
   (no API key!)                        - holds the key (env / secret manager)
                                        - auth, rate limiting per user
                                        - prompt assembly, caching, tools
                                        - logging, PII redaction
                                        - DB / vector store / internal APIs
```

## 5. WebSocket relay sketch (FastAPI)

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import anthropic
app, client = FastAPI(), anthropic.AsyncAnthropic()

@app.websocket("/chat")
async def chat(ws: WebSocket):
    await ws.accept()
    prompt = await ws.receive_text()
    try:
        async with client.messages.stream(model="claude-haiku-5-5", max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]) as s:
            async for t in s.text_stream:
                await ws.send_text(t)
    except WebSocketDisconnect:
        pass   # leaving the `async with` closes the upstream stream → stops token spend
```

