"""Build a static HTML report from the document agent's saved results.

Reads the saved insights, the open-items answer key and labels.csv, scores the
agent against them, and writes docs/index.html. It makes no API calls, so it
can run any time. Open docs/index.html in a browser, or publish the docs/
folder with GitHub Pages.

Usage (from the project folder):
    python scripts\\build_report.py
"""

import argparse
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Edit this when a clean test set exists (see the interview notes).
SCOPE_NOTE = (
    "First results on 17 synthetic documents. The prompt was adjusted using these "
    "same documents, so the scores show fit to this set, not accuracy on new "
    "documents. A proper test needs fresh documents and an answer key written by "
    "someone outside the project."
)

CSS = """
:root { --ink:#1d2433; --muted:#6b7280; --line:#e5e7eb; --bg:#f7f8fb; --card:#fff;
        --ok:#15803d; --okbg:#dcfce7; --bad:#b91c1c; --badbg:#fee2e2;
        --grey:#475569; --greybg:#e2e8f0; --accent:#1e4fa3; --warn:#92400e; --warnbg:#fef3c7; }
* { box-sizing: border-box; }
body { margin:0; font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
       background:var(--bg); color:var(--ink); line-height:1.5; }
main { max-width:1080px; margin:0 auto; padding:40px 24px 64px; }
header h1 { margin:0 0 6px; font-size:30px; letter-spacing:-0.01em; }
header p { margin:0; color:var(--muted); }
h2 { font-size:19px; margin:40px 0 14px; }
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; margin-top:26px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px; }
.card .label { font-size:13px; color:var(--muted); }
.card .value { font-size:32px; font-weight:700; margin-top:4px; }
.card .sub { font-size:13px; color:var(--muted); margin-top:2px; }
.note { margin-top:22px; background:var(--warnbg); color:var(--warn); border-radius:10px;
        padding:14px 18px; font-size:14px; }
table { width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line);
        border-radius:12px; overflow:hidden; font-size:14px; }
th, td { padding:10px 14px; text-align:left; border-bottom:1px solid var(--line); }
th { background:#f1f3f8; font-weight:600; color:var(--grey); }
tr:last-child td { border-bottom:none; }
.bar { height:8px; background:#e5e7eb; border-radius:4px; min-width:120px; }
.bar > span { display:block; height:100%; border-radius:4px; background:var(--accent); }
.flag { font-size:12px; font-weight:600; padding:2px 8px; border-radius:999px; }
.flag.yes { background:var(--okbg); color:var(--ok); }
.flag.no { background:var(--greybg); color:var(--grey); }
.docs { display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:14px; }
.doc { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px 18px; }
.doc header { display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:8px; }
.doc h3 { margin:0; font-size:16px; }
.label-tag { font-size:12px; background:#eef2ff; color:var(--accent); padding:2px 8px; border-radius:999px; }
.topics { margin:8px 0 10px; display:flex; flex-wrap:wrap; gap:6px; }
.topic { font-size:12px; background:#f1f3f8; color:var(--grey); padding:2px 8px; border-radius:6px; }
.item { border-top:1px solid var(--line); padding:9px 0 0; margin-top:9px; font-size:14px; }
.item .verdict { font-size:11px; font-weight:700; padding:1px 7px; border-radius:6px; margin-right:6px; }
.v-right { background:var(--okbg); color:var(--ok); }
.v-wrong { background:var(--badbg); color:var(--bad); }
.v-skip { background:var(--greybg); color:var(--grey); }
.item .why { color:var(--muted); font-size:12px; }
.item .quote { color:var(--muted); font-size:12px; font-style:italic; margin-top:3px; }
.none { color:var(--muted); font-size:14px; margin-top:8px; }
.missed li { margin:6px 0; }
footer { margin-top:48px; color:var(--muted); font-size:13px; }
h2 { border-left:4px solid var(--accent); padding-left:10px; }
[hidden] { display:none !important; }
.hero { background:linear-gradient(135deg,#1e4fa3 0%,#6d28d9 55%,#db2777 100%); color:#fff;
        border-radius:16px; padding:30px 32px; box-shadow:0 10px 30px rgba(30,79,163,.25); }
.hero h1 { color:#fff; }
.hero p { color:#e0e7ff; }
.cards .card { border-top:4px solid var(--accent); transition:transform .15s, box-shadow .15s; }
.cards .card:nth-child(2) { border-top-color:#15803d; }
.cards .card:nth-child(3) { border-top-color:#7c3aed; }
.cards .card:nth-child(4) { border-top-color:#ea580c; }
.cards .card:nth-child(5) { border-top-color:#0d9488; }
.card:hover, .doc:hover { transform:translateY(-2px); box-shadow:0 8px 20px rgba(0,0,0,.08); }
.doc { transition:transform .15s, box-shadow .15s; }
table tr:hover td { background:#f8fafc; }
.bar > span { animation:grow .9s ease-out; }
@keyframes grow { from { width:0; } }
.filters { display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin:0 0 10px; }
.pill { border:1px solid var(--line); background:#fff; color:var(--grey); padding:7px 14px;
        border-radius:999px; font:inherit; font-size:13px; cursor:pointer; }
.pill:hover { border-color:var(--accent); color:var(--accent); }
.pill.active { background:var(--accent); border-color:var(--accent); color:#fff; }
.pill[data-filter="right"].active { background:var(--ok); border-color:var(--ok); }
.pill[data-filter="wrong"].active { background:var(--bad); border-color:var(--bad); }
.pill[data-filter="skip"].active { background:var(--grey); border-color:var(--grey); }
#search { flex:1; min-width:220px; padding:8px 14px; border:1px solid var(--line); border-radius:999px;
          font:inherit; font-size:14px; background:#fff; }
#search:focus { outline:2px solid var(--accent); border-color:transparent; }
.doc header { cursor:pointer; user-select:none; }
.doc header::after { content:"\25BE"; color:var(--muted); }
.doc.collapsed header::after { content:"\25B8"; }
.doc.collapsed .topics, .doc.collapsed .item { display:none; }
.doc header h3 { flex:1; }
.qa { background:var(--card); border:1px solid var(--line); border-left:4px solid var(--accent);
      border-radius:10px; padding:14px 18px; margin-top:12px; }
.qa-q { font-weight:600; }
.qa-a { margin-top:6px; white-space:pre-wrap; font-size:14px; }
.qa-meta { margin-top:8px; font-size:12px; color:var(--muted); }
.card[data-target] { cursor:pointer; }
.card[data-target]:focus { outline:2px solid var(--accent); outline-offset:2px; }
html { scroll-behavior:smooth; }
"""

