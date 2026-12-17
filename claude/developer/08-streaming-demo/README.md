# Streaming demo: Claude vs LangGraph (on DeepSeek)

> 💰 **Cost:** `langgraph_stream.py` uses a **fake model by default, so it's free**. `--live` uses DeepSeek (fractions of a cent). `claude_stream.py` is live only (~$0.0005 per run on Haiku). Run the selftest first.

> **In one line:** streaming means the server sends the answer **in small pieces as it's generated**, instead of one big reply at the end. LangGraph adds a second layer: it can also stream **which step of your graph just finished**.

---

## 1. What streaming is (no jargon)

Without streaming you call, wait 8 seconds, and the whole answer appears at once.
With streaming, `"Str"`, `"eam"`, `"ing"`, … arrive every few milliseconds, which is what makes chat UIs feel alive.

Under the hood it's **Server-Sent Events (SSE)**: one HTTP response that stays open while the server keeps writing `event: … data: {…}` lines to it.

**Why use it**
| Reason | Explanation |
|---|---|
| Perceived speed | The user sees the first word in about 0.5 s instead of waiting about 8 s. *Total* time is the same |
| No timeouts | Long outputs (big `max_tokens`) can exceed HTTP timeouts when not streamed. The SDK even warns you |
| Early cancel | The user hits stop, you close the stream, and generation (and billing) stops |

> Exam trap: streaming does **not** make the model faster or cheaper. It only improves *perceived* latency.

## 2. Claude's event timeline

Every Claude stream has the same shape:

```
message_start                 ← empty message shell: id, model, input token usage
  content_block_start         ← block #0 begins (type: text / tool_use / thinking)
    content_block_delta  ×N   ← the pieces: text_delta | input_json_delta | thinking_delta
  content_block_stop          ← block #0 ends
  (more blocks: e.g. text, then a tool_use)
message_delta                 ← stop_reason + output token usage (only known at the END)
message_stop                  ← done
```

```mermaid
sequenceDiagram
    participant App
    participant Claude
    App->>Claude: POST /v1/messages (stream: true)
    Claude-->>App: message_start
    Claude-->>App: content_block_start (text)
    loop every few ms
        Claude-->>App: content_block_delta "Hel" / "lo"...
    end
    Claude-->>App: content_block_stop
    Claude-->>App: message_delta (stop_reason=end_turn, usage)
    Claude-->>App: message_stop
```

The Python SDK offers three ways to read this ([claude_stream.py](claude_stream.py)):

| You want | Use |
|---|---|
| Just the words | `for piece in stream.text_stream` |
| Every raw event (debugging, tools) | `for ev in stream` |
| The finished object at the end | `stream.get_final_message()`: identical to what `messages.create()` returns |

### The two traps
1. **Tool arguments arrive as broken JSON pieces.** `input_json_delta` gives you `'{"ci'`, then `'ty": "Pa'`, then `'ris"}'`. Each piece on its own is invalid. **Buffer them and `json.loads` once at `content_block_stop`.** Run `python claude_stream.py tool` to see it.
2. **An `error` event can arrive mid-stream even though HTTP said 200** (for example `overloaded_error`). The status code only covers the start of the stream, so always handle errors inside the loop too.

Also note that `stop_reason` arrives in `message_delta`, **at the end**. You can't know the reply was cut off (`max_tokens`) until the stream finishes.

## 3. LangGraph streaming: why it gives you chills

LangGraph has **two different things** called "streaming", and tutorials mix them up:

```
                      ┌──────────── graph.stream(input, stream_mode=...) ────────────┐
 LAYER 1: graph steps │  "values"   → the WHOLE state after each node                │
 (what finished?)     │  "updates"  → only what THAT node returned, keyed by node     │
                      ├───────────────────────────────────────────────────────────────┤
 LAYER 2: inside nodes│  "messages" → LLM tokens as they are generated + which node    │
 (what's happening?)  │  "custom"   → anything you emit with get_stream_writer()       │
                      └───────────────────────────────────────────────────────────────┘
```

The demo graph is `START → plan → answer → END`, where each node makes one LLM call. Real output from `uv run python langgraph_stream.py` (fake model):

**`values`**: the full state, growing after each step:
```
{'question': 'What is streaming?'}
{'question': 'What is streaming?', 'plan': '1. define it 2. give an example'}
{'question': 'What is streaming?', 'plan': '1. define it ...', 'answer': 'Streaming sends tokens as they are generated.'}
```

