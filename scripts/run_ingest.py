"""Read the sample PDFs, split them into chunks and write data/processed/chunks.jsonl."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ingest.chunk import chunk_text  # noqa: E402
from src.ingest.extract import load_documents  # noqa: E402


def main() -> None:
    source_folder = ROOT / "data" / "samples" / "pdf"
    output_file = ROOT / "data" / "processed" / "chunks.jsonl"
    output_file.parent.mkdir(parents=True, exist_ok=True)

    documents = load_documents(source_folder)
    total_chunks = 0
    with output_file.open("w", encoding="utf-8") as f:
        for doc in documents:
            chunks = chunk_text(doc.doc_id, doc.text)
            total_chunks += len(chunks)
            for chunk in chunks:
                record = {
                    "doc_id": chunk.doc_id,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"{doc.doc_id}: {len(doc.text)} chars, {len(chunks)} chunks")

    print(f"Wrote {total_chunks} chunks from {len(documents)} documents to {output_file}")


if __name__ == "__main__":
    main()