JS = """
(function () {
  let current = 'all';
  const search = document.getElementById('search');
  const pills = document.querySelectorAll('[data-filter]');
  const docs = document.querySelectorAll('.doc');
  const count = document.getElementById('count');

  function apply() {
    const q = search.value.trim().toLowerCase();
    docs.forEach(function (doc) {
      let visible = 0;
      doc.querySelectorAll('.item').forEach(function (item) {
        const show = current === 'all' || item.dataset.verdict === current;
        item.hidden = !show;
        if (show) visible += 1;
      });
      const textMatch = !q || doc.dataset.search.indexOf(q) !== -1;
      const verdictMatch = current === 'all' || visible > 0;
      doc.hidden = !(textMatch && verdictMatch);
    });
    const shown = document.querySelectorAll('.doc:not([hidden])').length;
    count.textContent = 'Showing ' + shown + ' of ' + docs.length + ' documents';
  }

  pills.forEach(function (pill) {
    pill.addEventListener('click', function () {
      current = pill.dataset.filter;
      pills.forEach(function (p) { p.classList.toggle('active', p === pill); });
      apply();
    });
  });
  search.addEventListener('input', apply);
  document.querySelectorAll('.doc header').forEach(function (header) {
    header.addEventListener('click', function () {
      header.parentElement.classList.toggle('collapsed');
    });
  });
  document.querySelectorAll('.card[data-target]').forEach(function (card) {
    function go() {
      document.getElementById(card.dataset.target).scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    card.addEventListener('click', go);
    card.addEventListener('keydown', function (e) { if (e.key === 'Enter') go(); });
  });
  apply();
})();
"""


def esc(value):
    return html.escape(str(value))


