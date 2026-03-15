from __future__ import annotations

import json
from pathlib import Path


def load_json_payload(path: str | Path) -> dict:
    payload_path = Path(path)
    with payload_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def ensure_parent_dir(path: str | Path) -> Path:
    resolved = Path(path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def ensure_dirs(*paths: str | Path) -> None:
    for path in paths:
        Path(path).mkdir(parents=True, exist_ok=True)


def read_prompt(path: str | Path) -> str:
    prompt_path = Path(path)
    return prompt_path.read_text(encoding="utf-8").strip()

