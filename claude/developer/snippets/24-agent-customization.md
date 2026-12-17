# 24-agent-customization — code snippets

## 2. Skills in depth

```
.claude/skills/pdf-report/
├── SKILL.md          ← frontmatter: name + description (decides WHEN it loads)
├── template.md       ← loaded only if SKILL.md references it
└── build.py          ← script Claude can run
```

## 3. Sub-agents in depth

```markdown
---
name: test-runner
description: Runs the test suite and reports failures concisely. Use after code edits.
tools: Bash, Read
model: haiku
---
Run `uv run pytest -q`. Report only failing tests with file:line and a one-line cause.
```

## 4. Agent SDK equivalents

```python
from claude_agent_sdk import ClaudeAgentOptions, AgentDefinition
opts = ClaudeAgentOptions(
    system_prompt="...",
    allowed_tools=["Read", "Grep", "Agent"],          # "Agent" (older name: "Task") lets it delegate
    agents={"reviewer": AgentDefinition(
        description="Reviews diffs for bugs", prompt="You are a reviewer...",
        tools=["Read", "Grep"], model="haiku")},
    mcp_servers={"notes": {"command": "uv", "args": ["run", "python", "server.py"]}},
    max_turns=15,
)
```

