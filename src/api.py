"""Step 8: FastAPI backend.

Run from the project folder:
    uvicorn api:app --app-dir src --reload

Then open http://127.0.0.1:8000/docs to try the endpoints.
"""
import csv
import json
import os
import re
from contextlib import asynccontextmanager
from datetime import date
from enum import Enum

import requests
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

import retrieval
from ingest import DOCS_DIR, LOADERS, META_FILE, ROOT
from rag import MAX_QUESTION_CHARS, OLLAMA_BASE_URL, OLLAMA_MODEL, answer_question
from vector_store import build_index, get_embeddings, get_vector_store

load_dotenv()

# ---------------------------------------------------------------------------
# Authentication: the API key decides the role. The role is NEVER taken from
# the request body, so the frontend cannot "pretend" to be staff.
# ---------------------------------------------------------------------------
API_KEYS = {
    os.getenv("STUDENT_API_KEY", "student-demo-key"): "student",
    os.getenv("STAFF_API_KEY", "staff-demo-key"): "staff",
}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024          # 5 MB
INDEX_CONFIG = os.getenv("CHUNK_CONFIG", "C")
METRICS_FILE = ROOT / "eval" / "results" / "metrics.json"
CATEGORIES = ["admissions", "fees", "exams", "student_life", "academic_policies"]


def get_role(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    role = API_KEYS.get(x_api_key)
    if role is None:
        raise HTTPException(status_code=401, detail="Missing or invalid API key.")
    return role


def require_staff(role: str = Depends(get_role)) -> str:
    if role != "staff":
        raise HTTPException(status_code=403, detail="Only staff can upload documents.")
    return role


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_embeddings()                       # load the embedding model once at startup
    build_index(INDEX_CONFIG)              # index any new/changed files
    yield


app = FastAPI(title="CVU Helpdesk RAG API", version="1.0", lifespan=lifespan)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    """Any unexpected error returns clean JSON instead of crashing."""
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


# ------------------------------- models ------------------------------------

class Method(str, Enum):
    dense = "dense"
    bm25 = "bm25"
    hybrid = "hybrid"


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=MAX_QUESTION_CHARS)
    method: Method = Method.hybrid
    top_k: int = Field(3, ge=1, le=10)
    categories: list[str] | None = None
    sources: list[str] | None = None
    current_only: bool = False
    min_relevance: float = Field(0.30, ge=0.0, le=1.0)

    @field_validator("question")
    @classmethod
    def not_blank(cls, v):
        if not v.strip():
            raise ValueError("Question cannot be empty.")
        return v.strip()

    @field_validator("categories")
    @classmethod
    def valid_categories(cls, v):
        if v and any(c not in CATEGORIES for c in v):
            raise ValueError(f"Categories must be from {CATEGORIES}.")
        return v or None


# ------------------------------ endpoints ----------------------------------

@app.get("/health")
def health():
    try:
        requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2).raise_for_status()
        ollama = "running"
    except Exception:
        ollama = "not reachable"
    return {
        "status": "ok",
        "llm_provider": "Ollama (local)",
        "llm_model": OLLAMA_MODEL,
        "ollama": ollama,
        "chunk_config": INDEX_CONFIG,
        "indexed_chunks": get_vector_store(INDEX_CONFIG)._collection.count(),
    }


@app.post("/ask")
def ask(body: AskRequest, role: str = Depends(get_role)):
    return answer_question(
        body.question, method=body.method.value, top_k=body.top_k, role=role,
        categories=body.categories, sources=body.sources,
        current_only=body.current_only, min_relevance=body.min_relevance,
        config=INDEX_CONFIG,
    )


def read_metadata() -> list[dict]:
    with open(META_FILE, encoding="utf-8") as f:
        return list(csv.DictReader(f))


@app.get("/sources")
def sources(role: str = Depends(get_role)):
    allowed = retrieval.ROLE_ACCESS[role]
    docs = [{k: r[k] for k in ("doc_id", "filename", "title", "category", "version",
                                "effective_date", "status", "access_level")}
            for r in read_metadata() if r["access_level"] in allowed]
    return {"role": role, "count": len(docs), "sources": docs}


@app.post("/upload")
async def upload(
    file: UploadFile = File(...),
    title: str = Form(..., min_length=3, max_length=120),
    category: str = Form(...),
    version: str = Form("1.0"),
    effective_date: date = Form(...),
    access_level: str = Form("public"),
    role: str = Depends(require_staff),
):
    # ---- validate ----
    name = os.path.basename(file.filename or "")
    ext = os.path.splitext(name)[1].lower()
    if ext not in LOADERS:
        raise HTTPException(400, f"File type {ext or '?'} not allowed. Use {list(LOADERS)}.")
    if not re.fullmatch(r"[\w\-. ]{1,100}", name):
        raise HTTPException(400, "Invalid file name.")
    if category not in CATEGORIES:
        raise HTTPException(400, f"Category must be one of {CATEGORIES}.")
    if access_level not in ("public", "staff"):
        raise HTTPException(400, "access_level must be 'public' or 'staff'.")
    content = await file.read()
    if not content:
        raise HTTPException(400, "File is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is larger than 5 MB.")

    # ---- save file ----
    (DOCS_DIR / name).write_bytes(content)

    # ---- add or update metadata row ----
    rows = read_metadata()
    existing = next((r for r in rows if r["filename"] == name), None)
    if existing:
        row = existing
    else:
        n = sum(r["doc_id"].startswith("UPL-") for r in rows) + 1
        row = {"doc_id": f"UPL-{n:02d}", "filename": name, "source": "Uploaded via API"}
        rows.append(row)
    row.update({"title": title, "category": category, "file_format": ext[1:],
                "version": version, "effective_date": str(effective_date),
                "access_level": access_level, "status": "current"})
    with open(META_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # ---- index only what changed ----
    try:
        stats = build_index(INDEX_CONFIG)
    except Exception as e:
        raise HTTPException(422, f"File saved but could not be indexed: {type(e).__name__}")
    retrieval.get_chunks.cache_clear()     # BM25 must see the new chunks
    return {"message": "Uploaded and indexed.", "doc_id": row["doc_id"], "index": stats}


@app.get("/metrics")
def metrics(role: str = Depends(get_role)):
    if not METRICS_FILE.exists():
        return {"message": "Evaluation has not been run yet. Run: python src/evaluate.py"}
    return json.loads(METRICS_FILE.read_text())