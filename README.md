# Document Agent App

Classifies company documents by type, finds overlaps between them, and lists open items.
Portfolio project: runs once over a sample corpus, caches results, and shows them in a static HTML page.

# Results Page

https://steadz-07.github.io/document-agent-app/

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a Gemini API key in Google AI Studio, then copy `.env.example` to `.env` and paste the key into it.

## Run

Extract and chunk the sample PDFs:

```
python scripts/run_ingest.py
```

Find shared wording between documents (no AI model, no API quota):

```
python scripts/run_overlap.py
```

Classify the sample PDFs with Gemini and compare with the labels:

```
python scripts/run_classify.py
```

Results are saved to `data/processed/`. Model answers are cached in
`data/processed/classification_cache.json`, so rerunning does not call Gemini again for unchanged documents.

Find the main topics, compare overlaps, and list open items (this calls Gemini once per uncached document):

```
python scripts/run_insights.py
```

Output goes to `data/processed/insights.json`. Open-item answers are cached in
`data/processed/open_items_cache.json`. The open-items prompt is versioned (`OPEN_PROMPT_VERSION` in
`src/extract/open_items.py`), so changing the prompt means a new version and fresh calls.

Build the results page from the saved results (no API calls):

```
python scripts/build_report.py
```

This scores the open items against `data/open_items_answer_key.csv` and writes `docs/index.html`. Open that file in a browser.

Ask the document agent a question in plain language:

```
python scripts/run_agent.py --dry-run "Which documents overlap?"
python scripts/run_agent.py "Which documents overlap?"
```

The first command shows what the tools would return, with no API calls. The second asks Gemini, which answers by calling read-only tools over the saved results. A live question uses at least 2 Gemini requests, so keep an eye on the free daily limit.

### How the agent works

- **Tools:** `list_documents`, `get_open_items`, `get_overlaps` and `search_text`. They only read the saved results (`src/agent/tools.py`).
- **Loop:** Gemini asks for a tool, the code runs it and sends the result back, and Gemini answers. A question can use at most 3 tool calls by default (`--max-calls`).
- **Threshold:** the instructions tell the model to use the pipeline's overlap threshold (25%) and to say when it mentions a pair below it (`src/agent/loop.py`).

### How the open items are scored

- **Answer key:** `data/open_items_answer_key.csv` lists the open items each document should have. Rows marked `not_open` are traps: things that look open but are not.
- **Matching:** an item counts as found when its text contains all the keywords in the key row.
- **Precision:** the share of reported items that are real open items.
- **Recall:** the share of real open items that the agent found.
- **Tuning vs testing:** the prompt was adjusted using all 17 sample documents, so these scores show fit to this set, not accuracy on new documents. A proper test needs new documents and a key written by someone outside the project.

### Results so far

| Prompt | Original key (5 items) | Revised key (7 items) |
|---|---|---|
| v1 | 56% precision, 100% recall | 56% precision, 71% recall |
| v2 | 62% precision, 100% recall | 88% precision, 100% recall |

The original key was written after the first run (prompt v1). It was revised on 28 Dec 2026, when a review of the v2 output showed that it had missed two real open items in doc_15. Prompt v1 did not find those two items either, so its recall drops with the revised key. Compare the prompts within one column, not across columns.

Classification: 17 of 17 correct on the sample labels. The labels were written alongside the documents, so this is an easy test.

## Tests

Run the tests (these do not call Gemini):

```
pytest
```

The tests check the code, not the sample documents:

- `test_ingest.py`
  - `test_pdf_and_markdown_versions_have_same_words`: the PDF and Markdown versions of one document contain the same words.
  - `test_chunks_respect_max_words_and_keep_all_text`: splitting text into chunks keeps every line and respects the size limit.
- `test_overlap.py`
  - `test_identical_documents_share_everything`: two identical texts are 100% shared.
  - `test_unrelated_documents_share_nothing`: two unrelated texts share 0%.
  - `test_shared_paragraph_is_detected`: a shared paragraph is found between two different reports.
  - `test_shingles_are_consecutive_words`: phrases are built from consecutive words.
  - `test_shared_percentage_uses_smaller_document`: the percentage is measured against the smaller document.
  - `test_longest_shared_run_counts_words`: the longest identical passage is counted in words.
- `test_classify.py`
  - `test_invalid_label_is_reported_and_not_cached`: a label outside the allowed list is reported as an error and not saved.
  - `test_second_run_uses_cache_and_skips_the_model`: a second run reuses saved answers and does not call the model.
  - `test_model_error_does_not_stop_the_run`: one failed document does not stop the others.
  - `test_retries_quota_error_then_succeeds`: a quota error is retried after the wait Google asks for.
  - `test_evaluate_counts_correct_and_mistakes`: accuracy and mistakes are counted correctly.

- `test_agent_tools.py`
  - Checks that the four agent tools return the right documents, open items, overlaps and passages, and that bad input gives a clear message.
- `test_agent_loop.py`
  - Checks the Gemini loop with a fake model, so no quota is used: a plain answer, a tool call and its reply, the tool call limit, unknown tools, bad arguments, and the threshold in the instructions.

- `test_insights.py`
  - Checks that the most distinctive words are picked as topics, that common and short words are ignored, and that an open-item quote counts only when it appears in the document, including across line breaks.

## Data

- `data/samples/pdf` and `data/samples/md`: synthetic corpus, same 17 documents in two formats.
- `data/labels.csv`: ground-truth labels and overlap pairs, using the same IDs.
- `data/open_items_answer_key.csv`: the open items each document should contain, with matching keywords. Rows added on a later date say so in the `added` column.
