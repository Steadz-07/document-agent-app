"""Find shared wording between documents. No AI model is used here."""
import re
from difflib import SequenceMatcher
from itertools import combinations

SHINGLE_SIZE = 5
# Two documents count as overlapping if this share of phrases is shared.
# Tuned with SHINGLE_SIZE = 5: invoices share a template (about 21%), so the cutoff sits above that.
OVERLAP_THRESHOLD_PCT = 25.0


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def shingles(tokens: list[str], size: int = SHINGLE_SIZE) -> set[tuple[str, ...]]:
    # Every run of `size` consecutive words, e.g. ("the", "service", "credit", "of", "2%").
    return {tuple(tokens[i : i + size]) for i in range(len(tokens) - size + 1)}


def shared_percentage(a: set, b: set) -> float:
    """Share of the smaller document's phrases that also appear in the other document."""
    if not a or not b:
        return 0.0
    return 100 * len(a & b) / min(len(a), len(b))


def longest_shared_run(a_tokens: list[str], b_tokens: list[str]) -> int:
    """Length, in words, of the longest identical passage in both documents."""
    match = SequenceMatcher(None, a_tokens, b_tokens, autojunk=False).find_longest_match(
        0, len(a_tokens), 0, len(b_tokens)
    )
    return match.size


def compare_documents(texts: dict[str, str]) -> list[dict]:
    """texts: doc_id -> text. Returns one row per pair of documents."""
    tokens = {doc_id: tokenize(text) for doc_id, text in texts.items()}
    phrases = {doc_id: shingles(t) for doc_id, t in tokens.items()}
    rows = []
    for a, b in combinations(sorted(texts), 2):
        rows.append({
            "doc_a": a,
            "doc_b": b,
            "shared_pct": round(shared_percentage(phrases[a], phrases[b]), 1),
            "longest_shared_run_words": longest_shared_run(tokens[a], tokens[b]),
        })
    return rows
