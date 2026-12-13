# Building an LLM agent, episode 2: make the model return data, not prose

**The problem.** Ask a model to "list the viruses in this abstract" and you get a sentence. Sentences have to be parsed, and the parsing breaks the first time the model writes "I found three viruses:" instead of a bare list. The fix is not a better prompt. It is to describe the answer as a tool and require the model to call it.

This episode can be done three ways — with no model at all, with a model on your own machine, or with a hosted one. The record schema and the validator are identical in all three, which is the point.

**Requirements:** Python 3.10+ and `pytest` for all routes. Route A: nothing more. Route B: [Ollama](https://ollama.com) and `openai`. Route C: `anthropic` and an `ANTHROPIC_API_KEY`.
**Time:** about 30 minutes, plus 20 if you set up a local model

---

## Contents

1. [The answer](#the-answer)
2. [Three ways to run this episode](#three-ways-to-run-this-episode)
3. [Why it matters](#why-it-matters)
4. [Documentation](#documentation)
5. [Designing the schema](#designing-the-schema)
6. [Checking the answer you get back](#checking-the-answer-you-get-back)
7. [Exercise](#exercise)
8. [Questions](#questions)
9. [Cheat sheet](#cheat-sheet)
10. [References](#references)

---

## The answer

Three parameters do the work:

| Parameter | Value | Effect |
| --- | --- | --- |
| `tools` | `[RECORD_TOOL]` | A JSON Schema describing the fields you want |
| `tool_choice` | `{"type": "tool", "name": "record_paper"}` | The model must call it; it cannot answer in prose |
| response | a `tool_use` block | `block.input` is a dict that already matches your schema |

The tool is never executed. It exists only to give the answer a shape. That is the whole trick, and it is often the only reason to use tool calling at all.

---

## Three ways to run this episode

| | **A. Rule-based** | **B. Local model** | **C. Hosted model** |
| --- | --- | --- | --- |
| Needs | nothing | Ollama + an open model | an API key |
| Code | `litagent/baseline.py` | `litagent/local.py` | `litagent/extract.py` |
| **Pros** | Free and instant. Deterministic, so a result is reproducible in a paper. Nothing leaves your machine. Gives you a **baseline** for episode 4. Forces you to write down what you actually know about the names. | No key and no per-call cost, so you can iterate as much as you like. Data stays on your machine, which may settle an ethics question for you. Pin the model and the output stops moving. Same schema and validator as route C. | Most reliable at producing a well-formed tool call, including on long or awkward abstracts. No local compute. Fastest route to something that works. |
| **Cons** | Knows only the names you typed in, so a virus you did not anticipate is invisible. Brittle on unusual phrasing. Every improvement is manual. | Install may need your IT department. Small models call tools less reliably and sometimes return malformed JSON. Slow on a laptop CPU. Output differs between model versions and quantisations. | Costs money per abstract. Needs a key, and the abstracts leave your institution. The model can be updated under you, so a number you published may not reproduce. |
| Honest summary | The thing to build first and to beat | The thing to use if data cannot leave, or if cost rules out route C | The thing to use when you want the job done |

The recommendation in this cookbook: do route A always, because it costs nothing and gives episode 4 something to measure against. Then pick B or C on the constraints of your project, not on which is more interesting.

Which companies offer what, and how to choose between them, is in [episode 3](../03-the-agent-loop/README.md#which-model-and-from-whom).

---

## Why it matters

For a literature database the shape is the point. Once every paper is a record with the same fields you can ask questions across papers — which sample types recur with which viruses, which methods your field actually uses — and none of that is possible over free text.

Two details decide whether the output is usable:

- **An `enum` for anything you intend to group by.** `methods` is a closed list. Without it you get "qPCR", "RT-qPCR", "real-time PCR" and "quantitative PCR" as four distinct values, and your counts are wrong.
- **An evidence field.** Asking for the sentence the answer rests on, verbatim, gives you something checkable. If the quote is not in the abstract, the record is suspect — and that check is one line of Python, not a judgement call.

---

## Documentation

| Resource | What to read |
| --- | --- |
| [Tool use with Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) | The request and response shapes, and what `stop_reason: tool_use` means |
| [Implementing tool use](https://docs.claude.com/en/docs/agents-and-tools/tool-use/implement-tool-use) | `tool_choice` options: `auto`, `any`, `tool`, `none`, and when forcing is not supported |
| [Ollama's OpenAI compatibility](https://ollama.com/blog/openai-compatibility) | The local endpoint route B uses, and which parameters it honours |

> [!NOTE]
> `tool_choice: {"type": "tool", ...}` and `{"type": "any"}` are not compatible with extended thinking. If you turn thinking on you are back to `auto`, and you must handle the case where the model answers in text — which the error path in `extract_record()` already does.

---

## Designing the schema

The field descriptions are the prompt. This is where the domain knowledge goes:

```python
"viruses": {
    "type": "array", "items": {"type": "string"},
    "description": (
        "Viruses the study detected or studied. Expand abbreviations "
        "(HRV -> rhinovirus). Leave out viruses reported as not detected, "
        "and leave out bacteria, fungi and parasites."
    ),
},
```

Every clause there was earned from a failure: abbreviations left unexpanded, a virus reported as absent being listed as found, and bacteria appearing in the virus column. Write the schema, run it over ten abstracts, read the failures, and put each one into a description.

The toy abstracts in `litagent/data/toy_abstracts.jsonl` are built to trigger exactly these: `TOY001` says "No RSV was detected", `TOY002` names a bacterium as its most abundant organism, and `TOY005` has no viruses at all.

Route A has to solve the same three problems in code rather than in prose — negation detection, a name dictionary, and the discipline to return an empty list. Comparing the two is instructive: the rules are explicit and auditable, the prompt is shorter and generalises further.

---

## Checking the answer you get back

```python
def validate(record, paper):
    problems = []
    for field in ("viruses", "hosts", "sample_types", "methods"):
        if not isinstance(record.get(field), list):
            problems.append(f"{field} is not a list")
    bad = [m for m in record.get("methods", []) if m not in METHODS]
    ...
```

A forced tool call gives you the right *shape*, not the right *content*. The schema cannot stop the model putting a bacterium in the virus list, so the validator carries the checks the schema cannot express. All three routes run through it.

---

## Exercise

> [!NOTE]
> Every command below is run from the series directory:
> `cd topics/computational-skills/series/llm-literature-agent`

### Step 1. Run the tests

```bash
python3 -m pytest litagent/tests/test_extract.py litagent/tests/test_baseline.py litagent/tests/test_local.py -q
```

Output:

```
................................                                         [100%]
32 passed in 0.04s
```

Eight for the hosted route, sixteen for the rule-based one, eight for the local one. None needs a key, a model or a network, because each uses a fake client from `litagent/tests/fakes.py` that returns a tool call you wrote yourself. That file is the most reusable thing in this package.

### Step 2. Watch the validator catch a bad record

```bash
python3 -c "
from litagent.extract import validate
paper={'abstract':'HRV was detected in 12 of 40 samples by RT-qPCR.'}
bad={'viruses':['rhinovirus'],'hosts':['human'],'sample_types':['BAL'],'methods':['divination'],'evidence':'They found rhinovirus in most samples.'}
for p in validate(bad,paper): print('CHECK:',p)
"
```

Output:

```
CHECK: unknown methods: ['divination']
CHECK: evidence is not copied exactly from the abstract
```

The second one is the valuable check: a paraphrased quote means the model wrote the sentence rather than found it.

### Step 3. Route A — extract with no model at all

```bash
python3 -m litagent.baseline litagent/data/toy_abstracts.jsonl --out baseline_records.jsonl
```

Output:

```
   TOY001  rhinovirus
   TOY002  influenza A virus, human metapneumovirus
   TOY003  Pseudomonas phage
   TOY004  respiratory syncytial virus
   TOY005  (none)
   TOY006  crAss-like phage, enterovirus
wrote 6 records to baseline_records.jsonl using 33 known virus names
```

Every one is right. `TOY001` excluded RSV because it was negated, `TOY002` left the bacterium out because it is not in the dictionary, `TOY003` reported the specific phage rather than the generic word, and `TOY005` returned nothing.

### Step 4. Now see why that result is misleading

```bash
python3 -c "
from litagent.baseline import extract_record
unseen = {'pmid':'TOY007','title':'Novel picornavirus in infant stool',
 'abstract':'We sequenced stool from 20 infants using shotgun metagenomics. Aichi virus was detected in three infants, and Saffold virus in one. Rotavirus was not detected in any sample.'}
r = extract_record(unseen)
print('viruses:', r['viruses'] or '(none)')
print('methods:', r['methods'])
print('problems:', r['problems'])
"
```

Output:

```
viruses: (none)
methods: ['shotgun metagenomics']
problems: []
```

Two viruses named in plain English, and the extractor reports neither — because Aichi virus and Saffold virus are not in `data/virus_names.json`. It even gets the negated rotavirus right while missing both real findings, and it reports no problems, because nothing is malformed. Only wrong.

**A dictionary scores perfectly on a test set written around the names it knows.** That is the trap this step exists to show, and it is the argument for routes B and C: a model has read the literature and will name a virus you never listed. Add the two names to the JSON and run it again, and you will see how the manual loop feels.

### Step 5. Route B — the same thing on a local model

```bash
ollama serve
ollama pull qwen2.5
pip install openai
python3 -m litagent.local extract litagent/data/toy_abstracts.jsonl --out records_local.jsonl
```

Paste your output here. Two things to watch: whether the model returns valid JSON every time (`local.py` raises a clear error when it does not), and whether it keeps to the `methods` enum. Small models commonly invent a method name, which the validator will flag.

> [!NOTE]
> This command has not been run in this repository. The wiring is covered by `tests/test_local.py` against a fake client, but nothing can tell you how your model behaves except running it.

### Step 6. Route C — the hosted model

```bash
export ANTHROPIC_API_KEY=...
python3 -m litagent.extract litagent/data/toy_abstracts.jsonl --out records.jsonl
```

Paste your output here. Then check the three traps: did `TOY001` list RSV? Did `TOY002` include *Streptococcus pneumoniae*? Did `TOY005` come back empty?

### Step 7. Break the schema on purpose

Delete the "Leave out viruses reported as not detected" clause from the `viruses` description and run step 6 again. Compare. Put it back. This is the loop you will spend most of your time in, and it is faster than it sounds.

For route A, the same experiment is deleting the negation check in `baseline.py` — and the result is identical, which is worth noticing: the two routes fail in the same way for the same reason, one in prose and one in code.

---

## Questions

**Q1.** The rule-based extractor scored perfectly on the toy set. Is it better than the model?

<details>
<summary>Answer</summary>

No, and the comparison is rigged: the toy abstracts were written around names in its dictionary. Step 4 shows it missing two viruses that any model would name. A baseline's job is to be a floor, not a winner.

</details>

**Q2.** You force a tool call and get a record whose `viruses` list holds a bacterium. Is that a bug in the schema?

<details>
<summary>Answer</summary>

No. A schema constrains types and enums, not meaning. The fix is a sharper field description, or a check in `validate()` — in practice both.

</details>

**Q3.** Why ask for an `evidence` string when you already have the abstract?

<details>
<summary>Answer</summary>

Because it is a cheap automatic check on whether the extraction is grounded. A quote that does not appear in the source is a signal to discard the record, and it costs one `in` test to find. In route A the evidence is a sentence sliced out of the abstract, so it is verbatim by construction — one failure mode fewer, and one reason fewer to trust the output.

</details>

**Q4.** `extract_record()` raises when the model replies in text. Why not return an empty record?

<details>
<summary>Answer</summary>

An empty record is indistinguishable from "this paper has no viruses", which is a real answer (`TOY005`). Silence that looks like data is the worst failure mode in a pipeline.

</details>

**Q5.** Route B returns `{"viruses": ["rhino` and nothing else. Whose fault is it and what do you do?

<details>
<summary>Answer</summary>

The model's: small models truncate or malform JSON arguments, which is the main practical difference from route C. `local.py` raises a `RuntimeError` naming the offending string rather than letting a half-parsed record through. Options: a larger local model, a retry, or a stricter prompt.

</details>

---

## Cheat sheet

| Want | Do |
| --- | --- |
| JSON out, not prose | `tools=[schema]` plus `tool_choice={"type":"tool","name":...}` |
| The same, locally | `as_openai_tool(schema)` and `tool_choice={"type":"function",...}` |
| Values you can group by | `"enum": [...]` on the field |
| A checkable claim | Ask for the source sentence verbatim, then test it is `in` the source |
| A floor to measure against | `litagent/baseline.py` — no key, no model |
| Tests with no API key | A fake client returning your own tool call |
| Cheaper hosted runs | `LITAGENT_MODEL=claude-haiku-5-5` (the default here) |
| A different local model | `LITAGENT_LOCAL_MODEL=…` (default `qwen2.5`) |

---

## References

- Anthropic. [Tool use with Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview).
- Anthropic. [Implementing tool use](https://docs.claude.com/en/docs/agents-and-tools/tool-use/implement-tool-use).
- Ollama. [OpenAI compatibility](https://ollama.com/blog/openai-compatibility).

---

Previous: [Episode 1 — the tool comes first](../01-pubmed-tool/README.md) · Next: [Episode 3 — the agent loop](../03-the-agent-loop/README.md)

← Back to the [series](../README.md) · [computational skills](../../../README.md)
