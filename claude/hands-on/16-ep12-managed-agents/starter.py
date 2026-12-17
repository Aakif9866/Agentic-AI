"""Ep 12 — Claude Managed Agents. Fill in the TODOs while watching.

  uv run python 16-ep12-managed-agents/starter.py setup   # once: environment + agent -> ids.json
  uv run python 16-ep12-managed-agents/starter.py run     # every run: new session + stream
Beta feature; billed for session runtime + tokens.
"""

import json
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()
IDS = Path(__file__).parent / "ids.json"


def setup():
    environment = client.beta.environments.create(
        name="course-env",
        config={"type": "cloud", "networking": {"type": "limited", "allow_package_managers": True}},
    )
    agent = client.beta.agents.create(
        name="Course Coding Assistant",
        model="claude-opus-5-5",
        system="You are a concise coding assistant. Run code to verify answers.",
        tools=[
            {
                "type": "agent_toolset_20260401",
                "default_config": {"enabled": True, "permission_policy": {"type": "auto"}},
                "configs": [
                    {"name": "web_fetch", "enabled": False},
                    {"name": "web_search", "enabled": False},
                ],
            },
            # TODO step 4: custom tool {"type": "custom", "name": "get_order_status", "description": ..., "input_schema": {...}}
        ],
    )
    IDS.write_text(json.dumps({"environment_id": environment.id, "agent_id": agent.id, "agent_version": agent.version}))
    print("saved", IDS.read_text())


def run(task: str = "Write and run a Python script that prints all primes below 50."):
    ids = json.loads(IDS.read_text())
    session = client.beta.sessions.create(
        agent={"type": "agent", "id": ids["agent_id"], "version": ids["agent_version"]},
        environment_id=ids["environment_id"],
    )
    print(f"Trace: https://platform.claude.com/workspaces/default/sessions/{session.id}")

    with client.beta.sessions.events.stream(session_id=session.id) as stream:  # stream FIRST
        client.beta.sessions.events.send(
            session_id=session.id,
            events=[{"type": "user.message", "content": [{"type": "text", "text": task}]}],
        )
        for event in stream:
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        print(block.text, end="", flush=True)
            elif event.type == "agent.custom_tool_use":
                # TODO step 4: run your function, then send
                # {"type": "user.custom_tool_result", "custom_tool_use_id": event.id, "content": [{"type": "text", "text": ...}]}
                print(f"\n[custom tool] {event.name} {event.input}")
            elif event.type in ("agent.tool_use", "agent.mcp_tool_use") and getattr(event, "evaluated_permission", None) == "ask":
                # TODO step 5: ask the user; deny by default when unattended
                client.beta.sessions.events.send(
                    session_id=session.id,
                    events=[{"type": "user.tool_confirmation", "tool_use_id": event.id, "result": "deny"}],
                )
            elif event.type == "session.status_idle":
                if event.stop_reason.type != "requires_action":
                    print("\n--- idle ---")
                    break
            elif event.type == "session.status_terminated":
                print("\n--- terminated ---")
                break


if __name__ == "__main__":
    {"setup": setup, "run": run}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
