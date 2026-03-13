"""
LLM Caller
Configures LangChain ChatModels for Ollama (primary) and Groq (fallback).
"""
import os
from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
from langchain_core.language_models.chat_models import BaseChatModel

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_LLM_MODEL", "llama3.1:8b")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.1-70b-versatile")

import structlog
log = structlog.get_logger()

def get_llm(use_fallback: bool = False) -> BaseChatModel:
    """Return configured ChatModel, using JSON mode."""
    if use_fallback and GROQ_API_KEY:
        log.info("Using Groq fallback LLM", model=GROQ_MODEL)
        return ChatGroq(
            temperature=0,
            model_name=GROQ_MODEL,
            api_key=GROQ_API_KEY,
            model_kwargs={"response_format": {"type": "json_object"}}
        )
        
    log.info("Using primary Ollama LLM", model=OLLAMA_MODEL)
    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_URL,
        temperature=0,
        format="json"
    )
