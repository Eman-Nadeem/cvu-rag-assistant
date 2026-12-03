# CVU Helpdesk: Domain-Specific RAG Knowledge Assistant

A retrieval-augmented generation (RAG) assistant that answers student questions about the policies of a fictional university, **Crescent Valley University (CVU)**. Every answer cites the document and chunk it came from, and the assistant says when it cannot find the answer.

**Users:** students and staff. **Problem:** students wait for the admissions, accounts and exam offices to answer routine policy questions (fees, deadlines, rules). The assistant answers them instantly from official documents.

## Features

- 26 synthetic documents (PDF, DOCX, TXT, MD, CSV) with metadata: category, version, effective date, access level and status
- LangChain loaders, text cleaning and `RecursiveCharacterTextSplitter` (3 chunk configs compared)
- Local embeddings (`all-MiniLM-L6-v2`) in a persistent **Chroma** index with incremental indexing: unchanged files are not re-embedded
- **Dense**, **BM25** and **Hybrid (RRF)** retrieval with top-k, category/file filters, a current-version filter and a relevance threshold
- Labelled context, chunk-level citations with snippets, rejection of invalid or missing citations, a number grounding check and abstention
- Role-based access (student / staff) enforced in the backend **before** retrieval
- FastAPI backend and Streamlit frontend; evaluation on 61 independent questions

## Model provider

**Ollama** (local) with `llama3.2:3b`. It is free and private, and no API key is needed.
**Limitations:** it runs on the CPU (about 20 s per answer), it is a small model that sometimes misreads details or hallucinates, and it needs about 2 GB of disk space and 4 GB of RAM.

## Project structure

```
├── data/
│   ├── documents/          # 26 source documents
│   ├── metadata.csv        # source, category, version, effective date, access level
│   └── chroma/             # vector index (created automatically)
├── src/
│   ├── make_dataset.py     # generates the synthetic documents
│   ├── ingest.py           # loading, cleaning, chunking
│   ├── vector_store.py     # embeddings + Chroma + incremental indexing
│   ├── retrieval.py        # dense, BM25, hybrid RRF, filters, access control
│   ├── rag.py              # prompt, LLM, citation validation, abstention
│   ├── api.py              # FastAPI backend
│   └── evaluate.py         # evaluation metrics
├── frontend/app.py         # Streamlit UI
├── notebooks/
│   └── cvu_rag_walkthrough.ipynb  # step-by-step demo of every stage, with outputs
├── eval/
│   ├── eval_dataset.json   # 61 evaluation cases
│   ├── make_eval_dataset.py
│   └── results/            # metrics.json, CSV results
├── EVALUATION_REPORT.md
├── requirements.txt
└── .env.example
```

## Setup (Windows)

Requirements: **Python 3.12** and **Ollama**.

```powershell
# 1. Virtual environment
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 2. Configuration
copy .env.example .env

# 3. Local LLM
ollama pull llama3.2:3b
```

For Mac or Linux, use `source .venv/bin/activate` and `cp .env.example .env`.

## Running

```powershell
python src\vector_store.py                  # build the index (first run downloads the embedding model)
uvicorn api:app --app-dir src --reload      # terminal 1: backend, docs at http://127.0.0.1:8000/docs
streamlit run frontend\app.py               # terminal 2: frontend
```

**Notebook walkthrough:** `jupyter notebook notebooks\cvu_rag_walkthrough.ipynb` runs each stage step by step: dataset, chunking comparison, index reuse, the three retrieval methods, filters, access control, generation with citations, the security tests and the evaluation results. It is saved with its outputs.

The chunk configuration is set by `CHUNK_CONFIG` in `.env` (default `C`, the final choice).

**Demo API keys** (from `.env`): `student-demo-key` and `staff-demo-key`.

## API

All endpoints except `/health` need the `X-API-Key` header.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Application, model and index status |
| POST | `/ask` | Ask a question (`question`, `method`, `top_k`, `categories`, `sources`, `current_only`, `min_relevance`) |
| GET | `/sources` | List the documents the caller's role can access |
| POST | `/upload` | Upload and index a document (**staff only**, max 5 MB, pdf/docx/txt/md/csv) |
| GET | `/metrics` | Latest evaluation results |

## Evaluation

```powershell
python src\evaluate.py --retrieval-only     # chunking + retrieval comparison (about 1 minute)
python src\evaluate.py                      # full pipeline (about 20 minutes on CPU)
```

**Final configuration:** chunk size 1000 / overlap 150, hybrid retrieval, top-k 3.

| Metric | Value |
|---|---|
| Hit@1 / Hit@3 / MRR@3 (chunk-level) | 0.951 / 0.976 / 0.959 |
| Answer accuracy | 85.4% |
| Abstention accuracy | 95.0% |
| Citation validity | 100% |
| Restricted leaks | 0 |
| Average latency | 19.5 s |

See [EVALUATION_REPORT.md](EVALUATION_REPORT.md) for the full comparison, the failure analysis and the proposed improvements.

## Security measures

- The API key decides the role on the server; the frontend cannot change it.
- Restricted chunks are removed before dense and BM25 search.
- Prompt-injection patterns are blocked, and the system prompt treats document text as data, not instructions.
- Input is validated (empty, too long, wrong type) and uploads are checked (file type, size, file name).
- LLM errors and unexpected errors return clean messages instead of crashing.

## Data

All documents are synthetic and created for this assignment (`src/make_dataset.py`). They contain no real or confidential information.