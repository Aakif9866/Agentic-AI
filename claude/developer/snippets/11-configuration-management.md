# 11-configuration-management — code snippets

## 1. App configuration

```python
# config via env, one place to change
import os
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")
MAX_TOKENS = int(os.environ.get("CLAUDE_MAX_TOKENS", "1024"))
EFFORT = os.environ.get("CLAUDE_EFFORT", "low")   # output_config={"effort": EFFORT}
```

## 2. Claude Code configuration

```json
{
  "permissions": {
    "allow": ["Bash(npm test:*)", "Read(./src/**)"],
    "ask":   ["Bash(git push:*)"],
    "deny":  ["Read(./.env)", "Bash(rm -rf:*)"]
  },
  "env": { "NODE_ENV": "development" }
}
```

