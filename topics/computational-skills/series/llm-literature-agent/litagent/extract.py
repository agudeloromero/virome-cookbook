#!/usr/bin/env python3
"""Episode 2: one LLM call that turns an abstract into structured data.

The trick is to describe the output as a tool and force the model to call it.
The tool's input schema then becomes the shape of the answer, so you get JSON
you can check instead of free text you have to parse.

Usage (run from the scripts/ folder):
    export ANTHROPIC_API_KEY=...
    python3 -m litagent.extract papers.jsonl --out records.jsonl

Set LITAGENT_MODEL to try another model.
"""

import argparse
import json
import os

MODEL = os.environ.get("LITAGENT_MODEL", "claude-haiku-5-5")

METHODS = [
    "shotgun metagenomics", "amplicon sequencing", "RNA-seq",
    "PCR or RT-qPCR", "culture", "other",
]

RECORD_TOOL = {
    "name": "record_paper",
    "description": "Record what one abstract reports about viruses.",
    "input_schema": {
        "type": "object",
        "properties": {
            "viruses": {
                "type": "array", "items": {"type": "string"},
                "description": (
                    "Viruses the study detected or studied. Expand abbreviations "
                    "(HRV -> rhinovirus). Leave out viruses reported as not detected, "
                    "and leave out bacteria, fungi and parasites."
                ),
            },
            "hosts": {
                "type": "array", "items": {"type": "string"},
                "description": "Host organisms sampled, e.g. human, mouse.",
            },
            "sample_types": {
                "type": "array", "items": {"type": "string"},
                "description": "Sample types, e.g. bronchoalveolar lavage, nasal swab, stool.",
            },
            "methods": {
                "type": "array", "items": {"type": "string", "enum": METHODS},
                "description": "Methods used to detect or characterise viruses.",
            },
            "evidence": {
                "type": "string",
                "description": "The one sentence of the abstract that best supports the virus list, copied exactly.",
            },
        },
        "required": ["viruses", "hosts", "sample_types", "methods", "evidence"],
    },
}

SYSTEM = (
    "You extract structured facts from scientific abstracts. "
    "Report only what the abstract states. If something is not stated, return an empty list."
)


def validate(record: dict, paper: dict) -> list[str]:
    """Cheap checks that catch the most common extraction mistakes."""
    problems = []
    for field in ("viruses", "hosts", "sample_types", "methods"):
        if not isinstance(record.get(field), list):
            problems.append(f"{field} is not a list")
    bad = [m for m in record.get("methods", []) if m not in METHODS]
    if bad:
        problems.append(f"unknown methods: {bad}")
    evidence = record.get("evidence", "")
    if evidence and evidence not in paper["abstract"]:
        problems.append("evidence is not copied exactly from the abstract")
    return problems


def extract_record(client, paper: dict, model: str = MODEL) -> dict:
    """Send one abstract, force a record_paper call, return its input plus checks."""
    response = client.messages.create(
        model=model,
        max_tokens=1024,
        system=SYSTEM,
        tools=[RECORD_TOOL],
        tool_choice={"type": "tool", "name": "record_paper"},
        messages=[{
            "role": "user",
            "content": f"Title: {paper['title']}\n\nAbstract: {paper['abstract']}",
        }],
    )
    for block in response.content:
        if block.type == "tool_use" and block.name == "record_paper":
            record = {"pmid": paper["pmid"], **block.input}
            record["problems"] = validate(record, paper)
            return record
    raise RuntimeError(f"PMID {paper['pmid']}: the model did not call record_paper")


def main() -> None:
    import anthropic  # imported here so the tests run without the package

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("papers", help="JSON Lines file from Episode 1 (or data/toy_abstracts.jsonl)")
    parser.add_argument("--out", default="records.jsonl")
    args = parser.parse_args()

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    with open(args.papers) as fh:
        papers = [json.loads(line) for line in fh if line.strip()]

    with open(args.out, "w") as out:
        for paper in papers:
            record = extract_record(client, paper)
            out.write(json.dumps(record) + "\n")
            flag = "  CHECK: " + "; ".join(record["problems"]) if record["problems"] else ""
            print(f"{record['pmid']:>9}  {', '.join(record['viruses']) or '(none)'}{flag}")
    print(f"wrote {len(papers)} records to {args.out} using {MODEL}")


if __name__ == "__main__":
    main()
