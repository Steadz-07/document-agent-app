"""Open items: what a document leaves unresolved. Prompt and checks only, no API call here."""

OPEN_PROMPT_VERSION = "open-items-v2"

OPEN_PROMPT_TEMPLATE = """You read a business document and list only its open items: questions with no answer yet, decisions not yet made, facts the document says are not confirmed, or information it says will come later.

Do NOT report:
- Terms, conditions or options that are simply stated, such as "renewable" or "subject to change".
- Action items that have an owner and a date, unless the document says the outcome is still unknown.
- Risks or delays that already have a stated cause and plan.
- General requests for feedback.

Rules:
- Report each open item once, even if the document mentions it more than once.
- For each item, give a one-sentence description and the exact sentence from the document that shows it, copied word for word.
- If the document has no open items, return an empty list.

Document:
\"\"\"
{document}
\"\"\"
"""


def build_open_prompt(document_text: str) -> str:
    return OPEN_PROMPT_TEMPLATE.format(document=document_text)


def normalize(text: str) -> str:
    # PDF text often breaks lines in the middle of a sentence, so compare words, not lines.
    return " ".join(text.lower().split())


def check_evidence(items: list[dict], document_text: str) -> list[dict]:
    """Mark each item as grounded if its quoted evidence really appears in the document."""
    source = normalize(document_text)
    checked = []
    for item in items:
        evidence = normalize(item.get("evidence", ""))
        checked.append({**item, "grounded": bool(evidence) and evidence in source})
    return checked
