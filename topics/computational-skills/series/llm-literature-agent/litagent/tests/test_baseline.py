"""Episode 2, route A tests: the rule-based extractor. No key, no network."""

import json
from pathlib import Path

from litagent.baseline import NAMES_FILE, extract_record, find_methods, find_viruses, load_names

NAMES = load_names()


def paper(abstract, title="A study", pmid="T1"):
    return {"pmid": pmid, "title": title, "abstract": abstract}


def test_an_abbreviation_is_expanded_to_the_canonical_name():
    viruses, _ = find_viruses("HRV was detected in 12 of 40 samples.", NAMES)
    assert viruses == ["rhinovirus"]


def test_a_virus_reported_as_absent_is_not_reported_as_found():
    viruses, _ = find_viruses("No RSV was detected in any sample.", NAMES)
    assert viruses == []


def test_negation_after_the_name_is_caught_too():
    viruses, _ = find_viruses("Rotavirus was not detected in any sample.", NAMES)
    assert viruses == []


def test_one_absent_virus_does_not_suppress_a_present_one():
    text = "HRV was detected in 12 of 40 samples. No RSV was detected in any sample."
    viruses, _ = find_viruses(text, NAMES)
    assert viruses == ["rhinovirus"]


def test_a_bacterium_is_not_a_virus():
    viruses, _ = find_viruses("Streptococcus pneumoniae was the most abundant bacterium.", NAMES)
    assert viruses == []


def test_a_specific_phage_suppresses_the_generic_term():
    text = "We assembled three Pseudomonas phages. All three phages carried integrase genes."
    viruses, _ = find_viruses(text, NAMES)
    assert viruses == ["Pseudomonas phage"]


def test_a_generic_phage_mention_alone_still_counts():
    viruses, _ = find_viruses("Bacteriophages dominated the virome.", NAMES)
    assert viruses == ["bacteriophage"]


def test_viruses_come_back_in_the_order_they_appear():
    text = "Influenza A virus and human metapneumovirus were the most common findings."
    viruses, _ = find_viruses(text, NAMES)
    assert viruses == ["influenza A virus", "human metapneumovirus"]


def test_the_evidence_is_the_sentence_that_carried_the_first_hit():
    text = "We sampled 40 children. HRV was detected in 12 of 40 samples."
    _, evidence = find_viruses(text, NAMES)
    assert evidence == "HRV was detected in 12 of 40 samples."


def test_methods_map_onto_the_episode_2_enum():
    assert find_methods("We used shotgun metagenomics.") == ["shotgun metagenomics"]
    assert find_methods("Detected by RT-qPCR.") == ["PCR or RT-qPCR"]
    assert find_methods("16S rRNA amplicon sequencing was performed.") == ["amplicon sequencing"]


def test_a_record_passes_the_episode_2_validator():
    record = extract_record(paper("HRV was detected in 12 of 40 samples by RT-qPCR.",
                                  title="Rhinovirus in bronchoalveolar lavage"))
    assert record["problems"] == []
    assert record["viruses"] == ["rhinovirus"]
    assert record["sample_types"] == ["bronchoalveolar lavage"]
    assert record["methods"] == ["PCR or RT-qPCR"]


def test_a_paper_with_no_viruses_gives_an_empty_list_not_a_guess():
    record = extract_record(paper("Mycoplasma pneumoniae was detected in 9 children by PCR."))
    assert record["viruses"] == []
    assert record["evidence"] == ""
    assert record["problems"] == []


def test_a_name_outside_the_dictionary_is_simply_missed():
    """The whole limitation of this route, stated as a test."""
    record = extract_record(paper("Aichi virus was detected in three infants."))
    assert record["viruses"] == []


def test_hosts_are_recognised_from_ordinary_words():
    record = extract_record(paper("We studied 40 children with cystic fibrosis."))
    assert record["hosts"] == ["human"]


def test_the_shipped_dictionary_is_well_formed():
    raw = json.loads(Path(NAMES_FILE).read_text())
    assert any(k.startswith("_") for k in raw), "keep the _comment key explaining the file"
    for canonical, surfaces in NAMES.items():
        assert isinstance(surfaces, list) and surfaces, canonical
        assert canonical in surfaces or canonical.lower() in [s.lower() for s in surfaces], canonical


def test_every_surface_form_belongs_to_exactly_one_virus():
    seen = {}
    for canonical, surfaces in NAMES.items():
        for surface in surfaces:
            key = surface.lower()
            assert key not in seen, f"{surface} is claimed by {seen.get(key)} and {canonical}"
            seen[key] = canonical
