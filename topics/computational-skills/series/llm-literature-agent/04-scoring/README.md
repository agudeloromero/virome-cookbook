# Building an LLM agent, episode 4: score it, or you are guessing

**The problem.** The agent works. Does it work *well*? Reading its output and nodding is not an answer, and it does not survive a change of model or prompt. You need a handful of papers whose answers you know, and two numbers.

**Requirements:** Python 3.10+. No API key, no internet.
**Time:** about 30 minutes

---

## Contents

1. [The answer](#the-answer)
2. [Why it matters](#why-it-matters)
3. [Building a gold set that is worth having](#building-a-gold-set-that-is-worth-having)
4. [The synonym problem](#the-synonym-problem)
5. [Baseline versus model](#baseline-versus-model)
6. [Exercise](#exercise)
7. [Questions](#questions)
8. [Cheat sheet](#cheat-sheet)
9. [References](#references)

---

## The answer

Two numbers, per field:

| Number | Question it answers | Formula |
| --- | --- | --- |
| **Precision** | Of the viruses it reported, how many were really there? | TP / (TP + FP) |
| **Recall** | Of the viruses that were there, how many did it find? | TP / (TP + FN) |

They fail in opposite directions and you need both. A model that reports one obvious virus per paper scores high precision and poor recall. A model that lists every organism it sees scores the reverse.

Which one you care about depends on the job. For building a database to search later, favour recall and filter afterwards. For a figure in a manuscript, favour precision.

---

## Why it matters

The scorer is what makes every later decision cheap. Swap `claude-haiku-5-5` for a larger model, change a field description, add a sentence to the system prompt — each is now a measurement rather than an argument. Without it you are tuning a prompt by vibes, which works right up to the point where you have to defend the numbers.

---

## Building a gold set that is worth having

Twenty papers is enough to be useful; six is enough to learn with. The ones shipped in `litagent/data/` are built around the failures from episode 2:

| Paper | The trap |
| --- | --- |
| `TOY001` | Says "No RSV was detected" — a virus named but absent |
| `TOY002` | Names *Streptococcus pneumoniae* as most abundant — a bacterium among viruses |
| `TOY003` | Phages, which are viruses and are routinely missed |
| `TOY004` | RSV written only as an abbreviation |
| `TOY005` | No viruses at all — the empty answer most extractors get wrong |
| `TOY006` | crAss-like phages and a virus explicitly described as rare |

Write the answer key yourself, by reading the abstracts, before you look at any model output. If you build it afterwards you will unconsciously grade on a curve.

> [!NOTE]
> `toy_abstracts.jsonl` is invented text with invented PMIDs (`TOY001`…), so nothing here is a claim about a real paper. For your own gold set use real PMIDs from episode 1.

---

## The synonym problem

The first time you score anything, precision collapses for a boring reason: the model wrote `HRV`, you wrote `rhinovirus`, and the string comparison says no. So names are lower-cased, whitespace-collapsed, and mapped through `data/synonyms.json` before they meet:

```json
{
  "hrv": "rhinovirus",
  "rsv": "respiratory syncytial virus",
  "crass-like phages": "crass-like phage",
  "enteroviruses": "enterovirus"
}
```

Keep that file as you go. It is a small piece of domain knowledge that makes the metric honest, and it doubles as documentation of how your field writes these names. For a serious project, map to NCBI Taxonomy IDs instead and let the taxonomy do this work.

---

## Baseline versus model

A score on its own answers nothing. Precision 0.84 is good or bad only next to something, and the only honest comparison is against the cheapest method that could possibly work. That is what the rule-based extractor from [episode 2](../02-structured-extraction/README.md#three-ways-to-run-this-episode) is for.

Scoring it on the toy set gives:

```
TP 7  FP 0  FN 0
precision 1.00  recall 1.00
```

A dictionary beats everything, so the model is pointless. Except that is exactly the wrong conclusion, and seeing why is the most useful thing in this episode.

The toy abstracts were written around names the dictionary contains. Hand it an abstract naming Aichi virus and Saffold virus — step 4 of episode 2 — and it reports nothing at all, while any model would name both. So:

| | Rule-based | Model |
| --- | --- | --- |
| On a set of names it knows | near perfect | near perfect |
| On a virus nobody listed | silent | usually right |
| Cost per 1,000 abstracts | nothing | a few dollars hosted, or your own electricity |
| Reproducible in five years | yes | only if you pin the model |

Which is the real finding: the model is not buying you accuracy on the easy cases, it is buying you **coverage of the cases you failed to anticipate**. That is worth paying for in a screening job over unfamiliar literature, and worth nothing if your corpus is thirty papers about four viruses you already know.

A gold set that makes the model look good has to contain papers the dictionary cannot do. Build it that way deliberately, and say so in your methods.

---

## Exercise

> [!NOTE]
> Every command below is run from the series directory:
> `cd topics/computational-skills/series/llm-literature-agent`

### Step 1. Run the tests

```bash
python3 -m pytest litagent/tests/test_evaluate.py -q
```

Output:

```
.........                                                                [100%]
9 passed in 0.01s
```

Each test is one scoring rule: a bacterium is a false positive, a missed virus is a false negative, a skipped paper costs recall, and an empty gold list can only be got wrong by adding something.

### Step 2. Score a deliberately flawed set of answers

`practice_predictions.jsonl` is hand-written to contain exactly the mistakes above, so you can read the scorer's output before you spend any API credit:

```bash
python3 -m litagent.evaluate litagent/data/toy_gold.jsonl litagent/data/practice_predictions.jsonl
```

Output:

```
pmid      correct                           wrong (FP)                    missed (FN)
TOY001    rhinovirus                        respiratory syncytial virus   -
TOY002    human metapneumovirus, influenza a virus  streptococcus pneumoniae      -
TOY003    pseudomonas phage                 -                             -
TOY004    respiratory syncytial virus       -                             -
TOY005    -                                 mycoplasma pneumoniae         -
TOY006    crass-like phage                  -                             enterovirus

TP 6  FP 3  FN 1
precision 0.67  recall 0.86
```

Read the rows, not the totals. Three of the four errors are the same error: an organism that is not a virus. One field description would fix all three — which is the kind of thing per-paper rows tell you and a single number does not.

Note `TOY001` too: RSV was listed although the abstract says it was not detected. And `TOY004` scores as correct because the synonym file folded `RSV` into the full name.

### Step 3. Score the rule-based baseline

```bash
python3 -m litagent.baseline litagent/data/toy_abstracts.jsonl --out baseline_records.jsonl
python3 -m litagent.evaluate litagent/data/toy_gold.jsonl baseline_records.jsonl
```

Output:

```
pmid      correct                           wrong (FP)                    missed (FN)
TOY001    rhinovirus                        -                             -
TOY002    human metapneumovirus, influenza a virus  -                             -
TOY003    pseudomonas phage                 -                             -
TOY004    respiratory syncytial virus       -                             -
TOY005    -                                 -                             -
TOY006    crass-like phage, enterovirus     -                             -

TP 7  FP 0  FN 0
precision 1.00  recall 1.00
```

This is the number the model has to beat, and on this set it cannot — see [Baseline versus model](#baseline-versus-model) for why that is a fact about the set rather than about the methods.

### Step 4. Score a model run

```bash
python3 -m litagent.evaluate litagent/data/toy_gold.jsonl records.jsonl
```

Paste your output here, next to the model you used and the date. Those three things together are the record worth keeping. Then fill in a row per method:

| Method | Model and version | Precision | Recall | Date |
| --- | --- | --- | --- | --- |
| Rule-based | `virus_names.json`, 33 names | 1.00 | 1.00 | |
| Hosted | | | | |
| Local | | | | |

### Step 5. Change one thing

Pick the single weakest field description from episode 2, improve it, re-extract, re-score. Write both numbers down. If they did not move, the problem was somewhere else — most often the abstract genuinely does not say what you assumed it says.

### Step 6. Score the other fields

The scorer takes a `field` argument and only `viruses` is wired into the command line. Add `--field sample_types` and score that. Expect it to be worse: sample names vary far more than virus names, and your synonym file has nothing for them yet.

---

## Questions

**Q1.** Your extractor reports one virus per paper and is right every time. Precision 1.0. Is it good?

<details>
<summary>Answer</summary>

Unknown from precision alone. If papers average three viruses, recall is about 0.33 and the extractor is missing most of the content. This is why both numbers are always reported together.

</details>

**Q2.** Why score a hand-written flawed file in step 2 rather than going straight to model output?

<details>
<summary>Answer</summary>

Because it tests the scorer. If the known-flawed input does not produce the errors you planted, the bug is in the measurement, and a broken scorer will mislead you for weeks.

</details>

**Q3.** A paper has no viruses and the model returns an empty list. How does that score?

<details>
<summary>Answer</summary>

No TP, no FP, no FN — it contributes nothing, which is correct. Getting an empty answer right is invisible in these metrics, so keep at least one such paper in the set and watch it in the per-paper rows instead.

</details>

**Q4.** When does the synonym file become the wrong tool?

<details>
<summary>Answer</summary>

As soon as it is longer than about thirty lines, or the moment you need relationships rather than equivalences — that rhinovirus A is a rhinovirus, say. That is what NCBI Taxonomy is for.

</details>

---

## Cheat sheet

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Precision low, recall high | It lists too much: bacteria, absent viruses | Sharpen the field description; add a `validate()` check |
| Precision high, recall low | It stops at the obvious answer | Ask explicitly for all, not the main one |
| Both low on a field | Names do not match | Add synonyms, or map to taxonomy IDs |
| Both perfect on six papers | The set is too easy | Add papers that broke it before |

---

## References

- Anthropic. [Tool use with Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview).
- NCBI. [Taxonomy Browser](https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi) — for the taxonomy-ID approach in Q4.

---

Previous: [Episode 3 — the agent loop](../03-the-agent-loop/README.md)

← Back to the [series](../README.md) · [computational skills](../../../README.md)
