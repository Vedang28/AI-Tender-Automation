"""
OCR Engine — extract text from provided file.
Tries pdfplumber first, falls back to PyMuPDF and Tesseract.
"""
import logging
import os
import io

import pdfplumber
import fitz  # PyMuPDF
from PIL import Image

# We use structlog in the rest of the app, sticking to standard logging here for simplicity in a worker setting,
# or we can use structlog.
import structlog
log = structlog.get_logger()

# Optional Tesseract support for scanned docs
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    log.warning("pytesseract not found, scanned PDF support will be limited.")


def extract_text_from_pdf(pdf_bytes: bytes) -> dict:
    """
    Extract text from a PDF file byte stream.
    Returns:
        {"pages": [{"page_num": int, "text": str}], "total_pages": int}
    """
    pages_data = []
    
    try:
        # First try pdfplumber for native text
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            total_pages = len(pdf.pages)
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                
                # If no text found, it might be a scanned document
                if not text or len(text.strip()) < 50:
                    text = _extract_text_fallback(pdf_bytes, i)
                    
                pages_data.append({
                    "page_num": i + 1,
                    "text": text or ""
                })
                
    except Exception as e:
        log.error("pdfplumber failed, falling back entirely to PyMuPDF", error=str(e))
        pages_data = _extract_all_fallback(pdf_bytes)
        total_pages = len(pages_data)

    return {
        "pages": pages_data,
        "total_pages": total_pages
    }

def _extract_text_fallback(pdf_bytes: bytes, page_index: int) -> str:
    """Fallback text extraction for a single page using PyMuPDF and potentially Tesseract."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    if page_index >= len(doc):
        return ""
        
    page = doc.load_page(page_index)
    text = page.get_text("text")
    
    # If still no text, try OCR if available
    if (not text or len(text.strip()) < 50) and TESSERACT_AVAILABLE:
        try:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x resolution
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            text = pytesseract.image_to_string(img)
        except Exception as e:
            log.warning(f"Tesseract OCR failed on page {page_index}", error=str(e))
            
    return text

def _extract_all_fallback(pdf_bytes: bytes) -> list:
    """Fallback text extraction for all pages."""
    pages_data = []
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    for i in range(len(doc)):
        page = doc.load_page(i)
        text = page.get_text("text")
        
        # If no text, try OCR
        if (not text or len(text.strip()) < 50) and TESSERACT_AVAILABLE:
            try:
                pix = page.get_pixmap()
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                text = pytesseract.image_to_string(img)
            except Exception:
                pass
                
        pages_data.append({
            "page_num": i + 1,
            "text": text or ""
        })
        
    return pages_data
