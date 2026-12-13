# virome-cookbook

Short, practical recipes for working with viruses — in the wet lab, in the genome, and in the communities they belong to.

## What this is

A growing collection of notes on the things that trip people up when working with viruses: output formats that mean something other than what they appear to, steps the official documentation leaves ambiguous, and conventions you only learn by getting them wrong. Mostly sequence data, because that is where most of the traps are, but not only: a virus is a biological object before it is a FASTA file, and some recipes are about the biology.

Viruses do not live alone, so the microbiome appears throughout rather than in a corner of its own. Recipes where the bacterial side is part of the question are tagged **microbiome**, whichever topic they sit in.

Each recipe is self-contained and follows the same shape: the problem, the answer, the commands, real output, and a way to check you got it right. Written with students and newcomers in mind, though the fiddly details are there for everyone.

Maintained by [Patricia Agudelo-Romero](https://github.com/agudeloromero).

## Topics

| Topic | What it covers | Recipes |
| --- | --- | --- |
| [Virus biology](topics/virus-biology/) | Taxonomy and naming, genome organisation, replication, host range — the concepts, with no pipeline in sight | 0 |
| [Virus genomics](topics/virus-genomics/) | Assembly, completeness, taxonomy assignment, annotation, phage identification, alignment output | 1 |
| [Viromes and microbiomes](topics/viromes-and-microbiomes/) | Community-level work, where viruses and bacteria are studied together | 0 |
| [Statistics for virome data](topics/statistics/) | Compositionality, rarefaction, differential abundance, and what you can conclude from a sparse matrix and few samples | 0 |
| [Data, metadata and submission](topics/data-and-submission/) | What each archive wants, metadata that survives, and what gets a submission rejected | 0 |
| [Computational skills](topics/computational-skills/) | Pipelines, HPC, reproducibility, apps, and working with AI tools | 1 series |

## All recipes

| Recipe | Topic | Tags | Time |
| --- | --- | --- | --- |
| [Reading blastx coordinates: nucleotides or amino acids?](topics/virus-genomics/recipes/reading-blastx-coordinates/) | Virus genomics | `blast`, `annotation` | 20 min |

### Series

A series is several recipes meant to be worked through in order.

| Series | Episodes | Topic | Tags |
| --- | --- | --- | --- |
| [Building an LLM agent for the literature](topics/computational-skills/series/llm-literature-agent/) | 4 | Computational skills | `ai`, `python`, `literature` |

Planned: assembly of viral contigs, completeness and contamination checks, taxonomy assignment, annotating hypothetical proteins, host prediction for phages, prophage induction, pipeline gotchas.

## How to use it

Read any recipe straight from this page, or clone the repo to run the examples:

```bash
git clone https://github.com/agudeloromero/virome-cookbook.git
cd virome-cookbook
```

Each recipe states its own requirements and time estimate at the top. Code lives next to the recipe that uses it, so you can run it directly instead of copying it out of the Markdown.

## Layout

```
virome-cookbook/
├── README.md                     this index
├── CONTRIBUTING.md               how to add a recipe
├── templates/recipe.md           the shape every recipe follows
├── shared/                       data or images used by more than one recipe
└── topics/
    └── <topic>/
        ├── README.md             what the topic covers, and its recipes
        ├── recipes/
        │   └── <recipe-slug>/
        │       ├── README.md     the recipe itself
        │       ├── scripts/      code for this recipe only
        │       └── data/         toy data for this recipe only
        └── series/
            └── <series-slug>/
                ├── README.md     the series landing page
                ├── 01-<slug>/    one folder per episode
                └── <package>/    code shared by the episodes
```

One recipe per folder, so adding, moving or removing an exercise is a single operation and a reader only needs what is in that folder. Standalone recipes are not numbered; episodes within a series are, because their order is meaningful.

## Conventions

So that recipes stay consistent as the collection grows:

- One recipe per folder under `topics/<topic>/recipes/`, named in lowercase with hyphens, with the recipe itself in `README.md`.
- Open with a one-line statement of the problem, then the answer, then the detail. Readers in a hurry should get what they need from the first screen.
- Show real output, not invented output. If a command appears in a recipe, it has been run. If it cannot be run — it needs a key, a licence or hardware you do not have — say so where the output would be.
- State the tool versions used. Output formats change between releases.
- Where the official documentation is silent or ambiguous, say so, and give the reader a way to verify the answer themselves.
- Put anything longer than a few lines of code in the recipe's own `scripts/` and link to it.
- Start from [`templates/recipe.md`](templates/recipe.md) rather than copying an older recipe.

## License

Code is released under the [MIT License](LICENSE).
The recipes themselves are licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — reuse them freely with attribution.
