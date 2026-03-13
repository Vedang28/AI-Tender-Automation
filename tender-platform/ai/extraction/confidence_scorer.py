"""
Confidence Scorer
Analyzes extracted fields and calculates/adjusts confidence scores.
"""
import re
from typing import Dict, Any

import structlog
log = structlog.get_logger()

def calculate_score(field_key: str, extracted_field: Dict[str, Any]) -> int:
    """
    Validates field and potentially adjusts the LLM's confidence score.
    Returns 0-100 score.
    """
    llm_score = extracted_field.get("confidence_score", 50)
    if llm_score is None:
        llm_score = 50
        
    value = extracted_field.get("value")
    
    # If no value found, confidence should technically be high that it's NOT there,
    # but for validation UI purposes, we flag missing critical fields as low confidence 
    # so a human checks them.
    if value is None or str(value).strip() == "":
        critical_fields = ["nit_number", "tender_title", "client_name", "bid_deadline"]
        if field_key in critical_fields:
            return 30
        return 80  # Non-critical and not found is okay

    value_str = str(value).strip()
    adjusted_score = int(llm_score)

    # Simple validations based on field types
    
    if field_key == "nit_number":
        # NIT numbers are usually alphanumeric and somewhat long
        if len(value_str) < 4:
            adjusted_score -= 30
            
    elif "amount" in field_key or "fee" in field_key:
        # Check if it looks like currency/number
        if not re.search(r'\d', value_str):
            adjusted_score -= 40
            
    elif "date" in field_key or "deadline" in field_key:
        # Check if it contains expected date formats (rough check)
        months = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
        has_num = bool(re.search(r'\d', value_str))
        has_month = any(m in value_str.lower() for m in months)
        if not (has_num or has_month):
            adjusted_score -= 30

    # Ensure bounds
    return max(0, min(100, adjusted_score))

def process_extraction(raw_extraction: Dict[str, Any]) -> Dict[str, Any]:
    """Iterate through extracted fields and apply confidence scoring."""
    fields = raw_extraction.get("fields", [])
    
    scored_fields = []
    for f in fields:
        field_key = f.get("field_key")
        if not field_key:
            continue
            
        final_score = calculate_score(field_key, f)
        f["confidence_score"] = final_score
        
        # Set status based on score
        if final_score < 70:
            f["internal_status"] = "NEEDS_REVIEW"
        else:
            f["internal_status"] = "AI_EXTRACTED"
            
        scored_fields.append(f)
        
    raw_extraction["fields"] = scored_fields
    return raw_extraction
