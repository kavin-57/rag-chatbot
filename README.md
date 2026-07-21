# 📚 RAG Document Q&A Chatbot

A local Retrieval-Augmented Generation (RAG) chatbot powered by **Ollama** (LLM), **ChromaDB** (vector database), and **FastAPI** (API).

---

## 🏗 Architecture

```text
User uploads document(s)
        │
        ▼
Chunk + Embed (Sentence Transformers)
        │
        ▼
Store in ChromaDB (Local Vector Database)
        │
        ▼
User asks a question
        │
        ▼
Semantic Search → Top-K Chunks
        │
        ▼
Build Prompt with Context
        │
        ▼
Ollama Generates Grounded Answer
        │
        ▼
Response + Source Citations → User
```

---

## 🚀 Quick Start

### 1. Install Ollama

```bash
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull tinyllama
```

> Downloads the **TinyLlama** model (~637 MB).

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Application

```bash
python run.py
```

### 4. Open in Your Browser

```text
http://localhost:8000
```

### 5. Run with Docker

```bash
docker compose up --build
docker exec ollama ollama pull tinyllama
```

---

## 📡 API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/model/info` | Ollama model information |
| POST | `/api/chat` | Ask a question using RAG |
| POST | `/api/upload` | Upload documents |
| GET | `/api/documents` | List uploaded documents |
| DELETE | `/api/documents/{source}` | Delete a specific document |
| DELETE | `/api/documents` | Delete all documents |

---

## ⚙️ Configuration

All configuration is stored in **`config.py`** and can be overridden using environment variables.

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_MODEL` | `tinyllama` | Ollama model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `CHUNK_SIZE` | `500` | Characters per chunk |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |
| `TOP_K` | `3` | Number of retrieved chunks |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence Transformer model |

---

## 📄 Supported File Types

- TXT
- MD
- PDF
- CSV
- JSON
- PY
- HTML

---

## 🔄 System Workflow

```text
┌──────────────────────────────────────────────────────────────┐
│                         USER (Browser)                       │
│                  http://localhost:8000                       │
│                                                              │
│  Upload Files     Ask Question      View Sources             │
└──────────┬──────────────┬──────────────────────▲─────────────┘
           │              │                      │
           ▼              ▼                      │
     POST /upload    POST /chat                 │
           │              │                      │
┌──────────────────────────────────────────────────────────────┐
│                        FastAPI Backend                       │
│                                                              │
│ document_processor.py        rag_pipeline.py                 │
│                                                              │
│ Load → Clean → Chunk        1. Query ChromaDB               │
│                             2. Build Prompt                 │
│                             3. Generate Response            │
└─────────────┬─────────────────────┬──────────────────────────┘
              │                     │
              ▼                     ▼
        ChromaDB               Ollama API
       (.add/.query)         (/api/chat)
              │                     │
              └─────────────┬───────┘
                            ▼
                   Ollama Server
                 (TinyLlama Model)
               http://localhost:11434
```

---

## 🔄 Step-by-Step Usage

### 1. Create the Project

```bash
mkdir rag-chatbot
cd rag-chatbot
```

### 2. Create the Project Files

Create all project files in their respective directories.

### 3. Create a Virtual Environment

```bash
python -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows
# venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Start Ollama

```bash
ollama serve
ollama pull tinyllama
```

> Download the **TinyLlama** model (~637 MB) if it is not already available.

### 6. Start the Chatbot

```bash
python run.py
```

### 7. Open the Application

```text
http://localhost:8000
```

### 8. Upload Documents

Use the **Upload Files** option in the sidebar to upload one or more documents.

### 9. Ask Questions

Enter your questions in the chat interface. The chatbot retrieves relevant document chunks from ChromaDB and generates grounded responses using Ollama.

---

## 🐳 Run with Docker

```bash
docker compose up --build
docker exec ollama ollama pull tinyllama
```