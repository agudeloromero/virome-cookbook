#!/usr/bin/env python3
"""Episode 1: search PubMed and fetch abstracts with NCBI E-utilities.

No AI here. This is the tool the agent will use in Episode 3, so it has to
work on its own first.

Usage (run from the scripts/ folder):
    python3 -m litagent.pubmed "rhinovirus[tiab] AND bronchoalveolar lavage[tiab]" --retmax 5 --out papers.jsonl

Optional environment variables:
    NCBI_EMAIL    your email, sent with each request as NCBI asks
    NCBI_API_KEY  raises the limit from 3 to 10 requests per second
"""

import argparse
import json
import os
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TOOL = "virus-genomics-cookbook"


def _get(endpoint: str, params: dict) -> str:
    """Call one E-utility and return the response body as text."""
    params = dict(params, tool=TOOL)
    if os.environ.get("NCBI_EMAIL"):
        params["email"] = os.environ["NCBI_EMAIL"]
    key = os.environ.get("NCBI_API_KEY")
    if key:
        params["api_key"] = key
    url = EUTILS + endpoint + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as response:
        text = response.read().decode("utf-8")
    # NCBI allows 3 requests per second without a key, 10 with one.
    time.sleep(0.11 if key else 0.34)
    return text


def search(term: str, retmax: int = 5) -> list[str]:
    """Return up to `retmax` PMIDs for a PubMed query, most relevant first."""
    body = _get("esearch.fcgi", {
        "db": "pubmed", "term": term, "retmax": retmax,
        "retmode": "json", "sort": "relevance",
    })
    return json.loads(body)["esearchresult"]["idlist"]


def parse_efetch_xml(xml_text: str) -> list[dict]:
    """Turn PubMed efetch XML into a list of paper dicts.

    Kept separate from fetch() so it can be tested without the internet.
    Structured abstracts (BACKGROUND, METHODS, ...) are joined with their labels.
    """
    root = ET.fromstring(xml_text)
    papers = []
    for article in root.iter("PubmedArticle"):
        citation = article.find("MedlineCitation")
        art = citation.find("Article")
        parts = []
        for node in art.findall("Abstract/AbstractText"):
            text = "".join(node.itertext()).strip()
            label = node.get("Label")
            parts.append(f"{label}: {text}" if label else text)
        date = art.find("Journal/JournalIssue/PubDate")
        year = ""
        if date is not None:
            year = date.findtext("Year") or (date.findtext("MedlineDate") or "")[:4]
        papers.append({
            "pmid": citation.findtext("PMID"),
            "title": "".join(art.find("ArticleTitle").itertext()).strip(),
            "journal": art.findtext("Journal/Title", default=""),
            "year": year,
            "abstract": " ".join(parts),
        })
    return papers


def fetch(pmids: list[str]) -> list[dict]:
    """Fetch title, journal, year and abstract for a list of PMIDs."""
    if not pmids:
        return []
    body = _get("efetch.fcgi", {
        "db": "pubmed", "id": ",".join(pmids),
        "rettype": "abstract", "retmode": "xml",
    })
    return parse_efetch_xml(body)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("term", help="PubMed query")
    parser.add_argument("--retmax", type=int, default=5)
    parser.add_argument("--out", help="write papers as JSON Lines to this file")
    args = parser.parse_args()

    papers = fetch(search(args.term, args.retmax))
    for p in papers:
        print(f"{p['pmid']:>9}  {p['year']:4}  {len(p['abstract']):>5} chars  {p['title'][:70]}")
    if args.out:
        with open(args.out, "w") as fh:
            for p in papers:
                fh.write(json.dumps(p) + "\n")
        print(f"wrote {len(papers)} papers to {args.out}")


if __name__ == "__main__":
    main()
