import re
from typing import List

def clean_text_keep_words(s: str) -> str:
    """Lowercase, remove parentheses content, keep letters/spaces/hyphens."""
    if not s:
        return ""
    s = s.lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z\s\-]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tokenize(s: str) -> List[str]:
    """Tokenize string; treat hyphens as spaces."""
    if not s:
        return []
    s = s.replace("-", " ")
    return [t for t in s.split() if t]
