"""
LLM Service.

Owns all communication with the Anthropic API. Given a user message and chat
history, it:

  1. Asks Claude to respond, offering it the MCP tools as available tools.
  2. If Claude asks to call a tool (stop_reason == "tool_use"), executes that
     tool via the MCP client and feeds the result back to Claude.
  3. Repeats until Claude produces a final text answer.

This loop is what makes it "agentic" rather than a single request/response —
the model decides for itself whether it needs a tool, which tool, and with
what arguments.
"""

import os

from anthropic import Anthropic
from dotenv import load_dotenv

from mcp_client import mcp_client

load_dotenv()

MODEL_NAME = "claude-sonnet-4-6"
MAX_TOOL_ROUNDS = 5  # safety cap so a confused model can't loop forever

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = (
    "You are a helpful assistant with access to tools via the Model Context "
    "Protocol (MCP). Use a tool whenever the user's question needs live "
    "information you wouldn't otherwise know (current time, file contents, "
    "directory listings). Otherwise just answer directly. Be concise."
)


async def get_chat_response(user_message: str, history: list[dict]) -> dict:
    """
    Run one full chat turn, including any tool-use rounds.

    Returns a dict:
        {
            "reply": "<final text shown to the user>",
            "tool_calls": [{"name": ..., "input": {...}}, ...]  # for UI display
        }
    """
    messages = history + [{"role": "user", "content": user_message}]
    tools = await mcp_client.list_tools()
    tool_calls_made = []

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.messages.create(
            model=MODEL_NAME,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=tools if tools else None,
        )

        if response.stop_reason != "tool_use":
            final_text = "".join(
                block.text for block in response.content if block.type == "text"
            )
            return {"reply": final_text, "tool_calls": tool_calls_made}

        # The model wants to use one or more tools. Run each one via MCP and
        # feed the results back before asking the model to continue.
        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            tool_calls_made.append({"name": block.name, "input": block.input})
            result_text = await mcp_client.call_tool(block.name, block.input)
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_text,
                }
            )

        messages.append({"role": "user", "content": tool_results})

    return {
        "reply": "I made too many tool calls without reaching an answer — please rephrase your question.",
        "tool_calls": tool_calls_made,
    }
