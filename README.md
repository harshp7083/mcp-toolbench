# Toolbench — MCP-Powered Chat Application

A full-stack chat application demonstrating how a Large Language Model (LLM)
can use the **Model Context Protocol (MCP)** to access external tools.

The application consists of:

- A FastAPI backend
- A local Ollama LLM
- An MCP client
- A custom MCP server
- A web-based chat frontend

The MCP server provides tools for:

- Getting the current time in any timezone
- Listing files in a sandbox directory
- Reading text files from the sandbox

---

## Architecture

```text
project-root/
│
├── backend/
│   ├── main.py
│   ├── llm_service.py
│   ├── mcp_client.py
│   ├── mcp_server.py
│   ├── sandbox/
│   │   └── welcome.txt
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── styles.css
│   └── js/
│       └── chat_logic.js
│
├── .gitignore
└── README.md
```

### How the components communicate

```text
                    ┌─────────────────┐
                    │    Frontend     │
                    │  HTML/CSS/JS    │
                    └────────┬────────┘
                             │
                             │ HTTP
                             ▼
                    ┌─────────────────┐
                    │    FastAPI      │
                    │   Backend       │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Local Ollama   │
                    │      LLM        │
                    └────────┬────────┘
                             │
                       Tool request
                             │
                             ▼
                    ┌─────────────────┐
                    │    MCP Client   │
                    └────────┬────────┘
                             │
                         stdio/MCP
                             │
                             ▼
                    ┌─────────────────┐
                    │    MCP Server   │
                    │  mcp_server.py  │
                    └────────┬────────┘
                             │
                  ┌──────────┼──────────┐
                  ▼          ▼          ▼
                Time      Directory    File
                Tool        Tool       Tool
```

---

# Requirements

Make sure the following are installed:

- Python 3
- Git
- Ollama
- A local Ollama model
- A modern web browser

No paid API key is required when using Ollama locally.

---

# 1. Install Ollama

Install Ollama on your system.

After installation, verify it:

```bash
ollama --version
```

Start the Ollama server if it is not already running:

```bash
ollama serve
```

If you see:

```text
bind: address already in use
```

Ollama is already running, so you do **not** need to start another
Ollama server.

---

# 2. Download an Ollama Model

For example:

```bash
ollama pull qwen3:4b
```

Check that the model is installed:

```bash
ollama list
```

You should see:

```text
qwen3:4b
```

Test the model:

```bash
ollama run qwen3:4b
```

Then type:

```text
What is 2 + 2?
```

Exit Ollama with:

```text
/bye
```

---

# 3. Backend Setup

From the project root:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python3 -m venv ../.venv
```

Activate it:

```bash
source ../.venv/bin/activate
```

Install the required Python packages:

```bash
pip install -r requirements.txt
```

---

# 4. Environment Configuration

If the project contains `.env.example`, create the local environment file:

```bash
cp .env.example .env
```

The `.env` file is for local configuration only and should **not** be
committed to Git.

It is already excluded through `.gitignore`.

---

# 5. Start the FastAPI Backend

From the `backend` directory:

```bash
uvicorn main:app --reload --port 8000
```

The backend will run at:

```text
http://localhost:8000
```

You can verify that the backend is running by opening:

```text
http://localhost:8000/api/health
```

The health endpoint should report that the MCP connection is active:

```json
{
  "mcp_connected": true
}
```

Keep this terminal running.

---

# 6. MCP Server

The MCP server is implemented in:

```text
backend/mcp_server.py
```

It provides three tools.

### `get_current_time`

Returns the current date and time for a requested IANA timezone.

Example:

```text
Asia/Kolkata
America/New_York
Asia/Tokyo
```

### `list_directory`

Lists the files and folders inside:

```text
backend/sandbox/
```

### `read_text_file`

Reads a text file from the sandbox directory.

For example:

```text
welcome.txt
```

## Starting the MCP Server

The MCP server does **not** need to be started manually.

When the FastAPI application starts, `mcp_client.py` launches:

```text
mcp_server.py
```

as a subprocess using the MCP stdio transport.

Therefore, starting the FastAPI backend automatically starts its MCP
server dependency.

```bash
uvicorn main:app --reload --port 8000
```

The MCP server is then connected to the FastAPI application through the
MCP client.

---

# 7. Frontend Setup

Open a **new terminal**.

From the project root:

```bash
cd frontend
```

Start a simple static HTTP server:

```bash
python3 -m http.server 5500
```

The frontend will be available at:

```text
http://localhost:5500
```

Open that address in your browser.

The frontend communicates with the FastAPI backend at:

```text
http://localhost:8000
```

The backend URL is configured in:

```text
frontend/js/chat_logic.js
```

using:

```javascript
const API_BASE = "http://localhost:8000";
```

---

# 8. Running the Complete Application

You need two terminals.

## Terminal 1 — Backend

From the project root:

```bash
cd backend
source ../.venv/bin/activate
uvicorn main:app --reload --port 8000
```

This starts:

```text
FastAPI
   +
