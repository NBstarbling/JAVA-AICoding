import os
from src.rag.store import VectorStore

_CHUNK = 500


def _split(text: str, size: int = _CHUNK):
    return [text[i:i + size] for i in range(0, len(text), size)] or [""]


def ingest_file(path: str, persist_dir: str = "data/vectors") -> int:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    chunks = _split(text)
    store = VectorStore(persist_dir=persist_dir)
    store.add_texts(chunks, [{"source": os.path.basename(path)}] * len(chunks))
    return len(chunks)
