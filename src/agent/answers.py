"""Save the agent's answers, so they can be shown on the results page.

Answers are stored in one JSON file. Asking the same question again replaces the old answer.
Empty answers are never saved, so an error cannot end up on the page.
"""

import json
from datetime import date
from pathlib import Path


def load_answers(path):
    path = Path(path)
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_answer(path, question, answer, model, tool_calls, today=None):
    """Save one answer. Returns True if it was saved, False if the answer was empty."""
    if not answer:
        return False
    answers = [a for a in load_answers(path) if a["question"] != question]
    answers.append({
        "question": question,
        "answer": answer,
        "model": model,
        "tool_calls": tool_calls,
        "date": (today or date.today()).isoformat(),
    })
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8")
    return True
