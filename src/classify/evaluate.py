"""Compare classifier results with the hand-made labels in data/labels.csv."""
import csv
from pathlib import Path


def load_truth(labels_file: Path) -> dict[str, str]:
    with labels_file.open(encoding="utf-8", newline="") as f:
        return {row["doc_id"]: row["label"] for row in csv.DictReader(f)}


def evaluate(results: list[dict], truth: dict[str, str]) -> dict:
    scored = [r for r in results if r["doc_id"] in truth]
    correct = [r for r in scored if r.get("label") == truth[r["doc_id"]]]
    wrong = [
        {
            "doc_id": r["doc_id"],
            "expected": truth[r["doc_id"]],
            "predicted": r.get("label"),
            "error": r.get("error"),
        }
        for r in scored
        if r.get("label") != truth[r["doc_id"]]
    ]
    total = len(scored)
    return {
        "total": total,
        "correct": len(correct),
        "accuracy": len(correct) / total if total else 0.0,
        "mistakes": wrong,
    }
