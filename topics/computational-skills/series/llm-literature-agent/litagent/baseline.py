#!/usr/bin/env python3
"""Episode 2, route A: the same records, from a dictionary instead of a model.

No API key, no network, no model. The point is twofold: the record shape and
the validator are testable without any AI, and you end up with a baseline that
episode 4 can score the model against.

Its weakness is the lesson: it only knows the names in data/virus_names.json.

Usage (run from the scripts/ folder):
    python3 -m litagent.baseline litagent/data/toy_abstracts.jsonl --out baseline_records.jsonl
"""

import argparse
import json
import re
from pathlib import Path

from litagent.extract import validate

NAMES_FILE = Path(__file__).parent / "data" / "virus_names.json"

# Terms too generic to report when a specific phage is named in the same abstract.
GENERIC = "bacteriophage"

HOSTS = {
    "human": ["human", "humans", "patient", "patients", "children", "child", "infant",
              "infants", "adult", "adults", "neonate", "neonates"],
    "mouse": ["mouse", "mice", "murine"],
    "rat": ["rat", "rats"],
}

SAMPLE_TYPES = [
    "bronchoalveolar lavage", "nasopharyngeal aspirate", "nasopharyngeal swab",
    "nasal swab", "throat swab", "oropharyngeal swab", "sputum", "stool", "faeces",
    "feces", "saliva", "serum", "plasma", "whole blood", "human milk", "breast milk",
    "endotracheal aspirate", "tracheal aspirate", "lung tissue",
]

# Each pattern maps to one of the enum values in extract.METHODS.
METHOD_PATTERNS = [
    (r"\bshotgun metagenomic\w*\b|\bmetagenomic sequencing\b|\bmetagenomes?\b", "shotgun metagenomics"),
    (r"\b16S\b|\bamplicon sequencing\b|\bITS sequencing\b", "amplicon sequencing"),
    (r"\bRNA-?seq\b|\btranscriptomic\w*\b", "RNA-seq"),
    (r"\bRT-?qPCR\b|\bqPCR\b|\bPCR\b|\breal-time PCR\b", "PCR or RT-qPCR"),
    (r"\bcultured?\b|\bculturing\b|\bculture-based\b", "culture"),
]

# "No RSV was detected", "RSV was not detected", "in the absence of RSV".
NEGATION_BEFORE = re.compile(
    r"\b(no|not|neither|nor|without|negative for|absence of|absent|free of|undetectable)\b",
    re.IGNORECASE,
)
NEGATION_AFTER = re.compile(
    r"^\W*(was|were|is|are)?\s*(not|never)\s+(detected|found|identified|observed|present)",
    re.IGNORECASE,
)

SENTENCE = re.compile(r"[^.!?]+[.!?]?")


def load_names(path=NAMES_FILE) -> dict:
    """Canonical name -> surface forms, with the JSON comment key dropped."""
    raw = json.loads(Path(path).read_text())
    return {k: v for k, v in raw.items() if not k.startswith("_")}


def sentences(text: str):
    """(start, end, text) for each sentence, as spans of the original string."""
    return [(m.start(), m.end(), m.group()) for m in SENTENCE.finditer(text) if m.group().strip()]


def _negated(text: str, start: int, end: int) -> bool:
    """Is the match at [start, end) reported as absent?"""
    for s_start, s_end, _ in sentences(text):
        if s_start <= start < s_end:
            before = text[s_start:start]
            after = text[end:s_end]
            return bool(NEGATION_BEFORE.search(before) or NEGATION_AFTER.match(after))
    return False


def find_viruses(text: str, names: dict):
    """Return (canonical names found, the sentence supporting the first one).

    Longest surface form wins, so "Pseudomonas phages" is not also counted as
    the generic "phages". Negated mentions are dropped.
    """
    candidates = sorted(
        ((surface, canonical) for canonical, surfaces in names.items() for surface in surfaces),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )

    found: dict[str, tuple[int, int]] = {}
    claimed: list[tuple[int, int]] = []
    for surface, canonical in candidates:
        for match in re.finditer(rf"\b{re.escape(surface)}\b", text, re.IGNORECASE):
            span = (match.start(), match.end())
            if any(span[0] < c_end and c_start < span[1] for c_start, c_end in claimed):
                continue  # inside a longer name already matched
            claimed.append(span)
            if _negated(text, *span):
                continue
            found.setdefault(canonical, span)

    if len(found) > 1:
        found.pop(GENERIC, None)  # a specific phage was named; drop the generic term

    if not found:
        return [], ""

    ordered = sorted(found.items(), key=lambda item: item[1][0])
    first_span = ordered[0][1]
    evidence = ""
    for s_start, s_end, sentence in sentences(text):
        if s_start <= first_span[0] < s_end:
            evidence = sentence.strip()
            break
    return [canonical for canonical, _ in ordered], evidence


def find_terms(text: str, groups) -> list:
    """Match a {canonical: [surface forms]} mapping or a flat list of terms."""
    if isinstance(groups, dict):
        pairs = ((surface, canonical) for canonical, surfaces in groups.items() for surface in surfaces)
    else:
        pairs = ((term, term) for term in groups)
    out = []
    for surface, canonical in pairs:
        if re.search(rf"\b{re.escape(surface)}\b", text, re.IGNORECASE) and canonical not in out:
            out.append(canonical)
    return out


def find_methods(text: str) -> list:
    out = []
    for pattern, method in METHOD_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE) and method not in out:
            out.append(method)
    return out


def extract_record(paper: dict, names=None) -> dict:
    """Same record shape as litagent.extract, built by rule rather than by model."""
    names = names or load_names()
    text = f"{paper.get('title', '')}. {paper.get('abstract', '')}"
    viruses, evidence = find_viruses(text, names)

    # The evidence must be quotable from the abstract itself, as in episode 2.
    if evidence and evidence not in paper.get("abstract", ""):
        evidence = next(
            (s for _, _, s in sentences(paper.get("abstract", "")) if s.strip() in paper["abstract"]
             and any(v.split()[-1].lower() in s.lower() for v in viruses)),
            "",
        ).strip()

    record = {
        "pmid": paper["pmid"],
        "viruses": viruses,
        "hosts": find_terms(text, HOSTS),
        "sample_types": find_terms(text, SAMPLE_TYPES),
        "methods": find_methods(text),
        "evidence": evidence,
    }
    record["problems"] = validate(record, paper)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("papers", help="JSON Lines file of papers")
    parser.add_argument("--out", default="baseline_records.jsonl")
    parser.add_argument("--names", default=NAMES_FILE)
    args = parser.parse_args()

    names = load_names(args.names)
    with open(args.papers) as fh:
        papers = [json.loads(line) for line in fh if line.strip()]

    with open(args.out, "w") as out:
        for paper in papers:
            record = extract_record(paper, names)
            out.write(json.dumps(record) + "\n")
            flag = "  CHECK: " + "; ".join(record["problems"]) if record["problems"] else ""
            print(f"{record['pmid']:>9}  {', '.join(record['viruses']) or '(none)'}{flag}")
    print(f"wrote {len(papers)} records to {args.out} using {len(names)} known virus names")


if __name__ == "__main__":
    main()
