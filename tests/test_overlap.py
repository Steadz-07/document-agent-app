from src.overlap.compare import (
    compare_documents,
    longest_shared_run,
    shared_percentage,
    shingles,
    tokenize,
)


def test_identical_documents_share_everything():
    text = "The supplier must deliver goods on time to the plant in Matosinhos."
    rows = compare_documents({"a": text, "b": text})
    assert rows[0]["shared_pct"] == 100.0
    assert rows[0]["longest_shared_run_words"] == len(tokenize(text))


def test_unrelated_documents_share_nothing():
    rows = compare_documents({
        "menu": "Monday vegetable soup and grilled hake with boiled potatoes every week.",
        "policy": "Remote workers need a VPN and must agree hours with their manager first.",
    })
    assert rows[0]["shared_pct"] == 0.0


def test_shared_paragraph_is_detected():
    background = (
        "The plant automation programme aims to reduce manual handling on lines 1 to 4 "
        "and to connect machine data to the central data platform."
    )
    a = f"Status report. {background} Budget is on track this quarter."
    b = f"Another report. {background} Sensors arrived late in the spring."
    rows = compare_documents({"q3": a, "q4": b})
    assert rows[0]["shared_pct"] > 50
    assert rows[0]["longest_shared_run_words"] >= len(tokenize(background))


def test_shingles_are_consecutive_words():
    tokens = tokenize("one two three four five six")
    assert shingles(tokens, size=5) == {
        ("one", "two", "three", "four", "five"),
        ("two", "three", "four", "five", "six"),
    }


def test_shared_percentage_uses_smaller_document():
    small = {("a", "b", "c", "d", "e")}
    large = small | {("x", "y", "z", "w", "v"), ("p", "q", "r", "s", "t")}
    assert shared_percentage(small, large) == 100.0


def test_longest_shared_run_counts_words():
    a = tokenize("alpha beta gamma delta epsilon zeta")
    b = tokenize("omega gamma delta epsilon theta")
    assert longest_shared_run(a, b) == 3
