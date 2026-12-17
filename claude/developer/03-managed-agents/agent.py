"""Managed Agents: Anthropic hosts the agent loop AND the sandbox container its tools run in.

Flow: Environment (once) -> Agent (once) -> Session (every run) -> stream events.
First run creates the environment + agent and prints their IDs; export them so later runs reuse them:
    export ENVIRONMENT_ID=env_...  AGENT_ID=agent_...
"""
import json
import os

import anthropic

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY


def get_or_create_ids() -> tuple[str, str]:
    env_id, agent_id = os.environ.get("ENVIRONMENT_ID"), os.environ.get("AGENT_ID")
    if not env_id:
        env = client.beta.environments.create(
            name="course-env",
            config={"type": "cloud", "networking": {"type": "limited", "allow_package_managers": True}},
        )
        env_id = env.id
        print(f"Created environment: export ENVIRONMENT_ID={env_id}")
    if not agent_id:
        agent = client.beta.agents.create(
            name="Course Assistant",
            model="claude-sonnet-5-5",  # cheaper than the Opus default
            system="You are a concise Python assistant. Use the sandbox to run code when it helps.",
            tools=[
                {   # built-in tools (bash, files, code) that run in Anthropic's sandbox
                    "type": "agent_toolset_20260401",
                    "default_config": {"enabled": True, "permission_policy": {"type": "auto"}},
                    "configs": [
                        {"name": "web_fetch", "enabled": False},
                        {"name": "web_search", "enabled": False},
                    ],
                },
                {   # custom tool: the agent asks, YOUR code runs it and sends the result back
                    "type": "custom",
                    "name": "get_favourite_number",
                    "description": "Return the user's favourite number",
                    "input_schema": {"type": "object", "properties": {}},
                },
            ],
        )
        agent_id = agent.id
        print(f"Created agent: export AGENT_ID={agent_id}")
    return env_id, agent_id


def run_custom_tool(name: str, tool_input: dict) -> str:
    if name == "get_favourite_number":
        return "7"
    return f"Unknown tool: {name}"


def main():
    env_id, agent_id = get_or_create_ids()
    session = client.beta.sessions.create(agent=agent_id, environment_id=env_id, title="course demo")
    print(f"Session {session.id}\nTrace: https://platform.claude.com/workspaces/default/sessions/{session.id}\n")

    # Stream-first: open the stream, then send the message
    with client.beta.sessions.events.stream(session_id=session.id) as stream:
        client.beta.sessions.events.send(
            session_id=session.id,
            events=[{"type": "user.message", "content": [{"type": "text", "text":
                "Get my favourite number, then use Python in the sandbox to print its square."}]}],
        )
        for event in stream:
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        print(block.text, end="", flush=True)
            elif event.type == "agent.tool_use":
                print(f"\nTool: {event.name}")
                if event.evaluated_permission == "ask":  # paused for approval; unattended script -> deny
                    client.beta.sessions.events.send(
                        session_id=session.id,
                        events=[{"type": "user.tool_confirmation", "tool_use_id": event.id, "result": "deny"}],
                    )
            elif event.type == "agent.custom_tool_use":
                print(f"\nCustom tool: {event.name} {json.dumps(event.input)}")
                client.beta.sessions.events.send(
                    session_id=session.id,
                    events=[{"type": "user.custom_tool_result", "custom_tool_use_id": event.id,
                             "content": [{"type": "text", "text": run_custom_tool(event.name, event.input)}]}],
                )
            elif event.type == "session.status_idle":
                if event.stop_reason.type != "requires_action":  # requires_action = waiting on us
                    print("\n--- done ---")
                    break
            elif event.type == "session.status_terminated":
                print("\n--- session terminated ---")
                break


if __name__ == "__main__":
    main()
