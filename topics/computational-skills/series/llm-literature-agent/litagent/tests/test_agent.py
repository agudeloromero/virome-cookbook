"""Episode 3 tests: the agent loop, its tool wiring and its stopping rules."""

from litagent.agent import TOOLS, run_agent, run_tool
from litagent.tests.fakes import Block, FakeClient, FakePubMed, Response

PAPERS = [
    {
        "pmid": "TOY001",
        "title": "Rhinovirus in bronchoalveolar lavage",
        "year": "2026",
        "abstract": "HRV was detected in 12 of 40 samples.",
    },
    {
        "pmid": "TOY002",
        "title": "Shotgun metagenomics of nasal swabs",
        "year": "2026",
        "abstract": "Influenza A virus was the most common finding.",
    },
]


def quiet(*args, **kwargs):
    """Swallow the loop's progress lines during tests."""


def test_search_tool_returns_one_line_per_paper():
    out = run_tool("search_pubmed", {"query": "rhinovirus"}, FakePubMed(PAPERS))
    assert out.splitlines() == [
        "PMID TOY001 (2026): Rhinovirus in bronchoalveolar lavage",
        "PMID TOY002 (2026): Shotgun metagenomics of nasal swabs",
    ]


def test_abstract_tool_returns_the_abstracts():
    out = run_tool("get_abstracts", {"pmids": ["TOY002"]}, FakePubMed(PAPERS))
    assert "Influenza A virus" in out
    assert "TOY001" not in out


def test_an_empty_search_says_so_rather_than_returning_nothing():
    assert run_tool("search_pubmed", {"query": "x"}, FakePubMed([])) == "No results."


def test_an_unknown_tool_name_is_reported_back_to_the_model():
    assert "Unknown tool" in run_tool("do_magic", {}, FakePubMed(PAPERS))


def test_max_results_is_passed_through():
    pubmed = FakePubMed(PAPERS)
    run_tool("search_pubmed", {"query": "rhinovirus", "max_results": 1}, pubmed)
    assert pubmed.searched == [("rhinovirus", 1)]


def test_the_loop_runs_a_tool_then_returns_the_text_answer():
    client = FakeClient([
        Response(
            [Block("tool_use", name="search_pubmed", input={"query": "rhinovirus"}, id="t1")],
            "tool_use",
        ),
        Response([Block("text", text="Rhinovirus was found [TOY001].")], "end_turn"),
    ])
    answer, messages = run_agent(client, "Which viruses?", FakePubMed(PAPERS), log=quiet)
    assert answer == "Rhinovirus was found [TOY001]."
    # user question, assistant tool_use, user tool_result, assistant text
    assert len(messages) == 4


def test_the_tool_result_carries_the_matching_id():
    client = FakeClient([
        Response(
            [Block("tool_use", name="search_pubmed", input={"query": "x"}, id="toolu_42")],
            "tool_use",
        ),
        Response([Block("text", text="Done.")], "end_turn"),
    ])
    _, messages = run_agent(client, "q", FakePubMed(PAPERS), log=quiet)
    result = messages[2]["content"][0]
    assert result["type"] == "tool_result"
    assert result["tool_use_id"] == "toolu_42"
    assert result["is_error"] is False


def test_a_tool_that_raises_comes_back_as_an_error_result_not_a_crash():
    class Broken(FakePubMed):
        def search(self, term, retmax=5):
            raise ConnectionError("NCBI timed out")

    client = FakeClient([
        Response(
            [Block("tool_use", name="search_pubmed", input={"query": "x"}, id="t1")],
            "tool_use",
        ),
        Response([Block("text", text="The search failed, so I cannot answer.")], "end_turn"),
    ])
    answer, messages = run_agent(client, "q", Broken(PAPERS), log=quiet)
    result = messages[2]["content"][0]
    assert result["is_error"] is True
    assert "NCBI timed out" in result["content"]
    assert "cannot answer" in answer


def test_a_model_that_never_stops_is_cut_off_at_max_turns():
    endless = [
        Response(
            [Block("tool_use", name="search_pubmed", input={"query": "x"}, id=f"t{i}")],
            "tool_use",
        )
        for i in range(3)
    ]
    answer, _ = run_agent(
        FakeClient(endless), "q", FakePubMed(PAPERS), max_turns=3, log=quiet
    )
    assert answer == "Stopped after 3 turns without a final answer."


def test_two_tools_in_one_turn_both_run():
    client = FakeClient([
        Response(
            [
                Block("tool_use", name="search_pubmed", input={"query": "x"}, id="t1"),
                Block("tool_use", name="get_abstracts", input={"pmids": ["TOY001"]}, id="t2"),
            ],
            "tool_use",
        ),
        Response([Block("text", text="Both done.")], "end_turn"),
    ])
    _, messages = run_agent(client, "q", FakePubMed(PAPERS), log=quiet)
    assert [r["tool_use_id"] for r in messages[2]["content"]] == ["t1", "t2"]


def test_the_tools_are_described_to_the_model():
    assert {t["name"] for t in TOOLS} == {"search_pubmed", "get_abstracts"}
    assert TOOLS[1]["input_schema"]["properties"]["pmids"]["maxItems"] == 5
