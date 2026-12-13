# Computational skills

**The reader's question: how do I build and run the thing that answers the question?**

Pipelines, HPC, reproducibility, small applications, and working with AI tools. None of it is virus-specific, but all of it is what the virus work actually runs on, and the examples here use viral data so the practice is not abstract.

## Recipes

Nothing standalone yet.

Planned:

- Running an nf-core pipeline against a quarterly HPC allocation without wasting it
- Making a pipeline reproducible enough that a reviewer could rerun it
- Wrapping an analysis in a small app so non-specialists can use it
- Benchmarking a workflow against a commercial platform before you commit to it

## Series

| Series | What it builds | Episodes | Tags |
| --- | --- | --- | --- |
| [Building an LLM agent for the literature](series/llm-literature-agent/) | A small agent that searches PubMed and extracts structured data from abstracts, built in four steps, with three ways to run it: no model at all, a local model, or a hosted one | 4 | `ai`, `python`, `literature` |

## Adding one

See [CONTRIBUTING.md](../../CONTRIBUTING.md) and start from [`templates/recipe.md`](../../templates/recipe.md). A series goes in `series/<slug>/` with one folder per episode.

---

← Back to the [cookbook index](../../README.md)
