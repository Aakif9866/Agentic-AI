# 07-agent-patterns-and-frameworks — code snippets

## 5. The project: Exam Quiz Coach

```
memory.json ─► make_plan ─► YOU approve/edit ─► write_question ─► critique ─(rejected? once)─► write_question
   ▲            PLANNING     HUMAN-IN-LOOP       CONTEXT MGMT      REFLECTION
   │                                                   │
   └──────── record(score, missed_concept) ◄── grade ◄─┘ your answer
               MEMORY                       STRUCTURED OUTPUT
```

## 8. Setup from scratch

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
cd "07-agent-patterns-and-frameworks/quiz-coach"
uv sync                     # installs anthropic, streamlit, python-dotenv into .venv
cp .env.example .env        # Windows: copy .env.example .env
```

```bash
uv run python coach.py --selftest    # "selftest ok". Tests memory, pruning and history trimming, no API
```

