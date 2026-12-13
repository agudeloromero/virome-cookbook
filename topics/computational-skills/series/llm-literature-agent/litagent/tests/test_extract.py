"""Episode 2 tests: the structured-extraction call and its checks."""

import pytest

from litagent.extract import RECORD_TOOL, extract_record, validate
from litagent.tests.fakes import Block, FakeClient, Response

PAPER = {
    "pmid": "TOY001",
    "title": "Rhinovirus in bronchoalveolar lavage",
    "abstract": "HRV was detected in 12 of 40 samples by RT-qPCR. No RSV was detected.",
}


def record(**overrides):
    base = {
        "viruses": ["rhinovirus"],
        "hosts": ["human"],
        "sample_types": ["bronchoalveolar lavage"],
        "methods": ["PCR or RT-qPCR"],
        "evidence": "HRV was detected in 12 of 40 samples by RT-qPCR.",
    }
    base.update(overrides)
    return base


def test_a_good_record_has_no_problems():
    assert validate(record(), PAPER) == []


def test_a_string_where_a_list_belongs_is_caught():
    problems = validate(record(viruses="rhinovirus"), PAPER)
    assert problems == ["viruses is not a list"]


def test_a_method_outside_the_enum_is_caught():
    problems = validate(record(methods=["divination"]), PAPER)
    assert problems == ["unknown methods: ['divination']"]


def test_evidence_that_was_not_copied_exactly_is_caught():
    problems = validate(record(evidence="They found rhinovirus in most samples."), PAPER)
    assert problems == ["evidence is not copied exactly from the abstract"]


def test_the_tool_schema_requires_every_field():
    required = RECORD_TOOL["input_schema"]["required"]
    assert set(required) == {"viruses", "hosts", "sample_types", "methods", "evidence"}


def test_extract_record_returns_the_tool_input_with_the_pmid():
    client = FakeClient([
        Response(
            [Block("tool_use", name="record_paper", input=record(), id="toolu_01")],
            "tool_use",
        )
    ])
    out = extract_record(client, PAPER)
    assert out["pmid"] == "TOY001"
    assert out["viruses"] == ["rhinovirus"]
    assert out["problems"] == []


def test_the_call_forces_the_tool():
    client = FakeClient([
        Response([Block("tool_use", name="record_paper", input=record(), id="t")], "tool_use")
    ])
    extract_record(client, PAPER)
    sent = client.messages.calls[0]
    assert sent["tool_choice"] == {"type": "tool", "name": "record_paper"}
    assert sent["tools"][0]["name"] == "record_paper"


def test_a_text_only_answer_is_an_error_not_a_silent_empty_record():
    client = FakeClient([Response([Block("text", text="I cannot do that.")], "end_turn")])
    with pytest.raises(RuntimeError, match="did not call record_paper"):
        extract_record(client, PAPER)
