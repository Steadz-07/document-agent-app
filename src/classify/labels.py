"""Allowed labels and the prompt sent to the model.

Bump PROMPT_VERSION whenever the prompt changes, so cached results from the
old prompt are not reused.
"""

PROMPT_VERSION = "classify-v1"

LABEL_DESCRIPTIONS = {
    "contract": "A legal agreement between parties, with terms, liability, termination or signatures.",
    "policy": "An internal rule or guideline that employees must follow.",
    "meeting_notes": "A record of a meeting: attendees, decisions, action items or discussion.",
    "status_report": "A progress update on a programme or project: status, budget, risks, next steps.",
    "technical_spec": "A description of how a system, API, or process is built, with endpoints, data or limits.",
    "invoice": "A bill requesting payment, with amounts, VAT and a total due.",
    "other": "Anything that does not fit the labels above.",
}

LABELS = list(LABEL_DESCRIPTIONS.keys())

PROMPT_TEMPLATE = """You classify business documents from a company's files.

Choose exactly one label from this list:
{label_guide}

Rules:
- Base the decision only on the document text.
- Use "other" if no other label fits.
- confidence is a number from 0 to 1.
- reason is one short sentence.

Document:
\"\"\"
{document}
\"\"\"
"""


def build_prompt(document_text: str) -> str:
    label_guide = "\n".join(
        f"- {label}: {description}" for label, description in LABEL_DESCRIPTIONS.items()
    )
    return PROMPT_TEMPLATE.format(label_guide=label_guide, document=document_text)