def pct(value):
    return f"{value * 100:.0f}%"


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def keywords_match(text, keywords):
    """True when every ';'-separated keyword appears in the text (case-insensitive)."""
    lowered = text.lower()
    parts = [k.strip().lower() for k in keywords.split(";") if k.strip()]
    return bool(parts) and all(part in lowered for part in parts)


def score_open_items(documents, key_rows):
    expected_idx = [i for i, r in enumerate(key_rows) if r["kind"] == "expected"]
    matched = set()
    reports = {}
    right = wrong = 0

    for doc_id in sorted(documents):
        rows = []
        for item in documents[doc_id].get("open_items", []):
            text = item["text"]
            verdict, why = "wrong", "not in the answer key"
            for i, key in enumerate(key_rows):
                if key["doc_id"] != doc_id or not keywords_match(text, key["keywords"]):
                    continue
                if key["kind"] == "borderline":
                    verdict, why = "skip", "borderline, not scored"
                elif key["kind"] == "not_open":
                    verdict, why = "wrong", "the key says this is not an open item"
                elif i in matched:
                    verdict, why = "wrong", "duplicate of an item already counted"
                else:
                    matched.add(i)
                    verdict, why = "right", "matches the answer key"
                break
            if verdict == "right":
                right += 1
            elif verdict == "wrong":
                wrong += 1
            rows.append({"text": text, "verdict": verdict, "why": why,
                         "evidence": item.get("evidence", "")})
        reports[doc_id] = rows

    reported = right + wrong
    return {
        "reports": reports,
        "right": right,
        "wrong": wrong,
        "precision": right / reported if reported else 0.0,
        "found": len(matched),
        "expected": len(expected_idx),
        "recall": len(matched) / len(expected_idx) if expected_idx else 0.0,
        "missed": [key_rows[i] for i in expected_idx if i not in matched],
    }


def score_classification(documents, label_rows):
    truth = {r["doc_id"]: r["label"] for r in label_rows}
    total = sum(1 for d in documents if d in truth)
    correct = sum(1 for d, info in documents.items() if d in truth and truth[d] == info.get("label"))
    return correct, total


def score_overlap(rows, label_rows, threshold):
    expected = {tuple(sorted((r["doc_id"], r["duplicate_of"])))
                for r in label_rows if r.get("duplicate_of")}
    found = 0
    ordered = sorted(rows, key=lambda r: -r["shared_pct"])
    for row in ordered:
        pair = tuple(sorted((row["doc_a"], row["doc_b"])))
        if pair in expected and row["overlapping"]:
            found += 1
    return ordered, found, len(expected)


def render_classification(documents, label_rows):
    truth = {r["doc_id"]: r["label"] for r in label_rows}
    body = []
    for doc_id in sorted(documents):
        predicted = documents[doc_id].get("label", "")
        correct_label = truth.get(doc_id, "")
        if predicted == correct_label:
            flag = '<span class="flag yes">correct</span>'
        else:
            flag = ('<span class="flag no" style="background:var(--badbg);color:var(--bad)">'
                    'wrong</span>')
        body.append(
            f"<tr><td>{esc(doc_id)}</td><td>{esc(correct_label)}</td>"
            f"<td>{esc(predicted)}</td><td>{flag}</td></tr>"
        )
    return (
        "<table><thead><tr><th>Document</th><th>Correct label</th>"
        "<th>Agent label</th><th>Result</th></tr></thead><tbody>"
        + "".join(body) + "</tbody></table>"
    )


def format_answer(text):
    """Escape the answer, then turn **bold** markdown into bold text."""
    import re
    escaped = esc(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)


def render_answers(answers):
    if not answers:
        return ""
    cards = []
    for a in sorted(answers, key=lambda a: a.get("date", "")):
        cards.append(
            "<div class='qa'>"
            f"<div class='qa-q'>{esc(a['question'])}</div>"
            f"<div class='qa-a'>{format_answer(a['answer'])}</div>"
            f"<div class='qa-meta'>{esc(a.get('date', ''))} &middot; {esc(a.get('model', ''))} &middot; "
            f"{a.get('tool_calls', 0)} tool call(s)</div>"
            "</div>"
        )
    return (
        "<h2 id='agent'>Ask the agent</h2>"
        "<p class='none'>Answers written by Gemini from the saved results, using the same read-only tools "
        "as the pipeline. The two questions below were checked by hand against the answer key and the "
        "labels. That is a spot check, not a full test.</p>"
        + "".join(cards)
    )


