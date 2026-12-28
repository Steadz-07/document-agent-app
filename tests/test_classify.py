from pathlib import Path
from types import SimpleNamespace

from src.classify.cache import ResultCache, cache_key
from src.classify.evaluate import evaluate
from src.classify.service import classify_documents

MODEL = "test-model"


def fake_doc(doc_id: str, text: str):
    return SimpleNamespace(doc_id=doc_id, text=text)


def test_invalid_label_is_reported_and_not_cached(tmp_path: Path):
    cache = ResultCache(tmp_path / "cache.json")
    docs = [fake_doc("doc_01", "some text")]

    results = classify_documents(
        docs,
        classify_fn=lambda text: {"label": "banana", "confidence": 0.9, "reason": "x"},
        model=MODEL,
        cache=cache,
    )

    assert results[0]["error"] == "label not in allowed list"
    assert cache.get(cache_key("some text", MODEL)) is None


def test_second_run_uses_cache_and_skips_the_model(tmp_path: Path):
    calls = []

    def fake_classify(text):
        calls.append(text)
        return {"label": "invoice", "confidence": 0.95, "reason": "has a total due"}

    cache_file = tmp_path / "cache.json"
    docs = [fake_doc("doc_05", "INVOICE 2026-1147 total due")]

    classify_documents(docs, fake_classify, MODEL, ResultCache(cache_file))
    second = classify_documents(docs, fake_classify, MODEL, ResultCache(cache_file))

    assert len(calls) == 1
    assert second[0]["from_cache"] is True
    assert second[0]["label"] == "invoice"


def test_model_error_does_not_stop_the_run(tmp_path: Path):
    def flaky(text):
        if text == "bad":
            raise RuntimeError("quota exceeded")
        return {"label": "policy", "confidence": 0.8, "reason": "rules for staff"}

    docs = [fake_doc("doc_01", "bad"), fake_doc("doc_02", "good")]
    results = classify_documents(docs, flaky, MODEL, ResultCache(tmp_path / "c.json"))

    assert results[0]["error"] == "quota exceeded"
    assert results[1]["label"] == "policy"


def test_retries_quota_error_then_succeeds(tmp_path: Path):
    attempts = []
    waits = []

    def flaky(text):
        attempts.append(text)
        if len(attempts) == 1:
            raise RuntimeError("429 RESOURCE_EXHAUSTED. Please retry in 5.0s.")
        return {"label": "policy", "confidence": 0.8, "reason": "rules for staff"}

    docs = [fake_doc("doc_01", "some text")]
    results = classify_documents(
        docs, flaky, MODEL, ResultCache(tmp_path / "c.json"), sleep=waits.append
    )

    assert len(attempts) == 2
    assert waits == [6.0]  # the 5 seconds Google asked for, plus 1 second of margin
    assert results[0]["label"] == "policy"


def test_evaluate_counts_correct_and_mistakes():
    results = [
        {"doc_id": "doc_01", "label": "policy"},
        {"doc_id": "doc_02", "label": "invoice"},
    ]
    truth = {"doc_01": "policy", "doc_02": "contract"}

    report = evaluate(results, truth)

    assert report["correct"] == 1
    assert report["total"] == 2
    assert report["mistakes"][0]["expected"] == "contract"
    assert report["mistakes"][0]["predicted"] == "invoice"
