#!/usr/bin/env python3
"""Episode 4: score extracted virus lists against answers you know.

Precision: of the viruses the model reported, how many were right.
Recall:    of the viruses that were really there, how many it found.

Names are lower-cased and mapped through data/synonyms.json first, so
"HRV" and "rhinovirus" count as the same answer.

Usage (run from the scripts/ folder):
    python3 -m litagent.evaluate litagent/data/toy_gold.jsonl records.jsonl
"""

import argparse
import json
from pathlib import Path

DEFAULT_SYNONYMS = Path(__file__).parent / "data" / "synonyms.json"


def load_jsonl(path) -> dict:
    """Read JSON Lines into a dict keyed by pmid."""
    with open(path) as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    return {row["pmid"]: row for row in rows}


def normalise(name: str, synonyms: dict) -> str:
    key = " ".join(name.lower().split())
    return synonyms.get(key, key)


def score(gold: dict, pred: dict, synonyms: dict, field: str = "viruses"):
    """Compare one list field paper by paper. Returns totals and per-paper rows."""
    tp = fp = fn = 0
    rows = []
    for pmid, truth in gold.items():
        g = {normalise(v, synonyms) for v in truth[field]}
        p = {normalise(v, synonyms) for v in pred.get(pmid, {}).get(field, [])}
        tp += len(g & p)
        fp += len(p - g)
        fn += len(g - p)
        rows.append((pmid, sorted(g & p), sorted(p - g), sorted(g - p)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall}, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("gold", help="JSON Lines with the right answers")
    parser.add_argument("pred", help="JSON Lines from extract.py")
    parser.add_argument("--synonyms", default=DEFAULT_SYNONYMS)
    args = parser.parse_args()

    synonyms = json.loads(Path(args.synonyms).read_text())
    totals, rows = score(load_jsonl(args.gold), load_jsonl(args.pred), synonyms)

    print(f"{'pmid':8}  {'correct':32}  {'wrong (FP)':28}  missed (FN)")
    for pmid, hit, extra, miss in rows:
        print(f"{pmid:8}  {', '.join(hit) or '-':32}  {', '.join(extra) or '-':28}  {', '.join(miss) or '-'}")
    print(f"\nTP {totals['tp']}  FP {totals['fp']}  FN {totals['fn']}")
    print(f"precision {totals['precision']:.2f}  recall {totals['recall']:.2f}")


if __name__ == "__main__":
    main()
