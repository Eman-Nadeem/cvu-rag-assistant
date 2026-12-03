"""Step 4: Create embeddings and store them in a persistent Chroma database.

- Uses a free local embedding model (no API key needed).
- Saves the index to data/chroma so it survives restarts.
- Only re-embeds documents whose file content changed (incremental indexing).

Run from the project folder:
    python src/vector_store.py
"""
import hashlib
import json
import os
from pathlib import Path

from langchain_chroma import Chroma

from ingest import CHUNK_CONFIGS, DOCS_DIR, ROOT, load_documents, split_documents

CHROMA_DIR = ROOT / "data" / "chroma"
MANIFEST_FILE = CHROMA_DIR / "manifest.json"   # remembers what is already indexed
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

_embeddings = None


def get_embeddings():
    """Load the embedding model once and reuse it."""
    global _embeddings
    if _embeddings is None:
        if os.getenv("FAKE_EMBEDDINGS") == "1":   # only for quick offline testing
            from langchain_core.embeddings import DeterministicFakeEmbedding
            _embeddings = DeterministicFakeEmbedding(size=384)
        else:
            from langchain_huggingface import HuggingFaceEmbeddings
            _embeddings = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL,
                encode_kwargs={"normalize_embeddings": True},
            )
    return _embeddings


def get_vector_store(config: str = "C") -> Chroma:
    """Open (or create) the saved Chroma collection for one chunk config."""
    return Chroma(
        collection_name=f"cvu_chunks_{config}",
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_DIR),
        collection_metadata={"hnsw:space": "cosine"},
    )


def file_hash(filename: str) -> str:
    """Fingerprint of a file's content. Same content gives the same hash."""
    return hashlib.sha256((DOCS_DIR / filename).read_bytes()).hexdigest()


def load_manifest() -> dict:
    if MANIFEST_FILE.exists():
        return json.loads(MANIFEST_FILE.read_text())
    return {}


def save_manifest(manifest: dict) -> None:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_FILE.write_text(json.dumps(manifest, indent=2))


def build_index(config: str = "C") -> dict:
    """Add new or changed documents to the index and skip unchanged ones."""
    store = get_vector_store(config)
    manifest = load_manifest()
    indexed = manifest.setdefault(config, {})       # {doc_id: file_hash}
    stats = {"added": 0, "updated": 0, "skipped": 0, "removed": 0, "chunks_embedded": 0}

    docs = load_documents()
    current_ids = set()
    for doc in docs:
        doc_id = doc.metadata["doc_id"]
        current_ids.add(doc_id)
        h = file_hash(doc.metadata["source"])

        if indexed.get(doc_id) == h:                  # unchanged -> no re-embedding
            stats["skipped"] += 1
            continue

        if doc_id in indexed:                         # changed -> remove old chunks first
            store.delete(where={"doc_id": doc_id})
            stats["updated"] += 1
        else:
            stats["added"] += 1

        chunks = split_documents([doc], config)
        store.add_documents(chunks, ids=[c.metadata["chunk_id"] for c in chunks])
        stats["chunks_embedded"] += len(chunks)
        indexed[doc_id] = h

    for doc_id in list(indexed):                      # file deleted -> remove its chunks
        if doc_id not in current_ids:
            store.delete(where={"doc_id": doc_id})
            del indexed[doc_id]
            stats["removed"] += 1

    save_manifest(manifest)
    return stats


def similarity_search(question: str, config: str = "C", k: int = 3):
    """Return the k most similar chunks with a relevance score (higher = better)."""
    store = get_vector_store(config)
    return store.similarity_search_with_relevance_scores(question, k=k)


if __name__ == "__main__":
    for config in CHUNK_CONFIGS:
        stats = build_index(config)
        print(f"Config {config}: {stats}")

    question = "What is the minimum attendance required to sit the final exam?"
    print(f"\nQuestion: {question}\n")
    for doc, score in similarity_search(question, "C", k=3):
        print(f"[{doc.metadata['chunk_id']}] score={score:.3f} source={doc.metadata['source']}")
        print("   ", doc.page_content[:120].replace("\n", " "), "...\n")
