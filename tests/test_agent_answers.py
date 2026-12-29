from src.agent.answers import load_answers, save_answer


def test_answer_is_saved_with_its_details(tmp_path):
    path = tmp_path / "answers.json"
    saved = save_answer(path, "Which documents are invoices?", "doc_05 and doc_12.",
                        model="fake", tool_calls=1, today=None)
    assert saved is True
    stored = load_answers(path)
    assert stored[0]["question"] == "Which documents are invoices?"
    assert stored[0]["answer"] == "doc_05 and doc_12."
    assert stored[0]["tool_calls"] == 1


def test_asking_the_same_question_again_replaces_the_answer(tmp_path):
    path = tmp_path / "answers.json"
    save_answer(path, "Which documents are invoices?", "old answer", model="fake", tool_calls=1)
    save_answer(path, "Which documents are invoices?", "new answer", model="fake", tool_calls=1)
    stored = load_answers(path)
    assert len(stored) == 1
    assert stored[0]["answer"] == "new answer"


def test_empty_answer_is_not_saved(tmp_path):
    path = tmp_path / "answers.json"
    assert save_answer(path, "A question", None, model="fake", tool_calls=0) is False
    assert load_answers(path) == []


def test_missing_file_loads_as_empty_list(tmp_path):
    assert load_answers(tmp_path / "nothing_here.json") == []
