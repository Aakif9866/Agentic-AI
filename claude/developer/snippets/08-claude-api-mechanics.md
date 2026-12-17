# 08-claude-api-mechanics — code snippets

## 3. Streaming (SSE)

```
message_start
content_block_start (text)      → text_delta ×4       → content_block_stop
content_block_start (tool_use)  → input_json_delta ×4 → content_block_stop
message_delta   (stop_reason=tool_use, final output_tokens)
message_stop
```

## 14. Setup from scratch

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
cd "08-claude-api-mechanics/api-lab"
uv sync                     # installs anthropic, streamlit, python-dotenv into .venv
cp .env.example .env        # Windows: copy .env.example .env
```

