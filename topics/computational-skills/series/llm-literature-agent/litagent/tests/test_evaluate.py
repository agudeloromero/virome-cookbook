"""Episode 4 tests: the scorer."""

import json
from pathlib import Path

from litagent.evaluate import load_jsonl, normalise, score

DATA = Path(__file__).resolve().parents[1] / "litagent" / "data"
if not DATA.exists():  # when run from inside the package directory
    DATA = Path(__file__).resolve().parent.parent / "data"

SYNONYMS = json.loads((DATA / "synonyms.json").read_text())


def test_synonyms_fold_abbreviations():
    assert normalise("HRV", SYNONYMS) == "rhinovirus"
    assert normalise("  RSV ", SYNONYMS) == "respiratory syncytial virus"


def test_an_unknown_name_is_just_lower_cased():
    assert normalise("Torque Teno Virus", SYNONYMS) == "torque teno virus"


def test_a_perfect_prediction_scores_one():
    gold = {"P1": {"pmid": "P1", "viruses": ["rhinovirus"]}}
    pred = {"P1": {"pmid": "P1", "viruses": ["HRV"]}}
    totals, _ = score(gold, pred, SYNONYMS)
    assert (totals["tp"], totals["fp"], totals["fn"]) == (1, 0, 0)
    assert totals["precision"] == 1.0 and totals["recall"] == 1.0


def test_a_bacterium_in_the_virus_list_is_a_false_positive():
    gold = {"P1": {"pmid": "P1", "viruses": ["influenza A virus"]}}
    pred = {"P1": {"pmid": "P1", "viruses": ["influenza A virus", "Streptococcus pneumoniae"]}}
    totals, _ = score(gold, pred, SYNONYMS)
    assert (totals["tp"], totals["fp"], totals["fn"]) == (1, 1, 0)
    assert totals["precision"] == 0.5


def test_a_missed_virus_is_a_false_negative():
    gold = {"P1": {"pmid": "P1", "viruses": ["crAss-like phage", "enterovirus"]}}
    pred = {"P1": {"pmid": "P1", "viruses": ["crAss-like phages"]}}
    totals, _ = score(gold, pred, SYNONYMS)
    assert (totals["tp"], totals["fp"], totals["fn"]) == (1, 0, 1)
    assert totals["recall"] == 0.5


def test_a_paper_the_model_skipped_counts_against_recall():
    gold = {"P1": {"pmid": "P1", "viruses": ["rhinovirus"]}}
    totals, _ = score(gold, {}, SYNONYMS)
    assert (totals["tp"], totals["fn"]) == (0, 1)
    assert totals["precision"] == 0.0


def test_an_empty_gold_list_can_only_be_got_wrong_by_adding_something():
    gold = {"P5": {"pmid": "P5", "viruses": []}}
    clean, _ = score(gold, {"P5": {"pmid": "P5", "viruses": []}}, SYNONYMS)
    assert (clean["tp"], clean["fp"], clean["fn"]) == (0, 0, 0)
    noisy, _ = score(gold, {"P5": {"pmid": "P5", "viruses": ["Mycoplasma pneumoniae"]}}, SYNONYMS)
    assert noisy["fp"] == 1


def test_the_per_paper_rows_say_which_names_went_wrong():
    gold = {"P1": {"pmid": "P1", "viruses": ["rhinovirus", "enterovirus"]}}
    pred = {"P1": {"pmid": "P1", "viruses": ["HRV", "RSV"]}}
    _, rows = score(gold, pred, SYNONYMS)
    pmid, hit, extra, miss = rows[0]
    assert (pmid, hit) == ("P1", ["rhinovirus"])
    assert extra == ["respiratory syncytial virus"]
    assert miss == ["enterovirus"]


def test_the_shipped_toy_files_load_and_line_up():
    gold = load_jsonl(DATA / "toy_gold.jsonl")
    abstracts = load_jsonl(DATA / "toy_abstracts.jsonl")
    assert set(gold) == set(abstracts)
    assert len(gold) == 6
