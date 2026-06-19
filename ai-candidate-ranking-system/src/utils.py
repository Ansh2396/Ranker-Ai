import re
from datetime import datetime
import numpy as np

def clean_text(text: str) -> str:
    """Clean and normalize text for comparison and parsing."""
    if not text:
        return ""
    text = text.lower()
    # Normalize spacing and remove special characters except commas and hyphens
    text = re.sub(r"[^\w\s,\-\.\/\+]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def parse_date(date_str: str) -> datetime:
    """Safely parse date string into datetime object."""
    if not date_str:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y/%m/%d", "%Y/%m"):
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return None

def calculate_months_between(start_date_str: str, end_date_str: str, current_date_str: str = "2026-06-19") -> int:
    """Calculate duration in months between start and end date. Uses current date if end date is missing."""
    start_dt = parse_date(start_date_str)
    if not start_dt:
        return 0
        
    if not end_date_str:
        end_dt = parse_date(current_date_str)
    else:
        end_dt = parse_date(end_date_str)
        
    if not end_dt or end_dt < start_dt:
        return 0
        
    diff_months = (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month)
    return max(0, diff_months)

def safe_float(val, default: float = 0.0) -> float:
    """Safely cast a value to float."""
    if val is None:
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default

def safe_int(val, default: int = 0) -> int:
    """Safely cast a value to integer."""
    if val is None:
        return default
    try:
        return int(val)
    except (ValueError, TypeError):
        return default

def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """Compute cosine similarity between two 1D or 2D numpy arrays."""
    dot_product = np.dot(vec1, vec2.T)
    norm_a = np.linalg.norm(vec1, axis=-1, keepdims=True) if vec1.ndim > 1 else np.linalg.norm(vec1)
    norm_b = np.linalg.norm(vec2, axis=-1, keepdims=True) if vec2.ndim > 1 else np.linalg.norm(vec2)
    
    # Avoid division by zero
    norm_product = norm_a * norm_b.T if vec1.ndim > 1 or vec2.ndim > 1 else norm_a * norm_b
    if isinstance(norm_product, np.ndarray):
        norm_product[norm_product == 0] = 1e-9
    else:
        if norm_product == 0:
            return 0.0
            
    similarity = dot_product / norm_product
    return float(similarity) if vec1.ndim == 1 and vec2.ndim == 1 else similarity
