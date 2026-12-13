"""Episode 1 tests: parsing efetch XML. No network needed."""

from litagent.pubmed import parse_efetch_xml

# Trimmed from a real efetch response: one structured abstract, one with none.
XML = """<?xml version="1.0"?>
<PubmedArticleSet>
  <PubmedArticle>
    <MedlineCitation>
      <PMID>38932194</PMID>
      <Article>
        <Journal>
          <Title>Viruses</Title>
          <JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue>
        </Journal>
        <ArticleTitle>Exploring the complexity of the respiratory virome</ArticleTitle>
        <Abstract>
          <AbstractText Label="BACKGROUND">Viruses shape the airway.</AbstractText>
          <AbstractText Label="METHODS">We reanalysed public metagenomes.</AbstractText>
        </Abstract>
      </Article>
    </MedlineCitation>
  </PubmedArticle>
  <PubmedArticle>
    <MedlineCitation>
      <PMID>11111111</PMID>
      <Article>
        <Journal>
          <Title>Journal of No Abstracts</Title>
          <JournalIssue><PubDate><MedlineDate>2019 Jan-Feb</MedlineDate></PubDate></JournalIssue>
        </Journal>
        <ArticleTitle>A title with <i>italics</i> in it</ArticleTitle>
      </Article>
    </MedlineCitation>
  </PubmedArticle>
</PubmedArticleSet>
"""


def test_two_papers_parsed():
    papers = parse_efetch_xml(XML)
    assert len(papers) == 2


def test_structured_abstract_keeps_its_labels():
    first = parse_efetch_xml(XML)[0]
    assert first["pmid"] == "38932194"
    assert first["year"] == "2024"
    assert first["journal"] == "Viruses"
    assert first["abstract"] == (
        "BACKGROUND: Viruses shape the airway. METHODS: We reanalysed public metagenomes."
    )


def test_missing_abstract_is_empty_not_an_error():
    second = parse_efetch_xml(XML)[1]
    assert second["abstract"] == ""


def test_year_falls_back_to_medline_date():
    assert parse_efetch_xml(XML)[1]["year"] == "2019"


def test_markup_inside_a_title_is_flattened():
    assert parse_efetch_xml(XML)[1]["title"] == "A title with italics in it"


def test_no_articles_gives_no_papers():
    assert parse_efetch_xml('<?xml version="1.0"?><PubmedArticleSet/>') == []
