"""
Embedder
Uses Ollama running nomic-embed-text to embed chunks.
"""
import os
from langchain_ollama import OllamaEmbeddings

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

def get_embedder() -> OllamaEmbeddings:
    """Return LangChain OllamaEmbeddings instance."""
    return OllamaEmbeddings(
        model=EMBED_MODEL,
        base_url=OLLAMA_URL,
    )
