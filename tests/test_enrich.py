"""Tests de clean_entities et de enrich sur un enregistrement d'exemple."""

import json
from pathlib import Path

import pytest

from nlp.enrich import classify, clean_entities, enrich
from nlp.labels import PRODUCT_USES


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


@pytest.mark.slow
def test_enrich_premier_enregistrement_sample():
    """Le premier livre d'exemple reçoit une catégorie, un score et au moins un lieu."""
    records = json.loads(Path("data/sample.json").read_text(encoding="utf-8"))
    record = records[0]

    enrichi = enrich(record)

    assert enrichi["category"]
    assert 0 <= enrichi["category_score"] <= 1
    assert any(entite["label"] == "LOC" for entite in enrichi["entities"])
    assert enrichi["url"] == record["url"]


def test_classify_produit_utilise_zero_shot(monkeypatch):
    """Un produit est classé en zero-shot sur PRODUCT_USES, sans charger le modèle."""
    appels = {}

    def faux_zero_shot():
        def predire(texte, candidate_labels):
            appels["texte"] = texte
            appels["labels"] = candidate_labels
            return {"labels": ["gaming"], "scores": [0.88]}

        return predire

    monkeypatch.setattr("nlp.enrich.zero_shot", faux_zero_shot)

    record = {
        "type": "product",
        "title": "Aero 15",
        "description": "A lightweight laptop for gaming and travel.",
    }
    label, score = classify(record)

    assert label == "gaming"
    assert score == 0.88
    assert appels["labels"] == PRODUCT_USES
    assert "Aero 15" in appels["texte"]