**`updates`**: only the change, keyed by the node that made it. This is the mode `research-crew/crew_graph.py` uses:
```
{'plan':   {'plan': '1. define it 2. give an example'}}
{'answer': {'answer': 'Streaming sends tokens as they are generated.'}}
```

**`messages`**: tokens, each one tagged with its node via `metadata["langgraph_node"]`:
```
[plan] '1.'   [plan] ' '   [plan] 'define' ...
[answer] 'Streaming'   [answer] ' '   [answer] 'sends' ...
```

**`custom`**: your own progress events, sent from inside a node:
```
{'progress': 'planning...'}
{'progress': 'answering...'}
```

**Several at once**: pass `stream_mode=["updates", "custom"]` and every chunk becomes a `(mode, data)` tuple:
```
(custom) {'progress': 'planning...'}
(updates) {'plan': {...}}
(custom) {'progress': 'answering...'}
(updates) {'answer': {...}}
```

### Which mode for which job
| Job | Mode |
|---|---|
| Chat UI that types out the answer | `messages` (filter by `langgraph_node` to show only the final node's tokens) |
| Progress panel: "✓ planner done, ✓ researcher done…" | `updates` |
| Debugging: what does the state look like now? | `values` |
| "Searched 3 of 10 sites…" status line | `custom` |
| A real app | `["messages", "updates"]` together |

### The "aha"
- In **`messages` mode** the node can call plain `llm.invoke(...)`. LangGraph hooks into the model's callbacks and streams the tokens out anyway, so you don't have to write `llm.stream()` inside nodes.
- Nodes **return only the keys they change**. That's why `updates` is small, and why `values` is the merged result.

## 4. Same ideas, different libraries

| Concept | Claude SDK (raw) | LangGraph |
|---|---|---|
| Stream tokens | `client.messages.stream()` → `text_stream` | `stream_mode="messages"` |
| See each step finish | (your loop: you know when each call returns) | `stream_mode="updates"` |
| Final result | `stream.get_final_message()` | last `values` chunk, or `graph.invoke()` |
| Model swap | n/a | `ChatDeepSeek(model="deepseek-chat")` ↔ `ChatAnthropic(model="claude-haiku-5-5")`. The graph code is identical |

DeepSeek is just the model inside the nodes. LangGraph's streaming works the same way with any chat model, so the [langgraph_stream.py](langgraph_stream.py) code would stream identically on Claude.

## 5. Run it

```bash
cd 08-claude-api-mechanics/streaming-demo
uv sync

# FREE: fake model, asserts every mode behaves as described above
uv run python langgraph_stream.py --selftest
uv run python langgraph_stream.py                 # prints all 4 modes (fake model)
uv run python langgraph_stream.py messages        # just one mode

# LIVE (costs money). Put keys in .env first (copy .env.example)
uv run python langgraph_stream.py --live messages # DeepSeek
uv run python claude_stream.py text               # Claude Haiku, ~$0.0005
uv run python claude_stream.py events
uv run python claude_stream.py tool
```

## Exam corner
<details><summary><b>Q1.</b> A chat UI feels slow because answers take 10 s to appear. Fix?</summary>Stream the response. The total time stays the same, but the first token shows in under a second.</details>

<details><summary><b>Q2.</b> Your streaming code calls <code>json.loads</code> on every <code>input_json_delta</code> and crashes. Why?</summary>Each delta is a fragment of JSON. Buffer them and parse once at <code>content_block_stop</code>.</details>

<details><summary><b>Q3.</b> The HTTP status was 200 but the reply stopped halfway with an overload. How?</summary>An <code>error</code> event can arrive mid-stream. Handle errors inside the event loop, not only on the status code.</details>

<details><summary><b>Q4.</b> Where do you find <code>stop_reason</code> in a stream?</summary>In <code>message_delta</code>, near the end. It isn't known until generation finishes.</details>

<details><summary><b>Q5.</b> (LangGraph) You want a progress list of finished agents, not tokens. Which mode?</summary><code>stream_mode="updates"</code>.</details>

## Sources
- Claude streaming docs: https://platform.claude.com/docs/en/build-with-claude/streaming
- LangGraph streaming: https://langchain-ai.github.io/langgraph/how-tos/streaming/
- DeepSeek API: https://api-docs.deepseek.com/

## My Notes
-
