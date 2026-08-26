# Toolbench — MCP-powered Chat App

A full-stack chat application where a FastAPI backend uses an MCP
(Model Context Protocol) client to give a local LLM access to live tools.

The application uses **Qwen3 4B running locally through Ollama**, so no
paid external LLM API or API key is required.

The MCP server provides three tools:

- Get the current time in any timezone
- List files in a sandboxed directory
- Read text files from the sandbox

The LLM decides when an MCP tool is required, calls the tool through the
MCP client, receives the result, and then produces the final answer.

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
│   └── requirements.txt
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