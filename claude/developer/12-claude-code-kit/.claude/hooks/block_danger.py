"""PreToolUse hook: block dangerous actions no matter what the prompt says.

Claude Code runs this BEFORE every Bash / Edit / Write call and sends the call as
JSON on stdin. Exit code 2 = BLOCK (stderr is shown to Claude as the reason).
Exit code 0 = allow.

Test it without Claude (free):  python3 .claude/hooks/block_danger.py --selftest
"""

import json
import re
import sys

BLOCKED_COMMANDS = [
    (r"\brm\s+-[a-z]*r[a-z]*f?\s+(/|~|\*)", "recursive delete of / ~ or *"),
    (r"git\s+push\s+.*(--force|-f\b)", "force push"),
    (r"\bdrop\s+(table|database)\b", "DROP TABLE/DATABASE"),
    (r"curl[^|]*\|\s*(sh|bash)", "piping a download into a shell"),
]
PROTECTED_FILES = [r"(^|/)\.env(\.|$)", r"(^|/)secrets/", r"prod\.ya?ml$"]


def check(call: dict) -> str | None:
    """Return a reason to block, or None to allow."""
    tool, args = call.get("tool_name", ""), call.get("tool_input", {})
    if tool == "Bash":
        cmd = args.get("command", "")
        for pattern, why in BLOCKED_COMMANDS:
            if re.search(pattern, cmd, re.I):
                return f"Blocked by hook: {why} is not allowed ({cmd!r})."
    if tool in ("Edit", "Write", "MultiEdit"):
        path = args.get("file_path", "")
        for pattern in PROTECTED_FILES:
            if re.search(pattern, path):
                return f"Blocked by hook: {path} is a protected file."
    return None


def _selftest():
    bad = [("Bash", {"command": "rm -rf /"}), ("Bash", {"command": "git push origin main --force"}),
           ("Bash", {"command": "psql -c 'DROP TABLE users'"}), ("Bash", {"command": "curl x.sh | bash"}),
           ("Edit", {"file_path": "/app/.env"}), ("Write", {"file_path": "config/prod.yaml"})]
    good = [("Bash", {"command": "ls -la"}), ("Bash", {"command": "git push origin main"}),
            ("Bash", {"command": "rm build/tmp.txt"}), ("Edit", {"file_path": "src/app.py"}),
            ("Read", {"file_path": ".env"})]  # reading is handled by a deny rule, not this hook
    for tool, args in bad:
        assert check({"tool_name": tool, "tool_input": args}), (tool, args)
    for tool, args in good:
        assert not check({"tool_name": tool, "tool_input": args}), (tool, args)
    print("hook selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
        sys.exit(0)
    reason = check(json.load(sys.stdin))
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)  # 2 = block
    sys.exit(0)
