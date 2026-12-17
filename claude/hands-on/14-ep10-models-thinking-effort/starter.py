"""Ep 10 — Models, thinking & effort benchmark. Fill in the TODOs while watching.

Costs real money: 3 models x 3 tasks. Start with one task.
"""

import time

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()

# $ per 1M tokens (input, output) — verify on the pricing page
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

TASKS = {
    "classify": "Classify the sentiment of: 'The update broke my workflow but support fixed it fast.' Answer: positive/negative/mixed.",
    "math": "A train leaves at 9:40 and arrives at 13:05 after a 25-minute stop. What was the moving time? Answer briefly.",
    "reasoning": "Three boxes are mislabelled 'apples', 'oranges', 'mixed'. All labels are wrong. You may pick one fruit from one box. How do you relabel all boxes? Be concise.",
}


def run(model: str, prompt: str, effort: str | None = None, show_thinking: bool = False):
    kwargs = {"thinking": {"type": "adaptive", "display": "summarized" if show_thinking else "omitted"}}
    if effort:
        kwargs["output_config"] = {"effort": effort}
    start = time.perf_counter()
    resp = client.messages.create(
        model=model, max_tokens=16000, messages=[{"role": "user", "content": prompt}], **kwargs
    )
    elapsed = time.perf_counter() - start
    p_in, p_out = PRICES[model]
    cost = resp.usage.input_tokens * p_in / 1e6 + resp.usage.output_tokens * p_out / 1e6
    text = "".join(b.text for b in resp.content if b.type == "text")
    if show_thinking:
        for b in resp.content:
            if b.type == "thinking":
                print("[thinking]", b.thinking)
    print(f"{model:20} effort={effort or 'default':7} {elapsed:5.1f}s in={resp.usage.input_tokens} out={resp.usage.output_tokens} ${cost:.5f}")
    print("   ->", text.strip()[:200])


if __name__ == "__main__":
    for model in PRICES:
        run(model, TASKS["classify"])
    # TODO: loop all TASKS x models
    # TODO: effort sweep on Opus: for e in ["low", "medium", "high"]: run("claude-opus-5-5", TASKS["reasoning"], e)
    # TODO: run(..., show_thinking=True) once
