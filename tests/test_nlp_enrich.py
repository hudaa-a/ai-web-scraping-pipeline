"""Tests du module d'enrichissement, sans charger les modèles Hugging Face."""

import json
from pathlib import Path
from unittest.mock import patch

from nlp.enrich import book_classifier, clean_entities, enrich, enrich_all, extract_entities, text_of


def test_text_of_concatene_titre_et_description():
    record = {"title": "Dune", "description": "A desert planet."}
    assert text_of(record) == "Dune. A desert planet."


def test_book_classifier_absent_si_modele_local_manquant(monkeypatch):
    monkeypatch.setattr("nlp.enrich.BOOK_MODEL", "models/dossier-absent")
    book_classifier.cache_clear()
    try:
        assert book_classifier() is None
    finally:
        book_classifier.cache_clear()


def test_enrich_copie_et_remplit_la_categorie():
    record = {
        "id": "sample-book-00",
        "title": "Dune",
        "description": "A desert planet.",
        "category": None,
        "category_score": None,
        "entities": [],
    }
    entites = [{"text": "Dune", "label": "MISC", "score": 0.91}]
    with patch("nlp.enrich.classify", return_value=("Fiction", 0.87)), patch(
        "nlp.enrich.extract_entities", return_value=entites
    ):
        enrichi = enrich(record)

    assert enrichi is not record
    assert record["category"] is None
    assert enrichi["category"] == "Fiction"
    assert enrichi["category_score"] == 0.87
    assert enrichi["entities"] == entites


def test_enrich_all_conserve_le_nombre_d_enregistrements():
    records = [
        {"id": "sample-book-00", "title": "A", "description": "B"},
        {"id": "sample-quote-00", "title": "C", "description": "D"},
    ]
    with patch("nlp.enrich.classify", return_value=("life", 0.5)), patch(
        "nlp.enrich.extract_entities", return_value=[]
    ):
        enrichis = enrich_all(records)

    assert len(enrichis) == 2
    assert all(item["category"] == "life" for item in enrichis)


def test_main_ecrit_sample_enriched(tmp_path, monkeypatch):
    source = tmp_path / "sample.json"
    source.write_text(
        json.dumps([{"id": "sample-book-00", "title": "A", "description": "B"}]),
        encoding="utf-8",
    )
    monkeypatch.setattr("sys.argv", ["nlp.enrich", str(source)])

    with patch("nlp.enrich.classify", return_value=("Poetry", 0.91)), patch(
        "nlp.enrich.extract_entities", return_value=[]
    ):
        from nlp.enrich import main

        main()

    sortie = Path(tmp_path / "sample_enriched.json")
    data = json.loads(sortie.read_text(encoding="utf-8"))
    assert data[0]["category"] == "Poetry"
    assert data[0]["category_score"] == 0.91
    assert data[0]["entities"] == []


def test_clean_entities_filtre_nettoie_et_dedoublonne():
    bruts = [
        {"word": "London", "entity_group": "LOC", "score": 0.9964},
        {"word": "A", "entity_group": "MISC", "score": 0.99},
        {"word": "BBC", "entity_group": "ORG", "score": 0.72},
        {"word": "Amelia ##Hart", "entity_group": "PER", "score": 0.91},
        {"word": "london", "entity_group": "LOC", "score": 0.88},
        {"word": "Edinburgh", "entity_group": "LOC", "score": 0.8541},
    ]

    assert clean_entities(bruts) == [
        {"text": "London", "label": "LOC", "score": 0.996},
        {"text": "AmeliaHart", "label": "PER", "score": 0.91},
        {"text": "Edinburgh", "label": "LOC", "score": 0.854},
    ]


def test_extract_entities_decoupe_le_texte_en_morceaux():
    texte = "a" * 1500 + "London"
    appels = []

    def faux_ner(morceau):
        appels.append(morceau)
        if "London" in morceau:
            return [{"word": "London", "entity_group": "LOC", "score": 0.99}]
        return []

    with patch("nlp.enrich.ner", return_value=faux_ner):
        entites = extract_entities(texte)

    assert len(appels) == 2
    assert len(appels[0]) == 1500
    assert appels[1] == "London"
    assert entites == [{"text": "London", "label": "LOC", "score": 0.99}]
