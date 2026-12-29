from types import SimpleNamespace

from src.agent.loop import ask, run_tool
from tests.test_agent_tools import sample_results


class FakeModels:
    """Stands in for client.models: returns scripted responses, no API calls."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def generate_content(self, model, contents, config):
        self.requests.append(list(contents))
        return self.responses.pop(0)


class FakeClient:
    def __init__(self, responses):
        self.models = FakeModels(responses)


def text_response(text):
    part = SimpleNamespace(text=text, function_call=None)
    return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[part]))], text=text)


def call_response(name, args):
    part = SimpleNamespace(text=None, function_call=SimpleNamespace(name=name, args=args))
    return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[part]))], text=None)


def test_answer_without_tools_is_returned_as_text():
    client = FakeClient([text_response("No overlaps were asked about.")])
    result = ask(client, "hello", sample_results(), model="fake")
    assert result == {"answer": "No overlaps were asked about.", "tool_calls": 0}


def test_tool_result_is_sent_back_before_the_answer():
    client = FakeClient([
        call_response("get_overlaps", {"min_pct": 25}),
        text_response("doc_03 and doc_13 overlap by 82.4%."),
    ])
    result = ask(client, "Which documents overlap?", sample_results(), model="fake")
    assert result["answer"] == "doc_03 and doc_13 overlap by 82.4%."
    assert result["tool_calls"] == 1
    # The second request holds: the question, the model's tool request, and our tool reply.
    assert len(client.models.requests[1]) == 3


def test_tool_call_limit_stops_the_loop():
    client = FakeClient([call_response("list_documents", {})] * 3)
    result = ask(client, "loop forever", sample_results(), model="fake", max_calls=2)
    assert result["answer"] is None
    assert "limit" in result["error"]
    # Two calls ran; the third would have gone over the limit, so it was not run.
    assert result["tool_calls"] == 2


def test_instruction_states_the_threshold_from_the_results():
    from src.agent.loop import system_instruction
    text = system_instruction(sample_results())
    assert "at least 25% of their text" in text
    assert "below the threshold" in text


def test_unknown_tool_returns_an_error_message():
    assert "unknown tool" in run_tool(sample_results(), "delete_everything", {})["error"]


def test_bad_arguments_return_an_error_message():
    error = run_tool(sample_results(), "get_open_items", {"wrong_name": "doc_01"})["error"]
    assert "bad arguments" in error
