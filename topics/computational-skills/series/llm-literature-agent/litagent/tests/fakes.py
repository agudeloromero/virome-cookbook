"""Stand-ins for the Claude client and for PubMed, so the tests need no network.

The point of these is that you can test an agent's wiring without paying for a
model call or waiting on NCBI. Each fake returns the same shapes the real thing
returns, and nothing else.
"""


class Block:
    """One content block of a model response (a text block or a tool_use block)."""

    def __init__(self, type, text=None, name=None, input=None, id=None):
        self.type = type
        self.text = text
        self.name = name
        self.input = input
        self.id = id


class Response:
    def __init__(self, content, stop_reason):
        self.content = content
        self.stop_reason = stop_reason


class FakeMessages:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("the code asked for more responses than the fake has")
        return self._responses.pop(0)


class FakeClient:
    """Hands back the responses you give it, in order, and records the requests."""

    def __init__(self, responses):
        self.messages = FakeMessages(responses)


class FakePubMed:
    """Same two functions as litagent.pubmed, over a fixed list of papers."""

    def __init__(self, papers):
        self.papers = papers
        self.searched = []

    def search(self, term, retmax=5):
        self.searched.append((term, retmax))
        return [p["pmid"] for p in self.papers[:retmax]]

    def fetch(self, pmids):
        return [p for p in self.papers if p["pmid"] in set(pmids)]
