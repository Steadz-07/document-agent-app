"""Save classification results so the same document is not sent to Gemini twice."""
import hashlib
import json
from pathlib import Path

from src.classify.labels import PROMPT_VERSION


def cache_key(document_text: str, model: str) -> str:
    # The key changes if the text, the model or the prompt changes.
    raw = f"{PROMPT_VERSION}|{model}|{document_text}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class ResultCache:
    def __init__(self, path: Path):
        self.path = path
        if path.exists():
            self.data = json.loads(path.read_text(encoding="utf-8"))
        else:
            self.data = {}

    def get(self, key: str) -> dict | None:
        return self.data.get(key)

    def set(self, key: str, value: dict) -> None:
        self.data[key] = value
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
