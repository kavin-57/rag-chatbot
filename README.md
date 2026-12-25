# RAG Document Q&A Chatbot

Ask questions about your own documents. Everything runs on your computer: [Ollama](https://ollama.com) for the language model, ChromaDB for search and FastAPI for the web app.

## How it works

```
upload -> split into chunks -> embed (all-MiniLM-L6-v2) -> ChromaDB
question -> find the closest chunks -> prompt Ollama with them -> answer + sources
```

## Run it

1. Install Ollama from https://ollama.com/download and start it.
2. Then:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Open http://localhost:8000. The first start downloads the `tinyllama` and embedding models, so it needs a connection and takes a while.

### With Docker

```powershell
docker compose up --build
```

Stop a locally installed Ollama first, as both use port 11434.

## Configuration

Set these as environment variables.

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_MODEL` | `tinyllama` | Model to answer with |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama address |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `500` / `50` | Characters per chunk and overlap |
| `TOP_K` | `3` | Chunks sent to the model |
| `MAX_UPLOAD_MB` | `20` | Largest file accepted |
| `API_HOST` / `API_PORT` | `127.0.0.1` / `8000` | Where the app listens |
| `DATA_DIR` | project folder | Where documents, the index and logs go |

Supported files: TXT, MD, PDF (with text, not scans), CSV, JSON, PY, HTML.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | App and Ollama status |
| GET | `/api/model/info` | Model details |
| POST | `/api/chat` | `{"question": "...", "top_k": 3}` |
| POST | `/api/upload` | Upload files |
| GET | `/api/documents` | List documents |
| DELETE | `/api/documents/{name}` | Delete one |
| DELETE | `/api/documents` | Delete all |

Interactive docs: http://localhost:8000/docs. To add a folder from the command line: `python ingest.py --path ./my_docs`.

## Tests

```powershell
python -m pytest
```

They use a temporary folder, so your documents are not touched.

## Notes

- There is no sign-in, so the app listens on this computer only.
- `tinyllama` is small and fast but often inaccurate. For better answers, pull a larger model and set `OLLAMA_MODEL`.
