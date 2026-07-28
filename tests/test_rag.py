def test_embed_and_search():
    from src.rag.embeddings import Embedder
    from src.rag.store import VectorStore
    e = Embedder()
    vec = VectorStore(persist_dir="data/vectors-test")
    vec.add_texts(["服务端口是 8000", "数据库在 5432"], [{"source": "a.txt"}, {"source": "b.txt"}])
    hits = vec.similarity_search("服务端口是多少", k=1)
    assert hits and "8000" in hits[0]["content"]


def test_ingest_file(tmp_path):
    from src.rag.ingest import ingest_file
    p = tmp_path / "doc.txt"
    p.write_text("端口是 8000。\n数据库在 5432。\n缓存用 Redis。")
    n = ingest_file(str(p), persist_dir="data/vectors-test2")
    assert n >= 1
