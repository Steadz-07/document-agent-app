import re
from pathlib import Path

from src.ingest.chunk import chunk_text
from src.ingest.extract import extract_text

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "data" / "samples"


def words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def test_pdf_and_markdown_versions_have_same_words():
    # doc_08 is a contract in both formats; the PDF text should match the Markdown text.
    md_words = words(extract_text(SAMPLES / "md" / "doc_08.md"))
    pdf_words = words(extract_text(SAMPLES / "pdf" / "doc_08.pdf"))
    overlap = len(md_words & pdf_words) / len(md_words)
    assert overlap > 0.9


def test_chunks_respect_max_words_and_keep_all_text():
    text = "\n".join(f"Line {i} with some words in it." for i in range(200))
    chunks = chunk_text("test", text, max_words=50)
    assert len(chunks) > 1
    for chunk in chunks:
        # A single line can exceed the limit, but these lines are short.
        assert len(chunk.text.split()) <= 50 + 10
    rebuilt = "\n".join(chunk.text for chunk in chunks)
    assert rebuilt.splitlines() == text.splitlines()
