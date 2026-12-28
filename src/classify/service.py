"""Run the classifier over documents: cache, pacing, retries and answer checks."""
import re
import time
from typing import Callable

from src.classify.cache import ResultCache, cache_key
from src.classify.labels import LABELS

RETRYABLE_MARKERS = ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE")


def _retry_delay(message: str, attempt: int) -> float:
    # Google's error text often says "Please retry in 49.7s".
    match = re.search(r"retry in ([\d.]+)s", message)
    if match:
        return float(match.group(1)) + 1
    return 15.0 * attempt


def classify_with_retries(
    classify_fn: Callable[[str], dict],
    text: str,
    max_attempts: int = 4,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    for attempt in range(1, max_attempts + 1):
        try:
            return classify_fn(text)
        except Exception as exc:
            message = str(exc)
            retryable = any(marker in message for marker in RETRYABLE_MARKERS)
            if not retryable or attempt == max_attempts:
                raise
            sleep(_retry_delay(message, attempt))
    raise RuntimeError("unreachable")


def classify_documents(
    documents,
    classify_fn: Callable[[str], dict],
    model: str,
    cache: ResultCache,
    min_interval_seconds: float = 0.0,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    """documents: objects with doc_id and text. classify_fn: text -> {label, confidence, reason}."""
    results = []
    last_call = None
    for doc in documents:
        key = cache_key(doc.text, model)
        cached = cache.get(key)
        if cached is not None:
            results.append({"doc_id": doc.doc_id, **cached, "from_cache": True})
            continue

        # Space out calls so the free tier's requests-per-minute limit is not hit.
        if last_call is not None and min_interval_seconds:
            wait = min_interval_seconds - (time.monotonic() - last_call)
            if wait > 0:
                sleep(wait)
        last_call = time.monotonic()

        try:
            answer = classify_with_retries(classify_fn, doc.text, sleep=sleep)
        except Exception as exc:  # keep going if one document fails
            results.append({"doc_id": doc.doc_id, "label": None, "error": str(exc), "from_cache": False})
            continue

        if answer.get("label") not in LABELS:
            # Invalid answers are reported and not cached, so the next run tries again.
            results.append({
                "doc_id": doc.doc_id,
                "label": answer.get("label"),
                "error": "label not in allowed list",
                "from_cache": False,
            })
            continue

        cache.set(key, answer)
        results.append({"doc_id": doc.doc_id, **answer, "from_cache": False})
    return results
