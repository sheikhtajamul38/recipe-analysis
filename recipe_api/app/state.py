from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from ..preprocess.build_artifacts import Artifacts, load_artifacts
from ..preprocess.run_preprocess import run_preprocess

_ARTIFACTS: Optional[Artifacts] = None


def _project_root() -> Path:
    """
    Adjust parents[...] if this file is deeper/shallower.
    """
    return Path(__file__).resolve().parents[2]


def get_processed_dir() -> Path:
    # Default: <project_root>/data/processed
    default = _project_root() / "data" / "processed"
    return Path(os.environ.get("RECIPE_PROCESSED_DIR", str(default))).expanduser().resolve()


def get_data_dir() -> Path:
    """
    Portable data dir
    """
    env = os.environ.get("RECIPE_DATA_DIR")
    if env:
        p = Path(env).expanduser().resolve()
        if not p.exists():
            raise RuntimeError(f"RECIPE_DATA_DIR is set but does not exist: {p}")
        return p

    p = (_project_root() / "data").resolve()
    if not p.exists():
        raise RuntimeError(
            f"Default data folder not found at: {p}\n"
            f"Create it and put the dataset files there, or set RECIPE_DATA_DIR."
        )
    return p


def ensure_artifacts_loaded() -> Artifacts:
    global _ARTIFACTS
    if _ARTIFACTS is not None:
        return _ARTIFACTS

    processed_dir = get_processed_dir()
    processed_dir.mkdir(parents=True, exist_ok=True)

    artifacts_path = processed_dir / "artifacts.pkl"

    if not artifacts_path.exists():
        data_dir = get_data_dir()
        # Optional sanity check 
        if not any(data_dir.glob("*.json.gz")):
            raise RuntimeError(
                f"No dataset *.json.gz found in: {data_dir}\n"
                f"Put the dataset in ./data (project) or set RECIPE_DATA_DIR."
            )
        run_preprocess(data_dir, processed_dir)

    _ARTIFACTS = load_artifacts(processed_dir)
    return _ARTIFACTS
