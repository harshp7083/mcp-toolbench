"""
LLM Service using local Ollama + Qwen3.

The local LLM decides whether it needs an MCP tool.
The MCP client then executes the selected tool and returns the result
to the LLM for the final answer.

No Anthropic API key or internet API credits are required.
"""

from ollama import AsyncClient

from mcp_client import mcp_client


MODEL_NAME = "qwen3:4b"
MAX_TOOL_ROUNDS = 5

ollama_client = AsyncClient(host="http://localhost:11434")


SYSTEM_PROMPT = """
You are a helpful assistant with access to tools through the Model
Context Protocol (MCP).

Use an MCP tool whenever the user's question requires:
- the current date or time
- files or directories in the MCP sandbox
- reading the contents of a sandbox file

Available MCP tools will be provided to you automatically.

Do not invent tool results.

For normal questions that do not require a tool, answer directly.

Be concise and helpful.
"""


async def get_chat_response(
    user_message: str,
    history: list[dict],
) -> dict:
    """
    Run one chat turn using Qwen3 and MCP tools.

    The LLM decides whether to call an MCP tool.
    """

    # Get MCP tools
    tools = await mcp_client.list_tools()

    # Convert MCP tool schemas to Ollama's tool format.
    ollama_tools = []

    for tool in tools:
        ollama_tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["input_schema"],
                },
            }
        )

    # Build conversation
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        }
    ]

    # Add previous conversation
    messages.extend(history)

    # Add current user message
    messages.append(
        {
            "role": "user",
            "content": user_message,
        }
    )

    tool_calls_made = []

    # Agent/tool loop
    for _ in range(MAX_TOOL_ROUNDS):

        response = await ollama_client.chat(
            model=MODEL_NAME,
            messages=messages,
            tools=ollama_tools if ollama_tools else None,
            stream=False,
        )

        assistant_message = response.message

        # If the model requested tools, execute them.
        if assistant_message.tool_calls:

            # Add the assistant's tool-call message to conversation.
            messages.append(assistant_message)

            for tool_call in assistant_message.tool_calls:

                tool_name = tool_call.function.name
                arguments = tool_call.function.arguments

                tool_calls_made.append(
                    {
                        "name": tool_name,
                        "input": arguments,
                    }
                )

                # Execute through MCP.
                result = await mcp_client.call_tool(
                    tool_name,
                    arguments,
                )

                # Give MCP result back to the LLM.
                messages.append(
                    {
                        "role": "tool",
                        "content": result,
                        "tool_name": tool_name,
                    }
                )

            # Ask Qwen for the final answer.
            continue

        # No tool call = final answer.
        final_text = assistant_message.content or ""

        return {
            "reply": final_text,
            "tool_calls": tool_calls_made,
        }

    return {
        "reply": (
            "I reached the maximum number of tool calls. "
            "Please try asking the question again."
        ),
        "tool_calls": tool_calls_made,
    }