# RAG Document Chatbot
 
A document question-answering chatbot built on Retrieval-Augmented Generation (RAG). Upload PDF, DOCX or TXT files, then chat with a locally hosted LLM that answers using the content of your documents. Conversations are saved per session, so follow-up questions keep their context.
 
The project has two parts:
 
- **Backend**: a FastAPI service that handles document ingestion, vector search, LLM calls and persistence.
- **Frontend**: a Streamlit app for uploading documents and chatting through the API.
 
Everything runs locally. The LLM is served by [Ollama](https://ollama.com), embeddings are generated on your machine, and data is stored in SQLite and ChromaDB.
 
---
 
## Table of Contents
 
- [Features](#features)
- [Tech Stack](#tech-stack)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Data Model](#data-model)
- [Known Limitations](#known-limitations)
- [Author](#author)
 
---
 
## Features
 
- **Document upload** for `.pdf`, `.docx` and `.txt` files.
- **Semantic search** over all uploaded documents. Files are split into overlapping chunks, embedded and stored in a persistent ChromaDB collection.
- **Conversational Q&A.** Each question is first rewritten into a standalone question using the chat history, then answered from the retrieved context.
- **Session-based chat history.** Every user and AI message is stored in SQLite and can be retrieved by session ID.
- **Document management.** List and delete uploaded documents through the API or the UI.
- **Interactive API docs** via Swagger UI and ReDoc.
- **Streamlit UI** with a connection status check, new/clear chat, history loading and a document sidebar.
- **Configurable model and database** through environment variables.
 
## Tech Stack
 
| Layer | Technology |
|---|---|
| API framework | FastAPI, served by Uvicorn |
| Frontend | Streamlit |
| LLM | Ollama (default model `llama3.1:8b`) via `langchain-ollama` |
| Orchestration | LangChain (prompt templates, runnables, output parsers) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` via `langchain-huggingface` |
| Vector store | ChromaDB via `langchain-chroma` |
| Document loading | `PyPDFLoader`, `Docx2txtLoader`, `TextLoader` (LangChain community loaders); `pypdf` and `docx2txt` for text extraction |
| Database / ORM | SQLite with SQLModel |
| Settings | `pydantic-settings` with `.env` support |
 
## How It Works
 
**Ingestion (`POST /api/v1/upload`)**
 
1. The uploaded file is saved to `uploaded_docs/` under a UUID-based filename.
2. Its text is extracted and stored, with file metadata, in the `documents` table.
3. The file is loaded, split into chunks of 1000 characters with 200 characters of overlap, embedded with `all-MiniLM-L6-v2`, and added to the Chroma collection `my_collection`.
 
**Question answering (`POST /api/v1/chat`)**
 
1. The chat session is looked up by `session_id`, or created if none is given.
2. The session's previous messages are loaded from the database in chronological order.
3. The LLM rewrites the latest question into a standalone question, so references like "it" or "that section" are resolved from the history.
4. The retriever fetches the top 2 most similar chunks from ChromaDB.
5. The LLM answers the original question using the retrieved context and the chat history.
6. The question and answer are saved, and the session's `updated_at` timestamp is refreshed.
 
```mermaid
flowchart LR
    UI[Streamlit UI] -->|HTTP| API[FastAPI]
    API --> DB[(SQLite)]
    API --> VS[(ChromaDB)]
    API --> LLM[Ollama LLM]
    VS --> API
```
 
## Project Structure
 
```
rag_chatbot/
├── main.py                  # FastAPI app: CORS, router registration, startup DB init, / and /health
├── app.py                   # Streamlit frontend
├── config.py                # Settings (database URL, Ollama model and URL)
├── db/
│   ├── main.py              # SQLModel engine, session dependencies, init_db()
│   └── models.py            # Document, ChatSession, UserMessage, AIMessage tables
├── routes/
│   ├── api.py               # Endpoint definitions
│   ├── schemas.py           # Pydantic request/response models
│   └── service.py           # Business logic: RAG chain, chat sessions, document handling
├── rag_utensils/
│   └── utensils.py          # Document loading, splitting, embeddings, Chroma store, retriever
├── requirements.txt         # Initial dependency list
├── update_requirements.txt  # Full pinned environment (includes Streamlit)
└── .gitignore
```
 
## Getting Started
 
### Prerequisites
 
- **Python 3.11 or newer** is recommended. The pinned `numpy==2.3.4` in `update_requirements.txt` requires it.
- **[Ollama](https://ollama.com/download)** installed and running.
- Internet access on first run, so the embedding model can be downloaded from Hugging Face.
 
### 1. Clone the repository
 
```bash
git clone https://github.com/Vismaya-a/rag_chatbot.git
cd rag_chatbot
```
 
### 2. Create a virtual environment
 
```bash
python -m venv venv
 
# Windows
venv\Scripts\activate
 
# macOS / Linux
source venv/bin/activate
```
 
### 3. Install dependencies
 
```bash
pip install -r update_requirements.txt
```
 
`update_requirements.txt` is the complete pinned environment and includes Streamlit, which the frontend needs. It also lists a few Windows-specific packages (for example `pyreadline3`), so on macOS or Linux you may need to remove those lines before installing.
 
`requirements.txt` is an earlier, shorter list. It does not include Streamlit or `requests`, and it pins `PyPDF2` while the code imports `pypdf`.
 
### 4. Pull the language model
 
```bash
ollama pull llama3.1:8b
```
 
Make sure the Ollama server is running (by default at `http://localhost:11434`).
 
### 5. Start the backend
 
```bash
python main.py
```
 
or, equivalently:
 
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
 
The SQLite tables are created automatically on startup. Once the server is up:
 
- API root: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health check: http://localhost:8000/health
 
### 6. Start the frontend
 
In a second terminal, with the virtual environment active:
 
```bash
streamlit run app.py
```
 
Open the URL Streamlit prints (typically http://localhost:8501), upload a document from the sidebar and start asking questions.
 
> Run both commands from the project root. The vector store is written to `RAG_CHATBOT/chroma_db` and uploads go to `uploaded_docs/`, both relative to the directory you start the server from.
 
## Configuration
 
Settings are defined in `config.py` and can be overridden with a `.env` file in the project root.
 
| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./chatbot.db` | SQLModel/SQLAlchemy database URL |
| `OLLAMA_MODEL` | `llama3.1:8b` | Ollama model used to rewrite questions and generate answers |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Address of the Ollama server |
 
Example `.env`:
 
```env
DATABASE_URL=sqlite:///./chatbot.db
OLLAMA_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434
```
 
The Streamlit app reaches the backend at `http://localhost:8000/api/v1`. This is set as `API_BASE_URL` at the top of `app.py`; change it there if the backend runs elsewhere.
 
## API Reference
 
All endpoints below are prefixed with `/api/v1`. Full interactive documentation is available at `/docs`.
 
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/chat` | Send a message and get a RAG-based answer |
| `GET` | `/chat/{session_id}/history` | Retrieve the full conversation for a session |
| `POST` | `/upload` | Upload and index a document (multipart form, field `file`) |
| `GET` | `/documents` | List uploaded documents |
| `DELETE` | `/documents/{doc_id}` | Delete a document (returns `404` if it does not exist) |
 
Two further endpoints sit outside the prefix: `GET /` returns a status message and `GET /health` returns a health status.
 
### Examples
 
**Upload a document**
 
```bash
curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@/path/to/report.pdf"
```
 
```json
{
  "id": 1,
  "filename": "report.pdf",
  "file_size": 182340,
  "upload_date": "2026-01-01T10:30:00"
}
```
 
**Ask a question**
 
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Summarize the key points of the report"}'
```
 
```json
{
  "response": "...",
  "session_id": "b1f4c0de-..."
}
```
 
Pass the returned `session_id` in later requests to continue the same conversation:
 
```json
{ "message": "Can you expand on the second point?", "session_id": "b1f4c0de-..." }
```
 
**Get chat history**
 
```bash
curl http://localhost:8000/api/v1/chat/<session_id>/history
```
 
The response contains `user_messages`, `ai_messages` and a combined `conversation` list ordered by timestamp.
 
## Data Model
 
Defined with SQLModel in `db/models.py`.
 
| Table | Key columns |
|---|---|
| `documents` | `id`, `filename`, `file_path`, `file_size`, `upload_date`, `content` (extracted text) |
| `chat_sessions` | `id`, `session_id` (unique), `created_at`, `updated_at` |
| `user_messages` | `id`, `session_id` (FK to `chat_sessions`), `message`, `timestamp` |
| `ai_messages` | `id`, `session_id` (FK to `chat_sessions`), `message`, `timestamp` |
 
Embeddings are stored separately in ChromaDB (collection `my_collection`, persisted under `RAG_CHATBOT/chroma_db`).
 
## Known Limitations
 
These reflect the current code and are good candidates for future work.
 
- **Deleting a document does not remove its embeddings.** `DELETE /documents/{doc_id}` removes the file and the database row, but the chunks stay in ChromaDB and can still be retrieved.
- **One shared knowledge base.** All documents go into a single collection, and every chat searches all of them. There is no per-user or per-document scoping.
- **No authentication.** CORS is open to all origins (`allow_origins=["*"]`), which is meant for development.
- **Limited file validation.** The upload endpoint does not check file extensions. Only `.pdf`, `.docx` and `.txt` can be indexed, and an indexing failure is logged as a warning rather than returned as an error.
- **Retrieval depth is fixed** at the top 2 chunks (`k=2`) in `rag_utensils/utensils.py`.
- **Full history on every request.** The whole session history is sent to the model each time, so very long conversations will grow the prompt.
- **Verbose SQL logging.** The database engine is created with `echo=True`, which is useful while developing but should be turned off in production.
 
## Author
 
**Vismaya** · [GitHub @Vismaya-a](https://github.com/Vismaya-a)
 
