"""Route B tests: the OpenAI-compatible wiring, against a fake client.

These prove the shapes are right. They cannot prove a given local model calls
tools well — only running it can, which is why local.py says so at the top.
"""

import json

import pytest

from litagent.extract import RECORD_TOOL
from litagent.local import as_openai_tool, extract_record, run_agent
from litagent.tests.fakes import FakePubMed

PAPER = {
    "pmid": "TOY001",
    "title": "Rhinovirus in bronchoalveolar lavage",
    "abstract": "HRV was detected in 12 of 40 samples by RT-qPCR.",
}

RECORD = {
    "viruses": ["rhinovirus"],
    "hosts": ["human"],
    "sample_types": ["bronchoalveolar lavage"],
    "methods": ["PCR or RT-qPCR"],
    "evidence": "HRV was detected in 12 of 40 samples by RT-qPCR.",
}


class Function:
    def __init__(self, name, arguments):
        self.name = name
        self.arguments = arguments  # a JSON string, as the real API returns


class ToolCall:
    def __init__(self, name, arguments, id="call_1"):
        self.id = id
        self.type = "function"
        self.function = Function(name, arguments)


class Message:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls


class Completion:
    def __init__(self, message):
        self.choices = [type("Choice", (), {"message": message, "finish_reason": "stop"})()]


class FakeCompletions:
    def __init__(self, replies):
        self._replies = list(replies)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return Completion(self._replies.pop(0))


class FakeOpenAI:
    def __init__(self, replies):
        self.chat = type("Chat", (), {"completions": FakeCompletions(replies)})()


def quiet(*args, **kwargs):
    pass


def test_the_tool_definition_is_converted_to_the_function_shape():
    converted = as_openai_tool(RECORD_TOOL)
    assert converted["type"] == "function"
    assert converted["function"]["name"] == "record_paper"
    assert converted["function"]["parameters"] == RECORD_TOOL["input_schema"]
    assert "input_schema" not in converted["function"]


def test_a_record_is_built_from_the_json_string_arguments():
    client = FakeOpenAI([Message(tool_calls=[ToolCall("record_paper", json.dumps(RECORD))])])
    record = extract_record(client, PAPER)
    assert record["pmid"] == "TOY001"
    assert record["viruses"] == ["rhinovirus"]
    assert record["problems"] == []


def test_the_local_call_also_forces_the_tool():
    client = FakeOpenAI([Message(tool_calls=[ToolCall("record_paper", json.dumps(RECORD))])])
    extract_record(client, PAPER)
    sent = client.chat.completions.calls[0]
    assert sent["tool_choice"] == {"type": "function", "function": {"name": "record_paper"}}


def test_malformed_json_from_a_small_model_is_a_clear_error():
    client = FakeOpenAI([Message(tool_calls=[ToolCall("record_paper", '{"viruses": ["rhino')])])
    with pytest.raises(RuntimeError, match="not valid JSON"):
        extract_record(client, PAPER)


def test_a_text_only_reply_is_an_error_here_too():
    client = FakeOpenAI([Message(content="I think it is rhinovirus.")])
    with pytest.raises(RuntimeError, match="did not call record_paper"):
        extract_record(client, PAPER)


def test_the_loop_runs_a_tool_then_returns_the_answer():
    papers = [{"pmid": "TOY001", "title": "Rhinovirus in BAL", "year": "2026",
               "abstract": "HRV was detected."}]
    client = FakeOpenAI([
        Message(tool_calls=[ToolCall("search_pubmed", '{"query": "rhinovirus"}', id="call_7")]),
        Message(content="Rhinovirus was found [TOY001]."),
    ])
    answer, messages = run_agent(client, "Which viruses?", FakePubMed(papers), log=quiet)
    assert answer == "Rhinovirus was found [TOY001]."
    # system, user, assistant(tool_calls), tool
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "tool"]
    assert messages[-1]["tool_call_id"] == "call_7"


def test_a_failing_tool_is_reported_into_the_tool_message():
    class Broken(FakePubMed):
        def search(self, term, retmax=5):
            raise ConnectionError("NCBI timed out")

    client = FakeOpenAI([
        Message(tool_calls=[ToolCall("search_pubmed", '{"query": "x"}')]),
        Message(content="The search failed."),
    ])
    _, messages = run_agent(client, "q", Broken([]), log=quiet)
    assert "Tool error: NCBI timed out" in messages[-1]["content"]


def test_a_model_that_never_stops_is_cut_off():
    client = FakeOpenAI([
        Message(tool_calls=[ToolCall("search_pubmed", '{"query": "x"}', id=f"c{i}")])
        for i in range(2)
    ])
    answer, _ = run_agent(client, "q", FakePubMed([]), max_turns=2, log=quiet)
    assert answer == "Stopped after 2 turns without a final answer."
