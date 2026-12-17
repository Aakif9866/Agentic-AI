# 03-agent-architecture — code snippets

## 1. What is an agent?

```
         ┌──────────── loop ─────────────┐
 user ──▶│ model ──tool_use──▶ your code │──▶ end_turn ──▶ answer
         │   ▲                    │      │
         │   └──── tool_result ◀──┘      │
         └───────────────────────────────┘
```

