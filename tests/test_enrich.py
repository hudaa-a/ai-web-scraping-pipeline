"""Tests de clean_entities et de enrich sur un enregistrement d'exemple."""

import json
from pathlib import Path

from nlp.enrich import clean_entities, enrich


def test_clean_entities_garde_seulement_london():
    """Sans modèle : doublon, mot trop court et score trop bas sont écartés."""
    bruts = [
        {"word": "London", "entity_group": "LOC", "score": 0.99},
        {"word": "london", "entity_group": "LOC", "score": 0.95},
        {"word": "A", "entity_group": "MISC", "score": 0.99},
        {"word": "BBC", "entity_group": "ORG", "score": 0.40},
    ]

    resultat = clean_entities(bruts)

    assert len(resultat) == 1
    assert resultat[0]["text"] == "London"
    assert resultat[0]["label"] == "LOC"


def test_enrich_premier_enregistrement_sample():
    """Le premier livre d'exemple reçoit une catégorie, un score et au moins un lieu."""
    records = json.loads(Path("data/sample.json").read_text(encoding="utf-8"))
    record = records[0]

    enrichi = enrich(record)

    assert enrichi["category"]
    assert 0 <= enrichi["category_score"] <= 1
    assert any(entite["label"] == "LOC" for entite in enrichi["entities"])
    assert enrichi["url"] == record["url"]
