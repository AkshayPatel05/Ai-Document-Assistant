from functools import lru_cache
from config import EMBEDDING_MODEL

@lru_cache(maxsize=1)
def embedding_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL)

def embed(texts, query=False):
    if not texts:
        return []
    return embedding_model().encode(texts, normalize_embeddings=True).tolist()
