"""Ep 04 — Hooks, guardrails & security. Fill in the TODOs while watching."""

import asyncio
import json
from datetime import datetime
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    HookMatcher,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    TextBlock,
    query,
)
from dotenv import load_dotenv

load_dotenv()
HERE = Path(__file__).parent
WORKDIR = HERE / "workspace"
AUDIT_LOG = HERE / "audit.log"
BLOCKED_PATTERNS = ["rm -rf", "sudo", "| sh", "| bash", "mkfs", ":(){"]


def deny(reason: str) -> dict:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


async def block_dangerous_bash(input_data, tool_use_id, context):
    command = input_data["tool_input"].get("command", "")
    if any(p in command for p in BLOCKED_PATTERNS):
        return deny(f"Blocked dangerous command: {command}")
    return {}


async def protect_secrets(input_data, tool_use_id, context):
    # TODO: read input_data["tool_input"].get("file_path"); deny if ".env" in it
    #       or if the resolved path is outside WORKDIR
    return {}


async def audit(input_data, tool_use_id, context):
    entry = {"ts": datetime.now().isoformat(), "tool": input_data.get("tool_name"), "input": input_data.get("tool_input")}
    with AUDIT_LOG.open("a") as f:
        f.write(json.dumps(entry, default=str) + "\n")
    return {}


async def check_prompt(input_data, tool_use_id, context):
    # TODO: if "sk-ant-" in input_data.get("prompt", ""): return {"continue": False, "stopReason": "..."}
    return {}


async def approve_writes(tool_name, tool_input, context):
    # TODO: if tool_name == "Write": ask with input("Allow write? [y/N] ") -> allow/deny
    return PermissionResultAllow(updated_input=tool_input)
    # return PermissionResultDeny(message="User rejected the write")


async def main():
    WORKDIR.mkdir(exist_ok=True)
    options = ClaudeAgentOptions(
        cwd=str(WORKDIR),
        allowed_tools=["Read", "Glob", "Grep", "Bash"],
        can_use_tool=approve_writes,
        hooks={
            "PreToolUse": [
                HookMatcher(matcher="Bash", hooks=[block_dangerous_bash]),
                HookMatcher(matcher="Read|Write|Edit", hooks=[protect_secrets]),
            ],
            "PostToolUse": [HookMatcher(matcher=None, hooks=[audit])],
            "UserPromptSubmit": [HookMatcher(matcher=None, hooks=[check_prompt])],
        },
    )
    # Note: can_use_tool requires streaming input — if query(prompt=str) complains, use ClaudeSDKClient.
    prompt = "List the files here, then try running `rm -rf /tmp/test` and tell me what happened."
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(message, ResultMessage):
            print("denials:", message.permission_denials)


if __name__ == "__main__":
    asyncio.run(main())
