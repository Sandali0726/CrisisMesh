from functools import lru_cache
@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',trust_remote_code=False)
def embed(text):
    return model().encode(text,normalize_embeddings=True).tolist()
