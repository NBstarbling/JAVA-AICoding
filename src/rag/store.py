import chromadb
from chromadb.config import Settings as ChromaSettings
from src.rag.embeddings import Embedder

_EMB = Embedder()


class VectorStore:
    def __init__(self, persist_dir: str, collection: str = "docs"):
        self._client = chromadb.PersistentClient(path=persist_dir, settings=ChromaSettings(allow_reset=True))
        self._col = self._client.get_or_create_collection(collection)
        self._embedder = _EMB

    def add_texts(self, texts: list, metadatas: list) -> None:
        embs = self._embedder.embed(texts)
        ids = [f"d{i}" for i in range(len(texts))]
        self._col.add(ids=ids, documents=texts, embeddings=embs, metadatas=metadatas)

    def similarity_search(self, query: str, k: int = 4) -> list:
        q = self._embedder.embed([query])[0]
        res = self._col.query(query_embeddings=[q], n_results=k)
        out = []
        for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
            out.append({"content": doc, "source": meta.get("source", "")})
        return out
