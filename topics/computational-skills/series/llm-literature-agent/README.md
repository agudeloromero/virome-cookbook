# Building an LLM agent for the literature

Four episodes that build one small agent: it searches PubMed, reads abstracts, and turns them into records you can query across papers. The point is not the agent. The point is that by the end you know what an agent *is* — a loop with tools — and you can judge whether one is worth using for a given job.

**Requirements:** Python 3.10+ and `pytest` throughout. Individual episodes add `anthropic` and an API key, or `openai` and a local model; episode 2 can be done with neither.
**Time:** about 2 hours for all four

Work from this directory:

```bash
cd topics/computational-skills/series/llm-literature-agent
python3 -m pytest litagent/tests -q     # 58 tests, under a second, no key or network needed
```

## Episodes

| # | Episode | What it covers |
| --- | --- | --- |
| 1 | [The tool comes first](01-pubmed-tool/) | A tested PubMed client over the NCBI E-utilities, with no AI in it at all: rate limits, structured abstracts, and why parsing belongs in its own function |
| 2 | [Make the model return data, not prose](02-structured-extraction/) | Describing your answer as a tool schema and forcing the call, so you get checkable JSON. Three routes with their pros and cons: rule-based with no model, a local model, or a hosted one |
| 3 | [The loop is the whole thing](03-the-agent-loop/) | The twenty lines that make an agent, the wiring between a tool request and its result, and what to do when a tool fails or the model will not stop. Which models exist, from which companies, and what should decide your choice |
| 4 | [Score it, or you are guessing](04-scoring/) | A gold set, precision and recall per field, the synonym problem, and why a dictionary baseline scoring 1.00 is a warning rather than a result |

Take them in order. Episode 1 builds the tool the agent uses in episode 3, and episode 4 scores the output of episode 2.

## The code

```
litagent/
├── pubmed.py     episode 1: the PubMed client
├── extract.py    episode 2: structured extraction against a hosted model
├── baseline.py   episode 2: the same records from a dictionary, no model at all
├── local.py      episodes 2 and 3 against a local, OpenAI-compatible model
├── agent.py      episode 3: the agent loop
├── evaluate.py   episode 4: precision and recall
├── data/         toy abstracts, answer key, synonyms, virus names
└── tests/        58 tests; no API key, model or network required
```

The package sits here, at the series root, because all four episodes share it. The tests use fakes from `litagent/tests/fakes.py`, which is the most reusable thing in the series: it lets you test an agent's wiring without paying for a model call.

## What has and has not been run

Every test result and offline command shown in these episodes is real output from a run. Four steps need something this repository does not have — network access to NCBI, an API key, or a local model — and those say so in place of their output, with a note on what to paste back when you run them. They are: episode 1 step 3, episode 2 steps 5 and 6, episode 3 steps 3 and 5, and episode 4 step 4.

---

← Back to [computational skills](../../README.md) · [cookbook index](../../../../README.md)
