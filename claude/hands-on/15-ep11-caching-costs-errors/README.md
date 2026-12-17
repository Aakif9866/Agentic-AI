# 15 — Ep 11: Prompt Caching, Token Costs & Error Handling

Type: **build** · Package: `anthropic` · Run: `uv run python 15-ep11-caching-costs-errors/starter.py`

## Goal
Cut cost/latency with prompt caching (and prove it with usage numbers), count tokens before sending, and make
API calls production-robust with proper error handling and retries.

## Concepts
### Prompt caching
- **Prefix match**: the cache key is everything up to a `cache_control` breakpoint. Render order:
  `tools` → `system` → `messages`. Any byte change earlier invalidates everything after.
- Put stable content first (system prompt, docs, tool list), volatile content last (user question, timestamps).
- Enable: top-level `cache_control={"type": "ephemeral"}` (auto) **or** on specific blocks; max 4 breakpoints.
  Default TTL 5 min (`"ttl": "1h"` option, pricier writes).
- Min cacheable prefix is model-dependent (512–4096 tokens) — shorter prompts silently don't cache.
- Pricing: cache **write** ≈ 1.25× input; cache **read** ≈ 0.1× input.
- **Verify** with `usage.cache_creation_input_tokens` (write) and `usage.cache_read_input_tokens` (hit).
- Silent invalidators: `datetime.now()` in system prompt, unsorted JSON, tools changing order, switching models,
  changing effort/thinking mid-conversation.

### Token costs
- `client.messages.count_tokens(model, system, messages, tools)` → `input_tokens` (free, pre-flight). Never tiktoken.
- Cost = input × in_price + cache_write × 1.25 × in_price + cache_read × 0.1 × in_price + output × out_price.
  Thinking tokens count as output.
- Other levers: Batches API (−50%, async), lower effort, smaller model, shorter outputs, context editing/compaction.

### Error handling
| Exception | HTTP | Retry? |
|---|---|---|
| `BadRequestError` | 400 | no — fix the request |
| `AuthenticationError` | 401 | no |
| `PermissionDeniedError` | 403 | no |
| `NotFoundError` | 404 | no (bad model id?) |
| `RequestTooLargeError` | 413 | no — shrink |
| `RateLimitError` | 429 | yes, honour `retry-after` |
| `InternalServerError` | 5xx / 529 overloaded | yes, backoff |
| `APIConnectionError` / `APITimeoutError` | — | yes |
- SDK auto-retries 408/409/429/5xx/connection with exponential backoff (`max_retries=2` default; configurable).
- Catch **most specific first**; never one broad `except Exception`.
- Also check `stop_reason` (`max_tokens`, `refusal`) — those are HTTP 200 "errors".

## Build steps
- [ ] 1. `count_tokens` on the big system doc.
- [ ] 2. Call twice with caching → first shows cache_creation, second cache_read. Print both usages.
- [ ] 3. Compute $ for both calls with/without caching.
- [ ] 4. Break the cache on purpose (timestamp in system) — watch reads drop to 0.
- [ ] 5. Error drills: bad model id (404), bad key (401), `max_tokens=5` (stop_reason), `max_retries=0` + loop for 429.
- [ ] 6. Write `safe_call()` with the exception chain + custom backoff.

## Exercises
1. Multi-turn chat with a breakpoint on the last message each turn — show the cached prefix growing.
2. Submit 3 requests via the Batches API and fetch results by `custom_id`.

## Exam check
- Order in which the prompt is rendered for caching?
- Which usage field proves a cache hit?
- Which errors are retryable?

## My notes