MCP Client
   +
MCP Server
```

The MCP server is automatically launched by the backend.

## Terminal 2 — Frontend

From the project root:

```bash
cd frontend
python3 -m http.server 5500
```

Then open:

```text
http://localhost:5500
```

Ollama should also be running locally with the selected model.

---

# 9. Testing the MCP Tools

Open the web application and try the following messages.

### Test 1 — Current Time

```text
What time is it in Tokyo?
```

The LLM should use:

```text
get_current_time
```

The UI displays an MCP tool log similar to:

```text
mcp:get_current_time({"timezone":"Asia/Tokyo"})
```

---

### Test 2 — List Files

```text
List the files in the sandbox.
```

The MCP server should call:

```text
list_directory
```

The response should include:

```text
welcome.txt
```

---

### Test 3 — Read a File

```text
Read welcome.txt.
```

The MCP server should call:

```text
read_text_file
```

and return the contents of:

```text
backend/sandbox/welcome.txt
```

---

### Test 4 — Normal Question

```text
What is 25 × 4?
```

This question does not require external information, so the LLM can answer
without using an MCP tool.

No MCP tool log should appear for this request.

---

# 10. MCP Tool Flow

When a user sends a message, the following process occurs:

```text
User
 │
 ▼
Frontend
 │
 │ POST /api/chat
 ▼
FastAPI
 │
 ▼
LLM
 │
 ├── Does the question require a tool?
 │
 ├── No ───────────────► Return answer
 │
 └── Yes
       │
       ▼
   MCP Client
       │
       ▼
   MCP Server
       │
       ▼
   Execute tool
       │
       ▼
   Tool result
       │
       ▼
      LLM
       │
       ▼
   Final answer
       │
       ▼
    Frontend
```

This demonstrates an agentic tool-use workflow where the model can decide
when an MCP tool is required.

---

# 11. Sandbox Security

The filesystem tools are restricted to:

```text
backend/sandbox/
```

The MCP server prevents paths from escaping this directory.

Therefore, the LLM cannot directly browse arbitrary files on the computer.

Only files placed inside the sandbox directory can be accessed by:

```text
list_directory
read_text_file
```

---

# 12. Project Features

- FastAPI REST backend
- Local Ollama LLM
- Model Context Protocol (MCP)
- Custom MCP server
- MCP stdio transport
- Automatic MCP server lifecycle
- Current-time tool
- Sandboxed filesystem tools
- Tool-use logging in the frontend
- Chat history
- Responsive web interface
- No paid LLM API required

---

# 13. Important Files

| File | Purpose |
|---|---|
| `backend/main.py` | FastAPI application and API routes |
| `backend/llm_service.py` | LLM communication and tool-use loop |
| `backend/mcp_client.py` | MCP client and session management |
| `backend/mcp_server.py` | MCP server and tool definitions |
| `backend/sandbox/` | Safe directory for filesystem tools |
| `frontend/index.html` | Chat interface |
| `frontend/css/styles.css` | Frontend styling |
| `frontend/js/chat_logic.js` | Frontend API communication |
| `backend/requirements.txt` | Python dependencies |

---

# 14. Troubleshooting

### Backend does not start

Make sure the virtual environment is activated:

```bash
source ../.venv/bin/activate
```

Then install dependencies:

```bash
pip install -r requirements.txt
```

---

### Ollama is not responding

Check:

```bash
ollama list
```

If necessary, start the server:

```bash
ollama serve
```

Then test:

```bash
ollama run qwen3:4b
```

---

### MCP shows as disconnected

Check the FastAPI terminal for MCP errors.

Then open:

```text
http://localhost:8000/api/health
```

The expected result is:

```json
{
  "mcp_connected": true
}
```

---

### Frontend cannot connect to backend

Make sure both servers are running:

Backend:

```text
http://localhost:8000
```

Frontend:

```text
http://localhost:5500
```

Also verify that `frontend/js/chat_logic.js` contains:

```javascript
const API_BASE = "http://localhost:8000";
```

---

# 15. Security

The following files should remain local and should not be committed:

```text
.env
.venv/
__pycache__/
*.pyc
```

The `.env` file may contain private credentials or configuration.

---

# License

This project was created as an academic assignment demonstrating
Model Context Protocol integration with a local LLM.