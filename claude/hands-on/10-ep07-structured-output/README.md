# 10 — Ep 07: Structured Output Handling

Type: **build** · Packages: `anthropic`, `claude-agent-sdk`, `pydantic` · Run: `uv run python 10-ep07-structured-output/starter.py`

## Goal
Get guaranteed, schema-valid JSON out of Claude — from both the Messages API and the Agent SDK — and handle the
failure cases.

## Concepts
- **Four ways, best → worst**
  1. **Structured outputs (Messages API):** `client.messages.parse(..., output_format=MyPydanticModel)` →
     `response.parsed_output` (validated instance). Raw form on `messages.create`:
     `output_config={"format": {"type": "json_schema", "schema": {...}}}` (old top-level `output_format` param is deprecated).
  2. **Strict tool use:** define a tool whose `input_schema` is your schema with `"strict": True`; read `block.input`.
     (Forced `tool_choice` `any`/`tool` returns 400 on Opus 5.5 — use `auto` + instruction.)
  3. **Agent SDK:** `ClaudeAgentOptions(output_format={"type": "json_schema", "schema": Model.model_json_schema()})`
     → `ResultMessage.structured_output`. The agent can still use tools before answering.
  4. Prompt-only ("reply only with JSON") — unreliable; **assistant prefill is removed** (400) on current models.
- **Schema design:** `required` fields, `additionalProperties: false`, enums for categories, descriptions on fields,
  `Optional` for things that may be absent (avoid forcing hallucinated values).
- **Still handle:** `stop_reason == "max_tokens"` (truncated JSON), `"refusal"`, and validate with Pydantic anyway
  at trust boundaries.
- Citations are incompatible with `output_config.format`.

## Build steps
- [ ] 1. Define `Invoice` Pydantic model (starter has it).
- [ ] 2. Extract from the sample text with `messages.parse` → print the model.
- [ ] 3. Same with raw `output_config` JSON schema → `json.loads` + `Invoice.model_validate`.
- [ ] 4. Strict-tool version.
- [ ] 5. Agent SDK version: agent reads `invoice.txt` with `Read`, returns `structured_output`.
- [ ] 6. Batch: extract 3 invoices, collect a list, compute total.

## Exercises
1. Add an enum `category` and a nested `line_items: list[LineItem]`.
2. Feed garbage text — how does the model fill required fields? Make fields optional and compare.
3. Classification task: return `{"label": Literal[...], "confidence": float}` with `max_tokens` small.

## Exam check
- Which method guarantees schema conformance at decode time?
- Why does prefill no longer work for JSON?
- Where does the SDK put structured results?

## My notes
