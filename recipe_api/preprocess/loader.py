import gzip
import json
from pathlib import Path
from typing import Any, Dict, List

def load_json_maybe_gzip(path: Path) -> Any:
    """Robust loader: detects gzip by magic bytes (1f 8b), not filename."""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, "rb") as f:
        magic = f.read(2)

    if magic == b"\x1f\x8b":
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f)

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_allrecipes(path: Path) -> List[Dict[str, Any]]:
    data = load_json_maybe_gzip(path)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("recipes", "items", "data"):
            if k in data and isinstance(data[k], list):
                return data[k]
    raise ValueError("Unexpected Allrecipes JSON structure.")
