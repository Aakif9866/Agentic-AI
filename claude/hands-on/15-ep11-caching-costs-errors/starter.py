"""Ep 11 — Prompt caching, token costs & error handling. Fill in the TODOs while watching."""

import time

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()
MODEL = "claude-opus-5-5"
IN_PRICE, OUT_PRICE = 4.00, 20.00  # $/1M — verify on pricing page

# A long, STABLE system document (must exceed the model's minimum cacheable prefix)
POLICY_DOC = "\n".join(
    f"Policy {i}: Refunds for order category {i % 7} are allowed within {14 + i % 3 * 7} days "
    f"if the item is unused and the customer provides proof of purchase. Exceptions require manager approval."
    for i in range(400)
)
SYSTEM = [
    {"type": "text", "text": "You are a support agent. Answer only from the policy document."},
    {"type": "text", "text": POLICY_DOC, "cache_control": {"type": "ephemeral"}},
]


def step1_count():
    n = client.messages.count_tokens(model=MODEL, system=SYSTEM, messages=[{"role": "user", "content": "hi"}])
    print("input tokens:", n.input_tokens)


def ask(question: str):
    resp = client.messages.create(
        model=MODEL, max_tokens=1024, system=SYSTEM, messages=[{"role": "user", "content": question}]
    )
    u = resp.usage
    print(f"in={u.input_tokens} cache_write={u.cache_creation_input_tokens} cache_read={u.cache_read_input_tokens} out={u.output_tokens}")
    return resp


def step2_cache_demo():
    ask("What is the refund window for category 3?")
    ask("Do exceptions need approval?")  # same prefix -> should be a cache read
    # TODO: compute cost of each call (cache write 1.25x, read 0.1x) and compare to no caching


def safe_call(messages, retries: int = 5):
    for attempt in range(retries):
        try:
            return client.with_options(max_retries=0).messages.create(model=MODEL, max_tokens=1024, messages=messages)
        except anthropic.RateLimitError as e:
            wait = float(e.response.headers.get("retry-after", 2**attempt))
            print(f"429 — waiting {wait}s")
            time.sleep(wait)
        except anthropic.InternalServerError:
            time.sleep(2**attempt)
        except (anthropic.APIConnectionError, anthropic.APITimeoutError):
            time.sleep(2**attempt)
        # TODO: BadRequestError / AuthenticationError / NotFoundError -> log and re-raise (not retryable)
    raise RuntimeError("gave up after retries")


def step5_error_drills():
    try:
        client.messages.create(model="claude-does-not-exist", max_tokens=10, messages=[{"role": "user", "content": "hi"}])
    except anthropic.NotFoundError as e:
        print("404:", e.message)
    # TODO: bad key -> anthropic.Anthropic(api_key="bad") -> AuthenticationError
    # TODO: max_tokens=5 -> check resp.stop_reason == "max_tokens"


if __name__ == "__main__":
    step1_count()
    # step2_cache_demo()
    # step5_error_drills()
