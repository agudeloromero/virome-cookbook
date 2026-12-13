# Building an LLM agent, episode 3: the loop is the whole thing

**The problem.** "Agent" sounds like an architecture. It is a `while` loop: send the question with a list of tools; if the reply asks for a tool, run it and send the result back; stop when the reply is text. Once you have written it, most of the mystery goes, and what is left is the part that actually matters — what you do when a tool fails and when to stop.

**Requirements:** Python 3.10+, `anthropic`, `ANTHROPIC_API_KEY`, episode 1's `pubmed.py`. The tests need none of them.
**Time:** about 45 minutes

---

## Contents

1. [The answer](#the-answer)
2. [Why it matters](#why-it-matters)
3. [Which model, and from whom](#which-model-and-from-whom)
4. [Documentation](#documentation)
5. [The four rules the loop needs](#the-four-rules-the-loop-needs)
6. [Exercise](#exercise)
7. [Questions](#questions)
8. [Cheat sheet](#cheat-sheet)
9. [References](#references)

---

## The answer

```python
messages = [{"role": "user", "content": question}]
for turn in range(1, max_turns + 1):
    response = client.messages.create(model=model, system=SYSTEM, tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason != "tool_use":
        return "".join(b.text for b in response.content if b.type == "text"), messages

    results = []
    for block in response.content:
        if block.type != "tool_use":
            continue
        output = run_tool(block.name, block.input, pubmed)
        results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
    messages.append({"role": "user", "content": results})
```

Twenty lines. Everything else in `agent.py` is error handling and logging.

The wiring rules:

| Rule | Consequence of getting it wrong |
| --- | --- |
| Append the assistant message *before* running the tools | The conversation loses the request your result answers, and the API rejects the next call |
| One `tool_result` per `tool_use`, with the matching `tool_use_id` | A mismatch is an API error, not a wrong answer |
| `tool_result` blocks go in a **user** message | Same |
| Stop on `stop_reason != "tool_use"` | An infinite loop at API prices |

---

## Why it matters

The loop is trivial; the judgement is not. Three decisions do the work:

**The system prompt is where accuracy comes from.** Ours says: cite every claim with a PMID, base claims only on abstracts you have actually read with `get_abstracts`, and say so if the abstracts do not answer the question. Without the second clause the model will happily answer from the titles that `search_pubmed` returned, which is how a plausible wrong citation gets made.

**Tool descriptions are prompts too.** `search_pubmed` tells the model that field tags such as `[tiab]` and the boolean operators are allowed. Say that, and its queries get noticeably better.

**A failing tool is information, not a crash.** When NCBI times out, the loop sends the model `Tool error: ...` with `is_error: True`, and the model can then retry, narrow the query, or tell you it could not search. Swallow the exception and it fabricates instead.

---

## Which model, and from whom

Episode 2 could be done with no model at all. This one cannot: deciding which tool to call is the subject. So you have to choose a model, and the choice is less about leaderboards than about four practical constraints.

### What is on offer

As of December 2026, in two groups. **Hosted behind an API**, where you send the abstract to someone else's machine:

| Company | Family | Tool calling | Notes |
| --- | --- | --- | --- |
| Anthropic | Claude (Opus, Sonnet, Haiku) | Yes | Used in this recipe. Haiku is the cheap tier and handles this loop |
| OpenAI | GPT | Yes | Largest ecosystem of examples; the `tool_calls` shape that route B also speaks |
| Google | Gemini | Yes | Long context; its own `functionDeclarations` naming |
| Mistral | Mistral, and some open-weight models | Yes | European hosting, which may matter for data governance |

**Open weights you run yourself**, where nothing leaves your machine:

| Company | Family | Tool calling | Notes |
| --- | --- | --- | --- |
| Alibaba | Qwen | Yes | The most reliable tool caller at small sizes in my experience; route B's default |
| Meta | Llama | Yes on recent versions | Most widely documented; heavier for the same quality |
| Mistral | Mistral small models | Yes | Small enough for a laptop |
| DeepSeek | DeepSeek | Yes | Strong at reasoning; large |

Run these with [Ollama](https://ollama.com) (simplest), llama.cpp (most control) or vLLM (for a server with GPUs — on Setonix, for instance).

> [!NOTE]
> This table will go stale. Model names, sizes and capabilities change every few months, so check the provider's own documentation before you commit to one. The loop in this episode does not change when they do.

### The same loop, three vocabularies

Only the names differ:

| This recipe (Anthropic) | OpenAI-compatible, including Ollama | Google |
| --- | --- | --- |
| a content block with `type: "tool_use"` | `message.tool_calls[i]` | a part with `functionCall` |
| `block.input` — already a dict | `call.function.arguments` — a JSON **string** | `functionCall.args` |
| `{"type": "tool_result", "tool_use_id": …}` | `{"role": "tool", "tool_call_id": …}` | a part with `functionResponse` |
| `stop_reason == "tool_use"` | `finish_reason == "tool_calls"` | check for a `functionCall` part |

`litagent/local.py` is this episode written in the middle column, and the diff is about fifteen lines. If you can write the loop once, you can write it against any of them.

### What should actually decide it

1. **Does it call tools reliably?** The failure that wastes your afternoon is a model that writes *about* calling a tool instead of calling it, or returns arguments that are not valid JSON. Bigger hosted models are noticeably better at this; among small local models, test before you commit.
2. **Cost per abstract.** Hosted pricing runs roughly in three tiers — a cheap small model, a mid tier, and a large reasoning model perhaps twenty times the price of the cheap one. A screening job over thousands of abstracts belongs on the cheap tier or a local model; nothing here needs the expensive one. Check the provider's current pricing page rather than any number written in a recipe.
3. **May the data leave?** Unpublished abstracts, clinical text or anything under a data agreement may rule out a hosted API regardless of price. A local model settles that question completely.
4. **Reproducibility.** A hosted model can be updated under you, so a number in your methods section may not reproduce next year. Record the exact model string and date with every result; if that is not enough for your purpose, pin a local model and quote its version and quantisation.

### Why Claude in the worked example

Because an exercise has to run, and running needs one concrete API: real parameter names, a real response shape and real errors. This cookbook's examples use Claude, so the code below does too, and `local.py` gives you the same thing against an open model if you would rather not depend on anyone. What transfers either way is the loop, the turn cap, the error-as-information rule and the citation discipline in the system prompt — and those are the parts worth learning.

---

## Documentation

| Resource | What to read |
| --- | --- |
| [Tool use with Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) | The round trip end to end, and the `tool_result` fields including `is_error` |
| [Implementing tool use](https://docs.claude.com/en/docs/agents-and-tools/tool-use/implement-tool-use) | Parallel tool calls, and `disable_parallel_tool_use` if you want them one at a time |

---

## The four rules the loop needs

1. **A turn cap.** `max_turns=6`. Reaching it is a result, and the function says so rather than returning something that looks like an answer.
2. **Visible tool calls.** The loop logs every call with its arguments. When the answer is wrong, you want to see which query produced it.
3. **Every message kept.** `run_agent` returns `(answer, messages)`. The transcript is what you debug.
4. **Bounded tools.** `get_abstracts` takes at most 5 PMIDs. Without a cap, the model will ask for 50 abstracts and you will pay for all of them in the next request's input.

---

## Exercise

> [!NOTE]
> Every command below is run from the series directory:
> `cd topics/computational-skills/series/llm-literature-agent`

### Step 1. Run the tests

```bash
python3 -m pytest litagent/tests/test_agent.py -q
```

Output:

```
...........                                                              [100%]
11 passed in 0.02s
```

They cover the whole loop with no API key: a tool call followed by a text answer, the `tool_use_id` wiring, two tools in one turn, a tool that raises, and a model that never stops.

### Step 2. Read the test that matters

`test_a_tool_that_raises_comes_back_as_an_error_result_not_a_crash` is the one worth copying into your own projects. It makes `search` raise `ConnectionError`, and asserts the loop turned it into a `tool_result` with `is_error: True` that the model could read.

### Step 3. Run the agent for real

```bash
export ANTHROPIC_API_KEY=...
export NCBI_EMAIL="you@example.org"
python3 -m litagent.agent "Which viruses have been found in bronchoalveolar lavage from children with cystic fibrosis?"
```

Paste your output here, including the `[turn N]` lines. The interesting part is not the answer but the queries: look at what the model searched for, and whether it fetched abstracts before answering.

### Step 4. Break the system prompt

Delete this clause from `SYSTEM`:

> Base claims only on abstracts you have read with get_abstracts.

Run the same question. Watch whether it now answers straight from the search results, with PMIDs it never opened. Put the clause back.

### Step 5. Run the same loop on a local model

```bash
ollama serve
ollama pull qwen2.5
pip install openai
python3 -m litagent.local agent "Which viruses have been found in bronchoalveolar lavage from children with cystic fibrosis?"
```

Paste your output here, and compare it with step 3 on three things: whether the model called the tools at all, whether it cited PMIDs it had actually fetched, and how many turns it took. This is the comparison that tells you whether a local model is good enough for your work, and no benchmark can answer it for you.

> [!NOTE]
> This command has not been run in this repository — no local model was available. `tests/test_local.py` covers the wiring against a fake client, which is a different claim from "it works with Qwen".

### Step 6. Add a tool of your own

Add `get_related(pmid)` using E-utilities' `elink` (`dbfrom=pubmed&db=pubmed&linkname=pubmed_pubmed`), register it in `TOOLS`, handle it in `run_tool`, and write a test with `FakePubMed` before you run it live. Then see whether the model uses it unprompted.

---

## Questions

**Q1.** What happens if you append the `tool_result` message without first appending the assistant message that requested it?

<details>
<summary>Answer</summary>

The API rejects it. A `tool_result` must answer a `tool_use` that exists in the conversation, which is why the loop appends the assistant message before running anything.

</details>

**Q2.** Your agent answers with a PMID that does not support the claim. Which of the three decisions above is the first suspect?

<details>
<summary>Answer</summary>

The system prompt — specifically whether it requires claims to come from abstracts actually fetched. Step 4 demonstrates the failure on purpose.

</details>

**Q3.** Why return `messages` as well as the answer?

<details>
<summary>Answer</summary>

Because the transcript is the only place the reasoning is visible. Which queries ran, what came back, where it went wrong. Log it or store it; do not throw it away.

</details>

**Q4.** The model asks for 40 abstracts in one call. What stops it?

<details>
<summary>Answer</summary>

`"maxItems": 5` in the tool's schema, and the `[:5]` slice in `run_tool`. Trust the schema to shape the request and the code to enforce it — the schema is a description, not a guarantee.

</details>

---

## Cheat sheet

| Signal | Meaning | Your move |
| --- | --- | --- |
| `stop_reason == "tool_use"` | The model wants a tool run | Run it, append `tool_result`, loop |
| `stop_reason == "end_turn"` | It answered | Collect the text blocks, return |
| `block.id` on a `tool_use` | The handle for the answer | Copy it into `tool_use_id` |
| `is_error: True` | The tool failed | Send the message anyway; let the model adapt |
| Turn cap reached | It is stuck | Return a result that says so |
| `finish_reason == "tool_calls"` | The same signal, OpenAI-compatible wording | `litagent/local.py` |

---

## References

- Anthropic. [Tool use with Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview).
- Ollama. [OpenAI compatibility](https://ollama.com/blog/openai-compatibility) — the endpoint used in step 5.
- NCBI. [The E-utilities In-Depth: Parameters, Syntax and More](https://www.ncbi.nlm.nih.gov/books/NBK25499/) — for `elink` in step 6.

---

Previous: [Episode 2 — structured extraction](../02-structured-extraction/README.md) · Next: [Episode 4 — scoring it](../04-scoring/README.md)

← Back to the [series](../README.md) · [computational skills](../../../README.md)
