"""
Document Chunker
Uses LangChain RecursiveCharacterTextSplitter to split parsed pages into chunks.
"""
from typing import List, Dict, Any
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

def create_chunks(parsed_json: Dict[str, Any], chunk_size: int = 1500, chunk_overlap: int = 200) -> List[Document]:
    """
    Takes parsed JSON output from OCR Engine and creates LangChain Document chunks.
    Preserves page metadata.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    
    docs = []
    
    # Process each page
    pages = parsed_json.get("pages", [])
    for page in pages:
        page_num = page.get("page_num", 1)
        text = page.get("text", "").strip()
        
        if not text:
            continue
            
        # Create a single document for the page and let LangChain split it
        page_doc = Document(
            page_content=text,
            metadata={"page": page_num}
        )
        
        page_chunks = splitter.split_documents([page_doc])
        docs.extend(page_chunks)
        
    return docs
