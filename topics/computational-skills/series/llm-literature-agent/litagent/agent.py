#!/usr/bin/env python3
"""Episode 3: give the model tools and let it loop.

An agent is a loop: send the question with a list of tools; if the model asks
for a tool, run it and send the result back; stop when it answers in text.
Everything else is detail.

Usage (run from the scripts/ folder):
    export ANTHROPIC_API_KEY=...
    python3 -m litagent.agent "Which viruses have been found in bronchoalveolar lavage from children with cystic fibrosis?"
"""

import argparse
import json
import os

from litagent import pubmed as pubmed_module

MODEL = os.environ.get("LITAGENT_MODEL", "claude-haiku-5-5")

TOOLS = [
    {
        "name": "search_pubmed",
        "description": (
            "Search PubMed. Returns PMID, year and title for up to max_results papers, "
            "most relevant first. Use get_abstracts to read them."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "PubMed query; field tags such as [tiab] and AND/OR/NOT are allowed.",
                },
                "max_results": {"type": "integer", "minimum": 1, "maximum": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_abstracts",
        "description": "Fetch title and abstract for up to 5 PMIDs.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pmids": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
            },
            "required": ["pmids"],
        },
    },
]

SYSTEM = (
    "You are a literature assistant for virology. Use the tools to find evidence "
    "before answering. Cite every claim with its PMID in square brackets, e.g. [12345678]. "
    "Base claims only on abstracts you have read with get_abstracts. "
    "If the abstracts do not answer the question, say so."
)


def run_tool(name: str, args: dict, pubmed=pubmed_module) -> str:
    """Run one tool call and return its result as text for the model."""
    if name == "search_pubmed":
        papers = pubmed.fetch(pubmed.search(args["query"], args.get("max_results", 5)))
        lines = [f"PMID {p['pmid']} ({p['year']}): {p['title']}" for p in papers]
        return "\n".join(lines) or "No results."
    if name == "get_abstracts":
        papers = pubmed.fetch(args["pmids"][:5])
        blocks = [f"PMID {p['pmid']}: {p['title']}\n{p['abstract'] or '(no abstract)'}" for p in papers]
        return "\n\n".join(blocks) or "No abstracts found."
    return f"Unknown tool: {name}"


def run_agent(client, question: str, pubmed=pubmed_module, model: str = MODEL,
              max_turns: int = 6, log=print):
    """Loop until the model answers in text or max_turns is reached.

    Returns (answer, messages) so you can inspect the whole conversation.
    """
    messages = [{"role": "user", "content": question}]
    for turn in range(1, max_turns + 1):
        response = client.messages.create(
            model=model, max_tokens=2048, system=SYSTEM, tools=TOOLS, messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text")
            return answer, messages

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            log(f"[turn {turn}] {block.name}({json.dumps(block.input)})")
            try:
                output, is_error = run_tool(block.name, block.input, pubmed), False
            except Exception as exc:  # a failed tool call is information for the model
                output, is_error = f"Tool error: {exc}", True
            results.append({
                "type": "tool_result", "tool_use_id": block.id,
                "content": output, "is_error": is_error,
            })
        messages.append({"role": "user", "content": results})

    return f"Stopped after {max_turns} turns without a final answer.", messages


def main() -> None:
    import anthropic

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question")
    parser.add_argument("--max-turns", type=int, default=6)
    args = parser.parse_args()

    answer, messages = run_agent(anthropic.Anthropic(), args.question, max_turns=args.max_turns)
    print("\n" + answer)
    print(f"\n({len(messages)} messages, model {MODEL})")


if __name__ == "__main__":
    main()
