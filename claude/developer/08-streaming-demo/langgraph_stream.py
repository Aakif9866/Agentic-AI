"""LangGraph streaming on DeepSeek: the four stream modes, side by side.

Graph:  START -> plan -> answer -> END     (two LLM calls, shared state)

  uv run python langgraph_stream.py --selftest          # FREE: fake model, no key, asserts every mode
  uv run python langgraph_stream.py values|updates|messages|custom|all   # fake model, prints output
  uv run python langgraph_stream.py --live messages     # real DeepSeek (needs DEEPSEEK_API_KEY)

Two LAYERS of streaming:
  graph steps  -> "values" (whole state after each node) / "updates" (only what that node returned)
  inside nodes -> "messages" (LLM tokens, tagged with the node) / "custom" (your own progress events)
"""

import itertools
import sys
from typing import TypedDict

from dotenv import load_dotenv
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph

load_dotenv()


class State(TypedDict, total=False):
    question: str
    plan: str
    answer: str


def make_llm(live: bool):
    if live:
        from langchain_deepseek import ChatDeepSeek  # Claude swap: from langchain_anthropic import ChatAnthropic

        return ChatDeepSeek(model="deepseek-chat", max_tokens=200)
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage

    # Streams its canned reply word by word, exactly like a real model would. Free.
    replies = itertools.cycle([AIMessage("1. define it 2. give an example"),
                               AIMessage("Streaming sends tokens as they are generated.")])
    return GenericFakeChatModel(messages=replies)


def build(llm):
    def plan(state: State) -> State:
        get_stream_writer()({"progress": "planning..."})  # shows up only in stream_mode="custom"
        msg = llm.invoke(f"Make a 2-step plan to answer: {state['question']}")
        return {"plan": msg.content}  # return ONLY the keys you change

    def answer(state: State) -> State:
        get_stream_writer()({"progress": "answering..."})
        msg = llm.invoke(f"Plan: {state['plan']}\nNow answer: {state['question']}")
        return {"answer": msg.content}

    g = StateGraph(State)
    g.add_node("plan", plan)
    g.add_node("answer", answer)
    g.add_edge(START, "plan")
    g.add_edge("plan", "answer")
    g.add_edge("answer", END)
    return g.compile()


INPUT = {"question": "What is streaming?"}


def show(graph, mode: str):
    print(f"\n===== stream_mode={mode!r}")
    if mode == "all":  # several modes at once: each chunk becomes a (mode, data) tuple
        for kind, data in graph.stream(INPUT, stream_mode=["updates", "custom"]):
            print(f"  ({kind}) {data}")
        return
    for chunk in graph.stream(INPUT, stream_mode=mode):
        if mode == "messages":  # (token_chunk, metadata) - metadata says WHICH node produced it
            token, meta = chunk
            print(f"  [{meta['langgraph_node']}] {token.content!r}")
        else:
            print(f"  {chunk}")


def selftest():
    graph = build(make_llm(live=False))

    values = list(graph.stream(INPUT, stream_mode="values"))
    assert values[0] == INPUT  # first chunk is the input state itself
    assert set(values[-1]) == {"question", "plan", "answer"}  # last chunk is the full final state

    updates = list(graph.stream(INPUT, stream_mode="updates"))
    assert [list(u) for u in updates] == [["plan"], ["answer"]]  # one item per node, keyed by node name
    assert set(updates[0]["plan"]) == {"plan"}  # ...containing only what that node returned

    msgs = list(graph.stream(INPUT, stream_mode="messages"))
    assert len(msgs) > 4  # many small tokens, not one block
    assert {m["langgraph_node"] for _, m in msgs} == {"plan", "answer"}

    custom = list(graph.stream(INPUT, stream_mode="custom"))
    assert custom == [{"progress": "planning..."}, {"progress": "answering..."}]

    kinds = {k for k, _ in graph.stream(INPUT, stream_mode=["updates", "custom"])}
    assert kinds == {"updates", "custom"}
    print("selftest ok: values, updates, messages, custom, multi-mode")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        selftest()
    else:
        live = "--live" in args
        modes = [a for a in args if a != "--live"] or ["all"]
        graph = build(make_llm(live))
        for m in (["values", "updates", "messages", "custom", "all"] if modes == ["all"] and not live else modes):
            show(graph, m)
