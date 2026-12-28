"""Compare the sample documents for shared wording and check the result against labels.csv."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ingest.extract import load_documents  # noqa: E402
from src.overlap.compare import OVERLAP_THRESHOLD_PCT as THRESHOLD_PCT  # noqa: E402
from src.overlap.compare import compare_documents  # noqa: E402


def expected_pairs(labels_file: Path) -> set[frozenset]:
    with labels_file.open(encoding="utf-8", newline="") as f:
        return {
            frozenset({row["doc_id"], row["duplicate_of"]})
            for row in csv.DictReader(f)
            if row["duplicate_of"]
        }


def main() -> None:
    documents = load_documents(ROOT / "data" / "samples" / "pdf")
    rows = compare_documents({doc.doc_id: doc.text for doc in documents})
    rows.sort(key=lambda r: r["shared_pct"], reverse=True)

    output_file = ROOT / "data" / "processed" / "overlap.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    print("Top pairs by shared phrases:")
    for row in rows[:12]:
        print(
            f"  {row['doc_a']} / {row['doc_b']}: {row['shared_pct']}% shared, "
            f"longest shared run {row['longest_shared_run_words']} words"
        )

    predicted = {frozenset({r["doc_a"], r["doc_b"]}) for r in rows if r["shared_pct"] >= THRESHOLD_PCT}
    expected = expected_pairs(ROOT / "data" / "labels.csv")

    print(f"\nThreshold: {THRESHOLD_PCT}%")
    print(f"Expected overlapping pairs: {len(expected)}, found: {len(predicted & expected)}")
    for pair in sorted(expected - predicted, key=sorted):
        print(f"  missed: {' / '.join(sorted(pair))}")
    for pair in sorted(predicted - expected, key=sorted):
        print(f"  extra: {' / '.join(sorted(pair))}")
    print(f"Results saved to {output_file}")


if __name__ == "__main__":
    main()
