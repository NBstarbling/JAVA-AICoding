from sentence_transformers import SentenceTransformer
from src.config import get_settings

_model = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(get_settings().embed_model)
    return _model


class Embedder:
    def embed(self, texts: list) -> list:
        return _get_model().encode(texts, normalize_embeddings=True).tolist()
