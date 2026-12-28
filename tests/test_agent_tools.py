from src.agent.tools import (
    Results,
    get_open_items,
    get_overlaps,
    list_documents,
    search_text,
)


def sample_results():
    insights = {
        "documents": {
            "doc_02": {"label": "status_report", "open_items": []},
            "doc_01": {
                "label": "other",
                "open_items": [{"text": "Canteen hours are still to come.", "evidence": "Details will follow."}],
            },
        },
        "overlap": [
            {"doc_a": "doc_03", "doc_b": "doc_13", "shared_pct": 82.4},
            {"doc_a": "doc_05", "doc_b": "doc_12", "shared_pct": 21.4},
            {"doc_a": "doc_08", "doc_b": "doc_11", "shared_pct": 58.3},
        ],
        "overlap_threshold_pct": 25.0,
    }
    chunks = [
        {"doc_id": "doc_01", "chunk_index": 0, "text": "The canteen opens late in December."},
        {"doc_id": "doc_02", "chunk_index": 0, "text": "Integration testing needs more time."},
        {"doc_id": "doc_02", "chunk_index": 1, "text": "Integration is delayed by the vendor."},
    ]
    return Results(insights, chunks)


def test_list_documents_is_sorted_and_has_labels():
    docs = list_documents(sample_results())
    assert [d["doc_id"] for d in docs] == ["doc_01", "doc_02"]
    assert docs[1]["label"] == "status_report"


def test_get_open_items_returns_text_and_evidence():
    result = get_open_items(sample_results(), "doc_01")
    assert result["open_items"] == [
        {"text": "Canteen hours are still to come.", "evidence": "Details will follow."}
    ]


def test_get_open_items_reports_unknown_document():
    result = get_open_items(sample_results(), "doc_99")
    assert "unknown document" in result["error"]


def test_get_overlaps_uses_threshold_and_sorts_highest_first():
    result = get_overlaps(sample_results())
    assert result["min_pct"] == 25.0
    assert [p["shared_pct"] for p in result["pairs"]] == [82.4, 58.3]


def test_get_overlaps_accepts_a_lower_minimum():
    result = get_overlaps(sample_results(), min_pct=20)
    assert len(result["pairs"]) == 3


def test_search_text_needs_every_word_and_ignores_case():
    hits = search_text(sample_results(), "INTEGRATION vendor")["hits"]
    assert [(h["doc_id"], h["chunk_index"]) for h in hits] == [("doc_02", 1)]


def test_search_text_respects_the_limit():
    hits = search_text(sample_results(), "is", limit=1)["hits"]
    assert len(hits) == 1


def test_search_text_rejects_empty_query():
    assert "empty" in search_text(sample_results(), "   ")["error"]