def render_overlap(rows, expected_pairs_set, threshold):
    body = []
    top = max((r["shared_pct"] for r in rows), default=100) or 100
    for row in rows[:12]:
        pair = tuple(sorted((row["doc_a"], row["doc_b"])))
        is_expected = pair in expected_pairs_set
        flag = ('<span class="flag yes">above threshold</span>' if row["overlapping"]
                else '<span class="flag no">below threshold</span>')
        expected_mark = " &middot; planted pair" if is_expected else ""
        width = min(100, row["shared_pct"] / top * 100)
        body.append(
            f"<tr><td>{esc(row['doc_a'])} &harr; {esc(row['doc_b'])}{expected_mark}</td>"
            f"<td><div class='bar'><span style='width:{width:.0f}%'></span></div></td>"
            f"<td>{row['shared_pct']:.1f}%</td>"
            f"<td>{row['longest_shared_run_words']} words</td><td>{flag}</td></tr>"
        )
    return (
        "<table><thead><tr><th>Pair</th><th>Shared text</th><th>Share</th>"
        "<th>Longest shared run</th><th>Threshold</th></tr></thead><tbody>"
        + "".join(body) + "</tbody></table>"
        + f"<p class='none'>Threshold: {threshold:.0f}% of the smaller document. "
          "Pairs are shown from the highest share down, top 12.</p>"
    )


def render_document(doc_id, info, report_rows):
    topics = "".join(f"<span class='topic'>{esc(t['term'])}</span>"
                     for t in info.get("topics", [])[:5])
    items_html = []
    for row in report_rows:
        cls = {"right": "v-right", "wrong": "v-wrong", "skip": "v-skip"}[row["verdict"]]
        label = {"right": "in key", "wrong": "not in key", "skip": "borderline"}[row["verdict"]]
        quote = (f"<div class='quote'>&ldquo;{esc(row['evidence'])}&rdquo;</div>"
                 if row["evidence"] else "")
        items_html.append(
            f"<div class='item' data-verdict='{row['verdict']}'><span class='verdict {cls}'>{label}</span>"
            f"{esc(row['text'])}<div class='why'>{esc(row['why'])}</div>{quote}</div>"
        )
    if not items_html:
        items_html.append("<p class='none'>No open items reported.</p>")
    search_text = " ".join(
        [doc_id, info.get("label", "")]
        + [t["term"] for t in info.get("topics", [])]
        + [r["text"] for r in report_rows]
    ).lower()
    return (
        f"<article class='doc' data-search='{esc(search_text)}'><header><h3>{esc(doc_id)}</h3>"
        f"<span class='label-tag'>{esc(info.get('label', ''))}</span></header>"
        f"<div class='topics'>{topics}</div>{''.join(items_html)}</article>"
    )


