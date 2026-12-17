# 12-claude-code-operations — code snippets

## 2. Interaction modes

```bash
claude -p "Review the diff for bugs" --output-format json --allowedTools "Read,Grep"
```

## 6. The project: a ready-to-copy Claude Code kit

```
claude-code-kit/
├── CLAUDE.md                          rules: stack, conventions, "never" list
└── .claude/
    ├── settings.json                  allow / ask / deny + the PreToolUse hook wiring
    ├── hooks/block_danger.py          blocks rm -rf /, force push, DROP TABLE, curl|bash, edits to .env/prod.yaml
    ├── commands/review.md             /review → reviews the git diff
    ├── skills/release-notes/SKILL.md  loads itself when you ask for release notes
    └── agents/test-runner.md          Haiku sub-agent, Bash + Read only, reports failures
```

```bash
# 1. Test the hook WITHOUT Claude (free)
cd 12-claude-code-operations/claude-code-kit
python3 .claude/hooks/block_danger.py --selftest          # → "hook selftest ok"

# 2. See a block happen (exit code 2 = blocked)
echo '{"tool_name":"Bash","tool_input":{"command":"git push -f origin main"}}' \
  | python3 .claude/hooks/block_danger.py; echo "exit=$?"

# 3. Use it in a real project: copy the files into the repo root
cp -r CLAUDE.md .claude /path/to/your/repo/
```

