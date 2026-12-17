# 17-context-engineering — code snippets

## 3. Ordering for quality + caching

```
[tools] → [system: role + rules] → [long reference docs] → [history] → [question last]
   └──────────── stable, cacheable prefix ───────────┘
```

## 4. RAG basics

```text
<documents>
  <document id="hr-12">Employees get 24 days of paid leave…</document>
  <document id="hr-31">Unused leave expires on 31 March…</document>
</documents>
Answer using only the documents above. Cite ids like [hr-12]. If the answer isn't there, say so.
```

