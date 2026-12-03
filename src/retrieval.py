"""Step 5: Dense, BM25 and Hybrid (RRF) retrieval with filters and access control.

Run from the project folder:
    python src/retrieval.py
"""
import re
import warnings
from functools import lru_cache

import numpy as np
from rank_bm25 import BM25Okapi

from ingest import load_documents, split_documents
from vector_store import get_embeddings, get_vector_store

# ---------------------------------------------------------------------------
# Role-based access: which access levels each role may see.
# This is checked BEFORE searching, so restricted chunks never reach the LLM.
# ---------------------------------------------------------------------------
ROLE_ACCESS = {
    "student": ["public"],
    "staff": ["public", "staff"],
}

RRF_K = 60  # standard constant for Reciprocal Rank Fusion

STOPWORDS = set("""a an the is are was were be to of in on for and or what which who how
when where do does did can i my me we you your it this that with at by from as
there any about much many""".split())


def tokenize(text: str) -> list[str]:
    """Lowercase words, without stopwords (used by BM25)."""
    words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())
    return [w for w in words if w not in STOPWORDS]


@lru_cache(maxsize=None)
def get_chunks(config: str) -> list:
    """All chunks for one config (BM25 needs the full text in memory)."""
    return split_documents(load_documents(), config)


def allowed_chunk(meta: dict, role: str, categories=None, sources=None,
                  current_only=False) -> bool:
    """True if this chunk passes the access check and the user's filters."""
    if meta["access_level"] not in ROLE_ACCESS[role]:
        return False
    if categories and meta["category"] not in categories:
        return False
    if sources and meta["source"] not in sources:
        return False
    if current_only and meta["status"] != "current":
        return False
    return True


def chroma_filter(role, categories=None, sources=None, current_only=False) -> dict:
    """The same rules as allowed_chunk(), written as a Chroma 'where' filter."""
    conds = [{"access_level": {"$in": ROLE_ACCESS[role]}}]
    if categories:
        conds.append({"category": {"$in": list(categories)}})
    if sources:
        conds.append({"source": {"$in": list(sources)}})
    if current_only:
        conds.append({"status": {"$eq": "current"}})
    return conds[0] if len(conds) == 1 else {"$and": conds}


def cosine_scores(question: str, chunk_ids: list[str], config: str) -> dict:
    """Cosine similarity between the question and given chunks.
    Used so that ONE relevance threshold works for all three methods."""
    if not chunk_ids:
        return {}
    store = get_vector_store(config)
    data = store.get(ids=chunk_ids, include=["embeddings"])
    q = np.array(get_embeddings().embed_query(question))
    out = {}
    for cid, emb in zip(data["ids"], data["embeddings"]):
        emb = np.array(emb)
        out[cid] = float(q @ emb / (np.linalg.norm(q) * np.linalg.norm(emb)))
    return out


# ---------------------------- the three methods -----------------------------

def dense_search(question, config, n, **filters) -> list[tuple]:
    """Meaning-based search in Chroma. Returns [(chunk, score), ...]."""
    store = get_vector_store(config)
    # Very unrelated chunks can get a cosine score below 0; Chroma warns about
    # this, but it is expected, and the threshold in retrieve() removes them.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return store.similarity_search_with_relevance_scores(
            question, k=n, filter=chroma_filter(**filters))


def bm25_search(question, config, n, **filters) -> list[tuple]:
    """Keyword search with BM25 over the allowed chunks only."""
    chunks = [c for c in get_chunks(config) if allowed_chunk(c.metadata, **filters)]
    if not chunks:
        return []
    bm25 = BM25Okapi([tokenize(c.page_content) for c in chunks])
    scores = bm25.get_scores(tokenize(question))
    ranked = sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)
    return [(c, float(s)) for c, s in ranked[:n] if s > 0]


def hybrid_search(question, config, n, **filters) -> list[tuple]:
    """Combine dense and BM25 rankings with Reciprocal Rank Fusion:
    score = sum over both lists of 1 / (60 + rank)."""
    fused, chunk_by_id = {}, {}
    for results in (dense_search(question, config, n, **filters),
                    bm25_search(question, config, n, **filters)):
        for rank, (chunk, _) in enumerate(results, start=1):
            cid = chunk.metadata["chunk_id"]
            chunk_by_id[cid] = chunk
            fused[cid] = fused.get(cid, 0.0) + 1.0 / (RRF_K + rank)
    ranked = sorted(fused.items(), key=lambda x: x[1], reverse=True)
    return [(chunk_by_id[cid], score) for cid, score in ranked]


METHODS = {"dense": dense_search, "bm25": bm25_search, "hybrid": hybrid_search}


def retrieve(question: str, method: str = "hybrid", top_k: int = 3,
             config: str = "C", role: str = "student", categories=None,
             sources=None, current_only: bool = False,
             min_relevance: float = 0.30) -> list[dict]:
    """Main retrieval function used by the rest of the app.

    method        : "dense", "bm25" or "hybrid"
    top_k         : how many chunks to return
    role          : "student" or "staff" (access control, applied before search)
    categories    : optional list of categories to search in
    sources       : optional list of filenames to search in
    current_only  : skip superseded (outdated) documents
    min_relevance : chunks with cosine similarity below this are dropped
    """
    if method not in METHODS:
        raise ValueError(f"Unknown method '{method}'. Use dense, bm25 or hybrid.")
    if role not in ROLE_ACCESS:
        raise ValueError(f"Unknown role '{role}'.")

    filters = dict(role=role, categories=categories, sources=sources,
                   current_only=current_only)
    candidates = METHODS[method](question, config, max(top_k * 4, 20), **filters)

    ids = [c.metadata["chunk_id"] for c, _ in candidates]
    relevance = cosine_scores(question, ids, config)

    results = []
    for chunk, method_score in candidates:
        cid = chunk.metadata["chunk_id"]
        if relevance.get(cid, 0.0) < min_relevance:
            continue                      # not relevant enough -> drop
        results.append({
            "chunk_id": cid,
            "source": chunk.metadata["source"],
            "doc_id": chunk.metadata["doc_id"],
            "category": chunk.metadata["category"],
            "status": chunk.metadata["status"],
            "version": chunk.metadata["version"],
            "effective_date": chunk.metadata["effective_date"],
            "text": chunk.page_content,
            "method_score": round(method_score, 4),
            "relevance": round(relevance[cid], 4),
        })
        if len(results) == top_k:
            break
    for rank, r in enumerate(results, start=1):
        r["rank"] = rank
    return results


# --------------------------------- demo -------------------------------------

def show(title, results):
    print(f"  {title}:")
    if not results:
        print("    (no results above threshold)")
    for r in results:
        print(f"    {r['rank']}. [{r['chunk_id']}] relevance={r['relevance']:.3f} "
              f"score={r['method_score']} {r['source']}")


if __name__ == "__main__":
    questions = [
        "What is the minimum attendance required to sit the final exam?",
        "How much is the late fee fine per day?",
        "Can I get my money back if I leave in the second week?",
    ]
    for q in questions:
        print(f"\nQ: {q}")
        for m in METHODS:
            show(m, retrieve(q, method=m, top_k=3))

    print("\n--- Access control test ---")
    q = "How are faculty members evaluated each semester?"
    print(f"Q: {q}")
    show("role=student", retrieve(q, role="student"))
    show("role=staff", retrieve(q, role="staff"))

    print("\n--- Metadata filter test (category=fees only) ---")
    show("fees only", retrieve("What is the fee?", categories=["fees"]))

    print("\n--- Threshold test (unrelated question) ---")
    show("unrelated", retrieve("What is the capital of France?"))