# Personal AI Operating System (PAIOS)

**Your knowledge. Your memory. Your AI.**

PAIOS is a local-first AI assistant designed to organize personal knowledge, maintain persistent memories, process documents and retrieve relevant information using Retrieval-Augmented Generation (RAG).

The project combines Python, FastAPI, ChromaDB, SQLite, Ollama and specialized AI agents to build a personal knowledge environment.

> **Status:** Actively under development. This is an evolving engineering project, not yet a production-ready application.

## Problem Statement

Personal information is scattered across PDFs, documents, notes and conversations. Finding relevant information and remembering previous context often requires repeated manual effort.

PAIOS aims to bring this information into one searchable knowledge environment.

## Key Features

- **Document processing:** Extract and process PDF content using Docling and PyMuPDF.
- **Semantic search:** Retrieve relevant document chunks and memories using ChromaDB.
- **RAG-based question answering:** Generate answers using retrieved context and a local language model.
- **Persistent memory:** Store and retrieve personal information.
- **Conversation persistence:** Maintain conversation history using SQLite.
- **AI agent architecture:** Organize specialized agents and route requests through an orchestrator.
- **MCP integration:** Provide selected knowledge and memory capabilities through MCP tools.
- **Backend API:** Build application services using FastAPI.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| FastAPI | Backend API |
| Ollama | Local LLM runtime |
| Qwen3 | Language model |
| ChromaDB | Vector storage and semantic retrieval |
| SQLite | Conversation persistence |
| Docling | Document extraction |
| PyMuPDF | PDF processing |
| Pydantic | Data validation |
| MCP | Tool integration |

## System Architecture

The following diagram illustrates the high-level knowledge retrieval workflow.

```mermaid
flowchart TD
    A[User Input] --> B[PAIOS Application]
    B --> C[Orchestrator]
    C --> D[Memory and Document Retrieval]
    D --> E[ChromaDB]
    D --> F[Retrieved Context]
    F --> G[Ollama - Qwen3]
    G --> H[Generated Answer]
    H --> I[User]

    J[PDF Documents] --> K[Document Processing]
    K --> E
    L[Personal Memories] --> E
    M[Conversation History] --> N[SQLite]
```

## Project Structure

```text
personal-ai-operating-system/
│
├── agents/
│   ├── base_agent.py
│   └── career_agent.py
│
├── api/
│   └── main.py
│
├── database/
│   └── chroma_db.py
│
├── mcp_server/
│   ├── server.py
│   ├── test_client.py
│   └── test_memory_tools.py
│
├── services/
│   ├── answer_service.py
│   ├── chunking_services.py
│   ├── conversation_service.py
│   ├── document_service.py
│   ├── memory_service.py
│   ├── orchestrator_service.py
│   ├── pdf_service.py
│   ├── search_service.py
│   ├── shared_memory_service.py
│   └── summarization_service.py
│
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Getting Started

### Prerequisites

- Python environment compatible with the project dependencies.
- [Ollama](https://ollama.com/) installed.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/nanu-git/personal-ai-operating-system.git

cd personal-ai-operating-system
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### 4. Download the language model

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Make sure Ollama is running before using the application.

### 5. Start the application

```bash
python main.py
```

## Privacy

PAIOS follows a local-first development approach.

- Local documents and databases are excluded from Git.
- The project uses a locally running Ollama model.
- Personal information is intended to remain under the user's control.

Configuration lives in `core/config.py` and `.env` (see `.env.example`):
model/URLs, storage, chunking, relevance threshold, optional
`PAIOS_API_KEY`, and your own project names via
`PAIOS_PROJECT_ALIASES` / `PAIOS_PROJECT_KEYWORDS` (JSON) — personal
project names are deliberately not hardcoded. Manual/live check
scripts are in `scripts/manual/`; automated tests are in `tests/`.

## Roadmap

- [x] Document processing foundation
- [x] Semantic retrieval with ChromaDB
- [x] Personal memory management foundation
- [x] Conversation persistence
- [x] Initial agent architecture
- [x] MCP integration foundation
- [x] Retrieval evaluation script (`python -m evaluation.run_eval`) and hybrid search
- [ ] Further answer-grounding evaluation
- [ ] Expand specialized agents
- [ ] Add workflow automation
- [ ] Build a React and TypeScript dashboard
- [x] Automated tests (`pip install -r requirements-dev.txt && pytest`)
- [ ] Deployment

## Learning Goals

This project explores:

- Python backend development
- Retrieval-Augmented Generation (RAG)
- Vector databases and semantic search
- Local Large Language Models
- AI agent architecture
- Model Context Protocol (MCP)
- Persistent memory systems

## Author

**Nidhi Verma**

GitHub: [@nanu-git](https://github.com/nanu-git)

---

*PAIOS — Turning scattered personal information into organized, searchable knowledge.*
