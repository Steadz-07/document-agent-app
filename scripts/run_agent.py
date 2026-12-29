"""Ask the document agent one question.

A live run uses at least 2 Gemini requests (one for the tool call, one for the answer),
so keep an eye on the free daily limit.

Usage (from the project folder):
    python scripts\\run_agent.py --dry-run "Which documents overlap?"   (no API calls)
    python scripts\\run_agent.py "Which documents overlap?"              (uses Gemini)
"""

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402
from google import genai  # noqa: E402

from src.agent.answers import save_answer  # noqa: E402
from src.agent.loop import ask  # noqa: E402
from src.agent.tools import Results, get_overlaps, list_documents  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Ask the document agent a question.")
    parser.add_argument("question", help="the question, in plain language")
    parser.add_argument("--dry-run", action="store_true", help="show what the tools return, no API calls")
    parser.add_argument("--max-calls", type=int, default=3, help="most tool calls allowed for one question")
    args = parser.parse_args()

    results = Results.load(
        ROOT / "data/processed/insights.json",
        ROOT / "data/processed/chunks.jsonl",
    )

    if args.dry_run:
        print("Dry run: no API calls. What the tools would return:\n")
        print("list_documents:", json.dumps(list_documents(results)[:3], indent=2), "...")
        print("get_overlaps:", json.dumps(get_overlaps(results)["pairs"], indent=2))
        return

    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        sys.exit("GEMINI_API_KEY is not set. Check your .env file.")
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

    client = genai.Client(api_key=api_key)
    result = ask(client, args.question, results, model=model, max_calls=args.max_calls)

    print(f"Model: {model}")
    print(f"Tool calls used: {result['tool_calls']}\n")
    if result.get("error"):
        print("Error:", result["error"])
        return

    print(result["answer"])
    saved = save_answer(
        ROOT / "data/processed/agent_answers.json",
        args.question,
        result["answer"],
        model=model,
        tool_calls=result["tool_calls"],
    )
    if saved:
        print("\nSaved for the results page (data\\processed\\agent_answers.json).")


if __name__ == "__main__":
    main()
