"""
Field Extractor
Runs the RAG pipeline to extract 25 predefined fields based on document chunks.
"""
import json
from pathlib import Path
from jinja2 import Template
from langchain_core.documents import Document
from typing import List, Dict, Any

from extraction.llm_caller import get_llm

import structlog
log = structlog.get_logger()

# Load Jinja template
PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "extraction_prompt.j2"
with open(PROMPT_PATH, "r", encoding="utf-8") as f:
    PROMPT_TEMPLATE = Template(f.read())

def extract_fields(chunks: List[Document], use_fallback: bool = False) -> Dict[str, Any]:
    """
    Renders prompt with chunks and calls the LLM.
    Expects JSON output adhering to schema.
    """
    prompt_text = PROMPT_TEMPLATE.render(chunks=chunks)
    
    llm = get_llm(use_fallback=use_fallback)
    
    log.info("Calling LLM for extraction", chunk_count=len(chunks), use_fallback=use_fallback)
    try:
        response = llm.invoke(prompt_text)
        
        # Ensure we have a clean JSON string
        content = response.content
        
        # Some models markdown-wrap their json output even in json mode
        if content.startswith("```json"):
            content = content.replace("```json\n", "").replace("\n```", "")
        elif content.startswith("```"):
            content = content.replace("```\n", "").replace("\n```", "")
            
        parsed_json = json.loads(content)
        return parsed_json
        
    except Exception as e:
        log.error("LLM Extraction failed", error=str(e))
        raise e
