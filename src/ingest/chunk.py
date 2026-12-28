"""Split document text into chunks of roughly max_words words."""
from dataclasses import dataclass


@dataclass
class Chunk:
    doc_id: str
    chunk_index: int
    text: str


def chunk_text(doc_id: str, text: str, max_words: int = 150) -> list[Chunk]:
    # Use non-empty lines as units. PDF extraction often drops blank lines
    # between paragraphs, so splitting on blank lines is not reliable.
    units = [line.strip() for line in text.splitlines() if line.strip()]

    pieces: list[str] = []
    buffer: list[str] = []
    buffer_words = 0
    for unit in units:
        unit_words = len(unit.split())
        if buffer and buffer_words + unit_words > max_words:
            pieces.append("\n".join(buffer))
            buffer, buffer_words = [], 0
        buffer.append(unit)
        buffer_words += unit_words
    if buffer:
        pieces.append("\n".join(buffer))

    return [Chunk(doc_id=doc_id, chunk_index=i, text=piece) for i, piece in enumerate(pieces)]
