"""Topics without AI: the words that make each document different from the others (TF-IDF)."""
import math
import re
from collections import Counter

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "will", "are", "from", "has", "have",
    "was", "been", "not", "all", "each", "its", "our", "their", "into", "per", "one",
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "who", "what",
    "when", "where", "which", "should", "must", "may", "can", "also", "but", "they", "them",
    "than", "then", "there", "these", "those", "such", "any", "other", "more", "most",
    "only", "over", "under", "before", "after", "about", "between", "within", "without",
    "per", "via", "etc", "yes", "use", "used", "using", "based", "date", "page",
}


def words(text: str) -> list[str]:
    # Letters only, so numbers and punctuation are ignored. Words of 3 letters or fewer are skipped.
    return [w for w in re.findall(r"[^\W\d_]+", text.lower()) if len(w) > 3 and w not in STOPWORDS]


def top_terms(texts: dict[str, str], top_n: int = 5) -> dict[str, list[dict]]:
    """texts: doc_id -> text. Returns the top_n most distinctive terms for each document."""
    doc_words = {doc_id: words(text) for doc_id, text in texts.items()}
    n_docs = len(texts)

    # In how many documents does each word appear?
    doc_frequency = Counter()
    for tokens in doc_words.values():
        doc_frequency.update(set(tokens))

    result = {}
    for doc_id, tokens in doc_words.items():
        counts = Counter(tokens)
        total = len(tokens) or 1
        scores = {
            term: (count / total) * math.log((n_docs + 1) / (doc_frequency[term] + 1))
            for term, count in counts.items()
        }
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:top_n]
        result[doc_id] = [{"term": term, "score": round(score, 4)} for term, score in ranked]
    return result
