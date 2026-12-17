# 20-guardrails-and-safe-deployment — code snippets

## 1. Defence in depth: 5 layers

```
 1. Input screening      (classifier for injection / policy, length caps, sanitising)
 2. System prompt rules  (role, scope, refusals: a *suggestion*, not enforcement)
 3. Action gates         (permissions, hooks, human approval, tool-arg validation)  ← the enforcing layer
 4. Output validation    (schema, PII filter, moderation)
 5. Monitoring & review  (logs, alerts, human review of high-risk cases)
 ── foundation: least-privilege identity, sandboxing, secrets management ──
```

## 2. Claude hooks as deterministic guardrails

```bash
cd ../12-claude-code-operations/claude-code-kit
echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf /"}}' | python3 .claude/hooks/block_danger.py; echo "exit=$?"
# → Blocked by hook: recursive delete of / ~ or * is not allowed ...   exit=2
```

