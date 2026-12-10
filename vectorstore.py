"""ChromaDB wrapper. Uses Chroma's built-in sentence-transformer embeddings (all-MiniLM-L6-v2),
so no embedding API key is needed. The model is downloaded on first use."""
import chromadb
from .config import CHROMA_DIR

_client = None
_collection = None


def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=CHROMA_DIR)
        _collection = _client.get_or_create_collection(
            name="financial_docs", metadata={"hnsw:space": "cosine"}
        )
    return _collection
