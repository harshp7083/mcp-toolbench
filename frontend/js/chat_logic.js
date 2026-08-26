// Frontend logic for the chat UI. Talks to the FastAPI backend's /api/chat
// endpoint using fetch, keeps chat history in memory, and renders messages
// (including a small "tool log" chip whenever the backend reports the model
// used an MCP tool).

const API_BASE = "http://localhost:8000";

const form = document.getElementById("chat-form");
const input = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");
const chatInner = document.getElementById("chat-inner");
const chatHistory = document.getElementById("chat-history");
const statusDot = document.getElementById("status-dot");
const statusText = document.getElementById("status-text");

// In-memory chat history, sent back to the backend on every turn so the LLM
// has context. Kept simple: just role + text content.
let history = [];

function scrollToBottom() {
  chatHistory.scrollTop = chatHistory.scrollHeight;
}

function clearEmptyState() {
  const emptyState = chatInner.querySelector(".text-center");
  if (emptyState) emptyState.remove();
}

function renderUserMessage(text) {
  clearEmptyState();
  const row = document.createElement("div");
  row.className = "msg-row user";
  row.innerHTML = `<div class="bubble user"></div>`;
  row.querySelector(".bubble").textContent = text;
  chatInner.appendChild(row);
  scrollToBottom();
}

function renderLoading() {
  const row = document.createElement("div");
  row.className = "msg-row ai";
  row.id = "loading-row";
  row.innerHTML = `
    <div class="bubble ai loading">
      thinking
      <span class="dot-pulse"><span></span><span></span><span></span></span>
    </div>`;
  chatInner.appendChild(row);
  scrollToBottom();
}

function removeLoading() {
  const row = document.getElementById("loading-row");
  if (row) row.remove();
}

function renderAiMessage(text, toolCalls) {
  const wrapper = document.createElement("div");
  wrapper.className = "flex flex-col items-start gap-0";

  if (toolCalls && toolCalls.length > 0) {
    for (const call of toolCalls) {
      const chip = document.createElement("div");
      chip.className = "tool-log";
      const argsPreview = JSON.stringify(call.input ?? {});
      chip.textContent = `mcp:${call.name}(${argsPreview})`;
      wrapper.appendChild(chip);
    }
  }

  const row = document.createElement("div");
  row.className = "msg-row ai";
  row.innerHTML = `<div class="bubble ai"></div>`;
  row.querySelector(".bubble").textContent = text;
  wrapper.appendChild(row);

  chatInner.appendChild(wrapper);
  scrollToBottom();
}

async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    const data = await res.json();
    if (data.mcp_connected) {
      statusDot.className = "w-1.5 h-1.5 rounded-full bg-[#4FD1C5]";
      statusText.textContent = "mcp connected";
    } else {
      statusDot.className = "w-1.5 h-1.5 rounded-full bg-yellow-400";
      statusText.textContent = "mcp offline";
    }
  } catch (e) {
    statusDot.className = "w-1.5 h-1.5 rounded-full bg-red-400";
    statusText.textContent = "backend unreachable";
  }
}

async function sendMessage(message) {
  renderUserMessage(message);
  history.push({ role: "user", content: message });

  input.value = "";
  input.disabled = true;
  sendBtn.disabled = true;
  renderLoading();

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history: history.slice(0, -1) }),
    });

    if (!res.ok) {
      throw new Error(`Backend returned ${res.status}`);
    }

    const data = await res.json();
    removeLoading();
    renderAiMessage(data.reply, data.tool_calls);
    history.push({ role: "assistant", content: data.reply });
  } catch (err) {
    removeLoading();
    renderAiMessage(
      `Couldn't reach the backend (${err.message}). Is uvicorn running on ${API_BASE}?`,
      []
    );
  } finally {
    input.disabled = false;
    sendBtn.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  sendMessage(text);
});

// Enter sends, Shift+Enter adds a newline.
input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    form.requestSubmit();
  }
});

checkHealth();
setInterval(checkHealth, 15000);
