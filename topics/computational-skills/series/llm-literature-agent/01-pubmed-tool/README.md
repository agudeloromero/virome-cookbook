# Building an LLM agent, episode 1: the tool comes first

**The problem.** Everyone starts an agent by prompting the model. That is the wrong end. An agent is only as good as the functions you hand it, so the first episode has no AI in it at all: we build a PubMed client that works, and test it.

**Requirements:** Python 3.10+, `pytest`. No API key, no internet for the tests.
**Time:** about 30 minutes

---

## Contents

1. [The answer](#the-answer)
2. [Why it matters](#why-it-matters)
3. [Documentation](#documentation)
4. [What the two E-utilities give you](#what-the-two-e-utilities-give-you)
5. [Exercise](#exercise)
6. [Questions](#questions)
7. [Cheat sheet](#cheat-sheet)
8. [References](#references)

---

## The answer

A tool for an agent is an ordinary function with three properties:

| Property | Why the agent needs it |
| --- | --- |
| Deterministic given its arguments | You cannot debug a model's reasoning and a flaky tool at the same time |
| Returns text the model can read | Not objects, not a DataFrame: a short string with the fields that matter |
| Fails loudly, in words | "NCBI timed out" is information the model can act on; a silent empty list is not |

`litagent/pubmed.py` wraps two NCBI E-utilities: `esearch` (query → PMIDs) and `efetch` (PMIDs → title, journal, year, abstract).

---

## Why it matters

Two mistakes cost the most time later:

- **Parsing mixed in with fetching.** If the XML parsing lives inside the function that calls the network, you can only test it with the network. `parse_efetch_xml()` is a separate, pure function, so the tests run offline in milliseconds.
- **Losing the structure of an abstract.** PubMed abstracts are often structured: BACKGROUND, METHODS, RESULTS. If you concatenate the sections without their labels, the model loses the distinction between what the authors *did* and what they *found*. We keep the labels.

---

## Documentation

| Resource | What to read |
| --- | --- |
| [A General Introduction to the E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25497/) | The usage policy: no more than three requests per second without an API key, and run large jobs outside US business hours |
| [The E-utilities In-Depth: Parameters, Syntax and More](https://www.ncbi.nlm.nih.gov/books/NBK25499/) | Every parameter of `esearch` and `efetch`, including `retmax`, `retmode` and `api_key` |
| [The 9 E-utilities and Associated Parameters](https://dataguide.nlm.nih.gov/eutilities/utilities.html) | Plain-language version of the same, from NLM's own data guide |

> [!NOTE]
> An API key is free from your NCBI account and raises the limit from 3 to 10 requests per second. `pubmed.py` reads it from `NCBI_API_KEY` and adjusts its own sleep accordingly. Set `NCBI_EMAIL` too: NCBI asks that requests identify their sender.

---

## What the two E-utilities give you

```bash
# esearch: a query becomes a list of PMIDs
"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=rhinovirus[tiab]&retmax=3&retmode=json"

# efetch: PMIDs become records
"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=38932194&rettype=abstract&retmode=xml"
```

Field tags (`[tiab]` title/abstract, `[au]` author, `[dp]` date of publication) are worth learning, because the agent in episode 3 will write these queries itself and the tags are what make its searches precise.

---

## Exercise

> [!NOTE]
> Every command below is run from the series directory:
> `cd topics/computational-skills/series/llm-literature-agent`

### Step 1. Run the tests

```bash
python3 -m pytest litagent/tests/test_pubmed.py -q
```

Output:

```
......                                                                   [100%]
6 passed in 0.02s
```

The six tests cover a structured abstract, a record with no abstract at all, a `MedlineDate` of `2019 Jan-Feb` where a plain year is expected, and italics inside a title.

### Step 2. Parse a saved response, with no network

```bash
python3 -c "
from litagent.tests.test_pubmed import XML
from litagent.pubmed import parse_efetch_xml
for p in parse_efetch_xml(XML):
    print(f\"{p['pmid']:>9}  {p['year']:4}  {len(p['abstract']):>5} chars  {p['title'][:46]}\")
"
```

Output:

```
 38932194  2024     80 chars  Exploring the complexity of the respiratory vi
 11111111  2019      0 chars  A title with italics in it
```

Note the second record: no abstract, and the year recovered from `MedlineDate`. Both are the cases that break a naive parser.

### Step 3. Now go to NCBI

```bash
export NCBI_EMAIL="you@example.org"
python3 -m litagent.pubmed "rhinovirus[tiab] AND bronchoalveolar lavage[tiab]" --retmax 5 --out papers.jsonl
```

Paste your own output here when you run it, and keep the `papers.jsonl` it writes: episodes 2 and 4 use it.

### Step 4. Break it on purpose

Ask for a PMID that does not exist, and one that does:

```bash
python3 -c "
from litagent.pubmed import fetch
print(len(fetch(['38932194', '999999999'])))
"
```

Decide what you want this to do. Right now it returns only the record that exists, silently. For an agent, silence is the wrong default — episode 3 comes back to this.

---

## Questions

**Q1.** Why is `parse_efetch_xml()` a separate function rather than part of `fetch()`?

<details>
<summary>Answer</summary>

So the parsing can be tested without the network. Every test in `test_pubmed.py` runs against a string constant, which is why the suite takes 0.02 s and works on a plane.

</details>

**Q2.** Your script makes 8 requests in a loop and NCBI starts returning errors. What is the first thing to check?

<details>
<summary>Answer</summary>

The rate. Without an API key you may post no more than three requests per second from one IP address, and exceeding it returns an error rather than data. `pubmed.py` sleeps 0.34 s per request without a key and 0.11 s with one.

</details>

**Q3.** Why keep the `BACKGROUND:` and `METHODS:` labels in the abstract text?

<details>
<summary>Answer</summary>

Because the model reads this text. Without the labels it cannot tell a method from a result, which matters in episode 2 when you ask it which viruses were *detected* as opposed to merely *discussed*.

</details>

---

## Cheat sheet

| Want | Call | Note |
| --- | --- | --- |
| Query → PMIDs | `search(term, retmax)` | `sort=relevance`, returns a list of strings |
| PMIDs → records | `fetch(pmids)` | One request for all PMIDs, not one each |
| XML → records | `parse_efetch_xml(text)` | Pure function, no network |
| Raise your rate limit | `export NCBI_API_KEY=...` | 3 → 10 requests per second |

---

## References

- Sayers E. [A General Introduction to the E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25497/). Entrez Programming Utilities Help. Bethesda (MD): National Center for Biotechnology Information; 2010–.
- NLM Data Guide. [The 9 E-utilities and Associated Parameters](https://dataguide.nlm.nih.gov/eutilities/utilities.html).

---

Next: [Episode 2 — making a model return data, not prose](../02-structured-extraction/README.md)

← Back to the [series](../README.md) · [computational skills](../../../README.md)
