"""Find topics (no AI) and open items (Gemini) for the sample PDFs, and save them to insights.json."""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.classify.cache import ResultCache  # noqa: E402
from src.classify.service import classify_with_retries  # noqa: E402
from src.extract.keywords import top_terms  # noqa: E402
from src.extract.open_items import OPEN_PROMPT_VERSION, check_evidence  # noqa: E402
from src.ingest.extract import load_documents  # noqa: E402
from src.overlap.compare import OVERLAP_THRESHOLD_PCT, compare_documents  # noqa: E402


def open_items_key(text: str, model: str) -> str:
    return hashlib.sha256(f"{OPEN_PROMPT_VERSION}|{model}|{text}".encode("utf-8")).hexdigest()


def main() -> None:
    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY is not set. Add it to the .env file and run again.")
        sys.exit(1)
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

    from src.extract.gemini_open_items import extract_open_items
    from google import genai

    client = genai.Client(api_key=api_key)
    documents = load_documents(ROOT / "data" / "samples" / "pdf")
    texts = {doc.doc_id: doc.text for doc in documents}
    topics = top_terms(texts)
    overlap_rows = compare_documents(texts)
    for row in overlap_rows:
        row["overlapping"] = row["shared_pct"] >= OVERLAP_THRESHOLD_PCT

    # Labels from the classifier run (saved by run_classify.py), if it has been run.
    classifications_file = ROOT / "data" / "processed" / "classifications.json"
    labels = {}
    if classifications_file.exists():
        labels = {r["doc_id"]: r.get("label") for r in json.loads(classifications_file.read_text(encoding="utf-8"))}

    cache = ResultCache(ROOT / "data" / "processed" / "open_items_cache.json")

    insights = {}
    for i, doc in enumerate(documents):
        key = open_items_key(doc.text, model)
        cached = cache.get(key)
        if cached is not None:
            answer = cached
        else:
            if i > 0:
                time.sleep(13)  # stay under the free tier's 5 requests per minute
            try:
                answer = classify_with_retries(
                    lambda text: extract_open_items(client, text, model), doc.text
                )
            except Exception as exc:
                print(f"{doc.doc_id}: failed ({exc})")
                insights[doc.doc_id] = {"topics": topics[doc.doc_id], "open_items": [], "error": str(exc)}
                continue
            cache.set(key, answer)

        items = check_evidence(answer["items"], doc.text)
        insights[doc.doc_id] = {
            "label": labels.get(doc.doc_id),
            "topics": topics[doc.doc_id],
            "open_items": items,
        }
        grounded = sum(1 for item in items if item["grounded"])
        print(f"{doc.doc_id}: {len(items)} open items, {grounded} with evidence found in the document")

    output = {
        "documents": insights,
        "overlap": overlap_rows,
        "overlap_threshold_pct": OVERLAP_THRESHOLD_PCT,
    }
    output_file = ROOT / "data" / "processed" / "insights.json"
    output_file.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved to {output_file}")


if __name__ == "__main__":
    main()
