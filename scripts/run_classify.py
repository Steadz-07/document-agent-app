"""Classify the sample PDFs with Gemini and compare the result with data/labels.csv."""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.classify.cache import ResultCache  # noqa: E402
from src.classify.evaluate import evaluate, load_truth  # noqa: E402
from src.classify.service import classify_documents  # noqa: E402
from src.ingest.extract import load_documents  # noqa: E402


def main() -> None:
    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY is not set. Add it to the .env file and run again.")
        sys.exit(1)
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

    # Imported here so the tests can run without the Gemini SDK loaded.
    from src.classify.gemini_classifier import classify_text, make_client

    client = make_client(api_key)
    documents = load_documents(ROOT / "data" / "samples" / "pdf")
    cache = ResultCache(ROOT / "data" / "processed" / "classification_cache.json")

    results = classify_documents(
        documents,
        classify_fn=lambda text: classify_text(client, text, model),
        model=model,
        cache=cache,
        # Free tier allows 5 requests per minute, so wait 13 seconds between calls.
        min_interval_seconds=13.0,
    )

    output_file = ROOT / "data" / "processed" / "classifications.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    report = evaluate(results, load_truth(ROOT / "data" / "labels.csv"))
    print(f"Model: {model}")
    print(f"Accuracy: {report['correct']}/{report['total']} = {report['accuracy']:.0%}")
    for mistake in report["mistakes"]:
        print(
            f"  {mistake['doc_id']}: expected {mistake['expected']}, "
            f"got {mistake['predicted']}"
            + (f" ({mistake['error']})" if mistake["error"] else "")
        )
    print(f"Results saved to {output_file}")


if __name__ == "__main__":
    main()
