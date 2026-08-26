"""
FastAPI entrypoint.

Wires together the MCP client lifecycle and the /api/chat route. Run with:

    uvicorn main:app --reload --port 8000
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from llm_service import get_chat_response
from mcp_client import mcp_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: connect to the MCP server once and keep the session alive for
    # the whole life of the API process.
    await mcp_client.connect()
    yield
    # Shutdown: cleanly close the MCP session/subprocess.
    await mcp_client.close()


app = FastAPI(title="Simple MCP Chat", lifespan=lifespan)

# The frontend is served separately (e.g. via `python -m http.server`), so we
# need permissive CORS for local development. Lock this down to your real
# frontend origin in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[dict]


@app.get("/api/health")
async def health():
    return {"status": "ok", "mcp_connected": mcp_client.connected}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    # Convert plain history into the {role, content} shape the Anthropic SDK
    # expects. We keep history as simple text turns only (no tool blocks) to
    # keep the frontend contract simple — each turn's own tool-use rounds are
    # resolved fully inside get_chat_response before we ever get here.
    history = [{"role": m.role, "content": m.content} for m in req.history]

    try:
        result = await get_chat_response(req.message, history)
        return ChatResponse(reply=result["reply"], tool_calls=result["tool_calls"])
    except Exception as e:
        # Graceful handling of e.g. the Anthropic API or MCP server being
        # unreachable/timing out, per the assignment's edge-case requirement.
        return ChatResponse(
            reply=f"Sorry, something went wrong talking to the model or a tool: {e}",
            tool_calls=[],
        )
