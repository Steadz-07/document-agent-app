from src.extract.keywords import top_terms, words
from src.extract.open_items import check_evidence, normalize


def test_top_terms_prefers_words_unique_to_a_document():
    texts = {
        "policy": "remote remote policy vpn access for remote staff",
        "invoice": "invoice total payment due within thirty days",
    }
    result = top_terms(texts)
    assert result["policy"][0]["term"] == "remote"
    assert all(item["term"] != "invoice" for item in result["policy"])


def test_stopwords_and_short_words_are_ignored():
    # "the", "and", "for" are stopwords; "cat", "dog", "all" are 3 letters or fewer.
    assert words("The cat and the dog for all") == []
    assert words("Supplier delivers goods") == ["supplier", "delivers", "goods"]


def test_evidence_found_in_document_is_grounded():
    document = "The supplier must confirm delivery dates. The contract ends in May."
    items = [{"text": "Delivery dates are unconfirmed", "evidence": "The supplier must confirm delivery dates."}]
    checked = check_evidence(items, document)
    assert checked[0]["grounded"] is True


def test_evidence_not_in_document_is_flagged():
    document = "The contract ends in May."
    items = [{"text": "Who signs?", "evidence": "Someone must sign the agreement."}]
    checked = check_evidence(items, document)
    assert checked[0]["grounded"] is False


def test_evidence_split_across_lines_still_matches():
    document = "The vendor will\ndeliver the sensors\nby June."
    items = [{"text": "Sensor delivery", "evidence": "The vendor will deliver the sensors by June."}]
    assert check_evidence(items, document)[0]["grounded"] is True


def test_empty_evidence_is_never_grounded():
    assert check_evidence([{"text": "x", "evidence": ""}], "any text")[0]["grounded"] is False
    assert normalize("  A\n  B ") == "a b"