def build_page(insights, key_rows, label_rows, answers=()):
    documents = insights["documents"]
    threshold = insights.get("overlap_threshold_pct", 25.0)
    answers_html = render_answers(list(answers))
    agent_card = ""
    if answers:
        agent_card = (
            "<div class=\"card\" data-target=\"agent\" tabindex=\"0\"><div class=\"label\">Agent questions</div>"
            f"<div class=\"value\">{len(answers)}</div>"
            "<div class=\"sub\">answers shown in Ask the agent</div></div>"
        )

    scored = score_open_items(documents, key_rows)
    correct, total_labelled = score_classification(documents, label_rows)
    ordered_overlap, overlap_found, overlap_expected = score_overlap(
        insights["overlap"], label_rows, threshold)
    expected_pairs = {tuple(sorted((r["doc_id"], r["duplicate_of"])))
                      for r in label_rows if r.get("duplicate_of")}

    original_key = [r for r in key_rows if not r.get("added")]
    original = score_open_items(documents, original_key)
    revision_html = ""
    if len(original_key) != len(key_rows):
        added_count = len(key_rows) - len(original_key)
        revision_html = (
            "<div class='note' style='background:#e0e7ff;color:#1e3a8a'>"
            "The answer key was revised on 28 December 2026. Precision with the original key was "
            f"{pct(original['precision'])} and recall was {pct(original['recall'])}. "
            f"The revised key adds {added_count} items from doc_15, found after reviewing the output. "
            "The scores above use the revised key.</div>"
        )

    cards = f"""
    <div class="cards">
      <div class="card" data-target="classification" tabindex="0"><div class="label">Classification accuracy</div>
        <div class="value">{pct(correct / total_labelled if total_labelled else 0)}</div>
        <div class="sub">{correct} of {total_labelled} documents</div></div>
      <div class="card" data-target="documents" tabindex="0"><div class="label">Open-item precision</div>
        <div class="value">{pct(scored['precision'])}</div>
        <div class="sub">{scored['right']} of {scored['right'] + scored['wrong']} reported items in the key</div></div>
      <div class="card" data-target="documents" tabindex="0"><div class="label">Open-item recall</div>
        <div class="value">{pct(scored['recall'])}</div>
        <div class="sub">{scored['found']} of {scored['expected']} key items found</div></div>
      <div class="card" data-target="overlap" tabindex="0"><div class="label">Overlap pairs found</div>
        <div class="value">{overlap_found} / {overlap_expected}</div>
        <div class="sub">planted duplicate pairs above {threshold:.0f}%</div></div>
      {agent_card}
    </div>"""

    missed = ""
    if scored["missed"]:
        items = "".join(f"<li><strong>{esc(k['doc_id'])}</strong>: {esc(k['item'])}</li>"
                        for k in scored["missed"])
        missed = f"<h2>Missed by the agent</h2><ul class='missed'>{items}</ul>"

    docs_html = "".join(
        render_document(doc_id, documents[doc_id], scored["reports"].get(doc_id, []))
        for doc_id in sorted(documents))

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Document agent: results</title>
<style>{CSS}</style></head>
<body><main>
<header class="hero">
  <h1>Document agent: results</h1>
  <p>Classifies company documents, finds overlaps, and lists open items. Gemini API, run on {len(documents)} synthetic documents.</p>
</header>
{cards}
<div class="note">{esc(SCOPE_NOTE)}</div>
{revision_html}

<h2 id="classification">Classification</h2>
{render_classification(documents, label_rows)}

<h2 id="overlap">Overlap between documents</h2>
{render_overlap(ordered_overlap, expected_pairs, threshold)}

{missed}

{answers_html}

<h2 id="documents">Documents</h2>
<div class="filters">
  <button class="pill active" data-filter="all">All items</button>
  <button class="pill" data-filter="right">In key</button>
  <button class="pill" data-filter="wrong">Not in key</button>
  <button class="pill" data-filter="skip">Borderline</button>
  <input id="search" type="search" placeholder="Search documents or items" aria-label="Search">
</div>
<p class="none" id="count"></p>
<div class="docs">{docs_html}</div>

<footer>Scores are computed by scripts/build_report.py from the saved results and the answer key. No API calls are made to build this page.</footer>
</main><script>{JS}</script></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--insights", default=ROOT / "data/processed/insights.json", type=Path)
    parser.add_argument("--key", default=ROOT / "data/open_items_answer_key.csv", type=Path)
    parser.add_argument("--labels", default=ROOT / "data/labels.csv", type=Path)
    parser.add_argument("--out", default=ROOT / "docs/index.html", type=Path)
    parser.add_argument("--answers", default=ROOT / "data/processed/agent_answers.json", type=Path)
    args = parser.parse_args()

    insights = json.loads(args.insights.read_text(encoding="utf-8"))
    key_rows = read_csv(args.key)
    label_rows = read_csv(args.labels)
    answers = json.loads(args.answers.read_text(encoding="utf-8")) if args.answers.exists() else []

    page = build_page(insights, key_rows, label_rows, answers)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8")

    scored = score_open_items(insights["documents"], key_rows)
    print(f"Open items: precision {pct(scored['precision'])}, recall {pct(scored['recall'])}")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
