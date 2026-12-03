"""Step 3: Load documents, clean text, attach metadata, split into chunks.

Run from the project folder:
    python src/ingest.py
"""
import csv
import re
import warnings
from pathlib import Path

from langchain_community.document_loaders import (
    CSVLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

warnings.filterwarnings("ignore", category=DeprecationWarning)

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "data" / "documents"
META_FILE = ROOT / "data" / "metadata.csv"

# The three configurations the assignment asks us to compare
CHUNK_CONFIGS = {
    "A": {"chunk_size": 300, "chunk_overlap": 50},
    "B": {"chunk_size": 600, "chunk_overlap": 100},
    "C": {"chunk_size": 1000, "chunk_overlap": 150},
}

# One LangChain loader for each file type
LOADERS = {
    ".pdf": PyPDFLoader,
    ".docx": Docx2txtLoader,
    ".csv": CSVLoader,
    ".txt": lambda p: TextLoader(p, encoding="utf-8"),
    ".md": lambda p: TextLoader(p, encoding="utf-8"),
}


def load_metadata() -> dict:
    """Read metadata.csv into {filename: {...metadata...}}."""
    with open(META_FILE, encoding="utf-8") as f:
        return {row["filename"]: row for row in csv.DictReader(f)}


def clean_text(text: str) -> str:
    """Basic cleaning: remove odd characters and extra whitespace."""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)          # many spaces -> one space
    text = re.sub(r"\n\s*\n+", "\n\n", text)     # many blank lines -> one
    return text.strip()


def load_documents() -> list[Document]:
    """Load every file and attach its metadata from metadata.csv."""
    meta = load_metadata()
    docs = []
    for path in sorted(DOCS_DIR.iterdir()):
        loader_cls = LOADERS.get(path.suffix.lower())
        if loader_cls is None or path.name not in meta:
            print(f"Skipping {path.name}")
            continue

        pages = loader_cls(str(path)).load()
        # A PDF gives one Document per page and a CSV one per row.
        # Join them so each file becomes one Document.
        text = clean_text("\n\n".join(p.page_content for p in pages))
        m = meta[path.name]
        docs.append(Document(
            page_content=text,
            metadata={
                "doc_id": m["doc_id"],
                "source": m["filename"],
                "title": m["title"],
                "category": m["category"],
                "file_format": m["file_format"],
                "version": m["version"],
                "effective_date": m["effective_date"],
                "access_level": m["access_level"],
                "status": m["status"],
            },
        ))
    return docs


def split_documents(docs: list[Document], config: str = "C") -> list[Document]:
    """Split documents into chunks and give every chunk a unique ID."""
    splitter = RecursiveCharacterTextSplitter(
        **CHUNK_CONFIGS[config],
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = []
    for doc in docs:
        for i, chunk in enumerate(splitter.split_documents([doc])):
            chunk.metadata["chunk_id"] = f"{doc.metadata['doc_id']}-{config}-{i:02d}"
            chunk.metadata["chunk_config"] = config
            chunks.append(chunk)
    return chunks


if __name__ == "__main__":
    docs = load_documents()
    print(f"Loaded {len(docs)} documents\n")

    for name, cfg in CHUNK_CONFIGS.items():
        chunks = split_documents(docs, name)
        avg = sum(len(c.page_content) for c in chunks) / len(chunks)
        print(f"Config {name} (size={cfg['chunk_size']}, overlap={cfg['chunk_overlap']}): "
              f"{len(chunks)} chunks, average {avg:.0f} characters")

    sample = split_documents(docs, "C")[0]
    print("\nExample chunk:")
    print("  ID:", sample.metadata["chunk_id"])
    print("  Source:", sample.metadata["source"])
    print("  Text:", sample.page_content[:200], "...")
