"""Ep 07 — Structured output handling. Fill in the TODOs while watching."""

import asyncio
import json
from pathlib import Path

import anthropic
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()
client = anthropic.Anthropic()
MODEL = "claude-opus-5-5"
HERE = Path(__file__).parent
TEXT = (HERE / "invoice.txt").read_text()


class Invoice(BaseModel):
    vendor: str
    invoice_number: str
    date: str = Field(description="ISO date YYYY-MM-DD")
    total: float
    currency: str = Field(description="ISO 4217 code, e.g. USD")
    # TODO: line_items: list[LineItem]


def way1_parse():
    resp = client.messages.parse(
        model=MODEL,
        max_tokens=4096,
        messages=[{"role": "user", "content": f"Extract the invoice:\n\n{TEXT}"}],
        output_format=Invoice,
    )
    print(resp.stop_reason, resp.parsed_output)


def way2_json_schema():
    # TODO: client.messages.create(..., output_config={"format": {"type": "json_schema", "schema": Invoice.model_json_schema()}})
    #       then Invoice.model_validate(json.loads(text_block.text))
    raise NotImplementedError


def way3_strict_tool():
    # TODO: tool {"name": "record_invoice", "input_schema": <schema with additionalProperties False>, "strict": True}
    #       tool_choice stays auto; read the tool_use block's .input
    raise NotImplementedError


async def way4_agent_sdk():
    options = ClaudeAgentOptions(
        cwd=str(HERE),
        allowed_tools=["Read"],
        output_format={"type": "json_schema", "schema": Invoice.model_json_schema()},
    )
    async for message in query(prompt="Read invoice.txt and extract it.", options=options):
        if isinstance(message, ResultMessage):
            print(json.dumps(message.structured_output, indent=2))


if __name__ == "__main__":
    way1_parse()
    # asyncio.run(way4_agent_sdk())
