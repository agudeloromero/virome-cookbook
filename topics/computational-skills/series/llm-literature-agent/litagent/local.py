#!/usr/bin/env python3
"""Route B: the same two episodes against a local model, no API key.

Ollama serves an OpenAI-compatible endpoint, so this module is episodes 2 and 3
with three things renamed. The schema, the validator and the loop are unchanged;
what differs is where the tool call arrives and what the result message is called.

    this file (OpenAI shape)          litagent/extract.py, agent.py (Claude shape)
    --------------------------------  -------------------------------------------
    message.tool_calls[i]             a content block with type == "tool_use"
    call.function.arguments (a STRING) block.input (already a dict)
    {"role": "tool", "tool_call_id"}  {"type": "tool_result", "tool_use_id"}

Setup:
    ollama serve
    ollama pull qwen2.5
    pip install openai

Usage (run from the scripts/ folder):
    python3 -m litagent.local extract litagent/data/toy_abstracts.jsonl --out records_local.jsonl
    python3 -m litagent.local agent "Which viruses are found in bronchoalveolar lavage?"

Environment:
    LITAGENT_LOCAL_URL    default http://localhost:11434/v1
    LITAGENT_LOCAL_MODEL  default qwen2.5

NOTE: unlike the rest of this package, the two commands above have not been run
in this repository's own environment — no local model was available. The wiring
is covered by tests/test_local.py against a fake client. Run them and record
what your model does: small models vary a lot in how well they call tools.
"""

import argparse
import json
import os

from litagent import pubmed as pubmed_module
from litagent.agent import SYSTEM, TOOLS, run_tool
from litagent.extract import RECORD_TOOL, SYSTEM as EXTRACT_SYSTEM, validate

BASE_URL = os.environ.get("LITAGENT_LOCAL_URL", "http://localhost:11434/v1")
MODEL = os.environ.get("LITAGENT_LOCAL_MODEL", "qwen2.5")


def get_client(base_url: str = BASE_URL):
    """An OpenAI client pointed at a local server. The api_key is ignored by Ollama."""
    from openai import OpenAI  # imported here so the tests need no package

    return OpenAI(base_url=base_url, api_key=os.environ.get("LITAGENT_LOCAL_KEY", "ollama"))


def as_openai_tool(tool: dict) -> dict:
    """Anthropic-style tool definition -> OpenAI-style function definition."""
    return {
        "type": "function",
        "function": {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": tool["input_schema"],
        },
    }


def _arguments(call) -> dict:
    """OpenAI returns tool arguments as a JSON string, so this can fail."""
    try:
        return json.loads(call.function.arguments)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"{MODEL} returned arguments that are not valid JSON: {call.function.arguments!r}"
        ) from exc


def extract_record(client, paper: dict, model: str = MODEL) -> dict:
    """Episode 2 against a local model."""
    response = client.chat.completions.create(
        model=model,
        tools=[as_openai_tool(RECORD_TOOL)],
        tool_choice={"type": "function", "function": {"name": RECORD_TOOL["name"]}},
        messages=[
            {"role": "system", "content": EXTRACT_SYSTEM},
            {"role": "user", "content": f"Title: {paper['title']}\n\nAbstract: {paper['abstract']}"},
        ],
    )
    calls = response.choices[0].message.tool_calls or []
    for call in calls:
        if call.function.name == RECORD_TOOL["name"]:
            record = {"pmid": paper["pmid"], **_arguments(call)}
            record["problems"] = validate(record, paper)
            return record
    raise RuntimeError(f"PMID {paper['pmid']}: {model} did not call {RECORD_TOOL['name']}")


def run_agent(client, question: str, pubmed=pubmed_module, model: str = MODEL,
              max_turns: int = 6, log=print):
    """Episode 3 against a local model. Same loop, OpenAI message shapes."""
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]
    tools = [as_openai_tool(t) for t in TOOLS]

    for turn in range(1, max_turns + 1):
        response = client.chat.completions.create(
            model=model, tools=tools, messages=messages,
        )
        message = response.choices[0].message
        calls = message.tool_calls or []

        if not calls:
            return message.content or "", messages

        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {"id": c.id, "type": "function",
                 "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in calls
            ],
        })

        for call in calls:
            log(f"[turn {turn}] {call.function.name}({call.function.arguments})")
            try:
                output = run_tool(call.function.name, _arguments(call), pubmed)
            except Exception as exc:
                output = f"Tool error: {exc}"
            messages.append({
                "role": "tool", "tool_call_id": call.id,
                "name": call.function.name, "content": output,
            })

    return f"Stopped after {max_turns} turns without a final answer.", messages


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    one = sub.add_parser("extract", help="episode 2 against a local model")
    one.add_argument("papers")
    one.add_argument("--out", default="records_local.jsonl")

    two = sub.add_parser("agent", help="episode 3 against a local model")
    two.add_argument("question")
    two.add_argument("--max-turns", type=int, default=6)

    args = parser.parse_args()
    client = get_client()

    if args.command == "extract":
        with open(args.papers) as fh:
            papers = [json.loads(line) for line in fh if line.strip()]
        with open(args.out, "w") as out:
            for paper in papers:
                record = extract_record(client, paper)
                out.write(json.dumps(record) + "\n")
                flag = "  CHECK: " + "; ".join(record["problems"]) if record["problems"] else ""
                print(f"{record['pmid']:>9}  {', '.join(record['viruses']) or '(none)'}{flag}")
        print(f"wrote {len(papers)} records to {args.out} using {MODEL}")
    else:
        answer, messages = run_agent(client, args.question, max_turns=args.max_turns)
        print("\n" + answer)
        print(f"\n({len(messages)} messages, model {MODEL} at {BASE_URL})")


if __name__ == "__main__":
    main()
