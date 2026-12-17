"""Find API keys and secrets in files BEFORE they reach git.

Standard library only: no install, no API calls, free.

  python3 scan_secrets.py .                 # scan a folder (skips .venv, .git, node_modules)
  python3 scan_secrets.py --staged          # scan only files staged for commit (pre-commit hook)
  python3 scan_secrets.py --selftest        # check the patterns work

Exit code 1 if anything is found, so git/CI can stop the commit.
"""

import re
import subprocess
import sys
from pathlib import Path

PATTERNS = {
    "Anthropic API key": r"sk-ant-[A-Za-z0-9_\-]{20,}",
    "OpenAI-style key": r"sk-(proj-)?[A-Za-z0-9]{32,}",
    "AWS access key id": r"AKIA[0-9A-Z]{16}",
    "GitHub token": r"gh[pousr]_[A-Za-z0-9]{36,}",
    "Slack token": r"xox[abprs]-[A-Za-z0-9-]{10,}",
    "Private key block": r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "Generic secret assignment": r"(?i)\b(api_key|secret|password|token)\s*[=:]\s*['\"][^'\"\s]{12,}['\"]",
}
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}
SKIP_FILES = {".env.example"}  # templates are meant to be committed (with empty values)


def scan_text(text: str) -> list[tuple[int, str]]:
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for name, pattern in PATTERNS.items():
            if re.search(pattern, line):
                hits.append((n, name))
    return hits


def files_in(paths: list[str]):
    for p in map(Path, paths):
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and not SKIP_DIRS & set(f.parts):
                    yield f


def staged_files() -> list[str]:
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
                         capture_output=True, text=True, check=True).stdout
    return [l for l in out.splitlines() if l]


def main(paths: list[str]) -> int:
    found = 0
    for f in files_in(paths):
        if f.name in SKIP_FILES:
            continue
        if f.name == ".env":  # a real .env should never be committed at all
            print(f"⚠️  {f}: .env file. Keep it out of git (add it to .gitignore)")
            found += 1
            continue
        try:
            text = f.read_text(errors="ignore")
        except OSError:
            continue
        for line, name in scan_text(text):
            print(f"❌ {f}:{line}: looks like a {name}")
            found += 1
    print(f"\n{found} problem(s) found." if found else "✅ No secrets found.")
    return 1 if found else 0


def _selftest():
    fake_key = "sk-ant-" + "api03-" + "x" * 30  # built at runtime so this file doesn't flag itself
    assert scan_text(f'KEY = "{fake_key}"')
    assert scan_text("aws = AKIA" + "ABCDEFGHIJKLMNOP")
    assert scan_text("pass" + 'word = "hunter2hunter2hunter2"')
    assert not scan_text("ANTHROPIC_API_KEY=")          # empty template value is fine
    assert not scan_text('model = "claude-haiku-5-5"')  # normal config is fine
    print("selftest ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        _selftest()
    elif args == ["--staged"]:
        sys.exit(main(staged_files()))
    else:
        sys.exit(main(args or ["."]))
