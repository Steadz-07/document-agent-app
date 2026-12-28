"""Read-only tools for the document agent.

Each tool reads results that were already saved by the pipeline. None of them
calls Gemini or reads the original documents, so they are cheap and repeatable.
Each tool returns plain dictionaries, so the results can be sent back to the model as text.
"""

import json
from pathlib import Path


class Results:
    """The saved results the tools read from."""

    def __init__(self, insights, chunks=None):
        self.documents = insights["documents"]
        self.overlap = insights["overlap"]
        self.threshold = insights.get("overlap_threshold_pct", 25.0)
        self.chunks = chunks or []

    @classmethod
    def load(cls, insights_path, chunks_path=None):
        insights = json.loads(Path(insights_path).read_text(encoding="utf-8"))
        chunks = []
        if chunks_path and Path(chunks_path).exists():
            with open(chunks_path, encoding="utf-8") as f:
                chunks = [json.loads(line) for line in f if line.strip()]
        return cls(insights, chunks)


def list_documents(results):
    """Every document ID with its label."""
    return [
        {"doc_id": doc_id, "label": info.get("label")}
        for doc_id, info in sorted(results.documents.items())
    ]


def get_open_items(results, doc_id):
    """The open items for one document, each with the quote it was based on."""
    if doc_id not in results.documents:
        return {"error": f"unknown document: {doc_id}"}
    items = results.documents[doc_id].get("open_items", [])
    return {
        "doc_id": doc_id,
        "open_items": [
            {"text": item["text"], "evidence": item.get("evidence", "")}
            for item in items
        ],
    }


def get_overlaps(results, min_pct=None):
    """Document pairs that share at least min_pct percent of their text.

    Defaults to the threshold used by the pipeline (25%). Pairs are sorted from
    the highest share down.
    """
    threshold = results.threshold if min_pct is None else float(min_pct)
    rows = [r for r in results.overlap if r["shared_pct"] >= threshold]
    rows.sort(key=lambda r: -r["shared_pct"])
    return {
        "min_pct": threshold,
        "pairs": [
            {"doc_a": r["doc_a"], "doc_b": r["doc_b"], "shared_pct": r["shared_pct"]}
            for r in rows
        ],
    }


def search_text(results, query, limit=5):
    """Passages that contain every word in the query (case-insensitive)."""
    words = [w.lower() for w in query.split() if w.strip()]
    if not words:
        return {"error": "the query is empty"}
    hits = []
    for chunk in results.chunks:
        text = chunk["text"]
        lowered = text.lower()
        if all(word in lowered for word in words):
            hits.append({
                "doc_id": chunk["doc_id"],
                "chunk_index": chunk["chunk_index"],
                "text": text,
            })
        if len(hits) >= limit:
            break
    return {"query": query, "hits": hits}


# The tools the model may call, with the descriptions it will see.
TOOLS = {
    "list_documents": {
        "function": list_documents,
        "description": "List every document ID with its label (invoice, contract, etc.).",
    },
    "get_open_items": {
        "function": get_open_items,
        "description": "Get the open items for one document, with the quote each one is based on.",
    },
    "get_overlaps": {
        "function": get_overlaps,
        "description": "List document pairs that share at least a given percentage of their text.",
    },
    "search_text": {
        "function": search_text,
        "description": "Find passages in the documents that contain every word in a query.",
    },
}
