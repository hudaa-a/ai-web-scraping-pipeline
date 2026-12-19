"""Enrichit les enregistrements avec une catégorie prédite par un modèle Hugging Face."""

import copy
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from nlp.labels import FALLBACK_BOOK_GENRES, QUOTE_THEMES

load_dotenv()

# Chemin local du classifieur de livres, ou identifiant Hugging Face.
BOOK_MODEL = os.getenv("BOOK_MODEL", "models/book-classifier")
ZERO_SHOT_MODEL = "valhalla/distilbart-mnli-12-3"


def _chemin_local_absent(modele):
    """Indique si BOOK_MODEL pointe vers un dossier models/ encore absent."""
    chemin = modele.replace("\\", "/")
    return chemin.startswith("models/") and not Path(modele).exists()


@lru_cache(maxsize=1)
def book_classifier():
    """Charge le pipeline de classification de livres une seule fois.

    Renvoie None si le modèle local models/... n'existe pas encore.
    """
    if _chemin_local_absent(BOOK_MODEL):
        return None
    from transformers import pipeline

    return pipeline("text-classification", model=BOOK_MODEL)


@lru_cache(maxsize=1)
def zero_shot():
    """Charge le pipeline zero-shot une seule fois."""
    from transformers import pipeline

    return pipeline("zero-shot-classification", model=ZERO_SHOT_MODEL)


def text_of(record):
    """Construit le texte à classer : titre, puis description."""
    titre = record.get("title") or ""
    description = record.get("description") or ""
    return titre + ". " + description


def classify(record):
    """Prédit (label, score) pour un livre ou une citation."""
    texte = text_of(record)

    # Le modèle fine-tuné sert uniquement aux livres, s'il est déjà entraîné.
    if record.get("type") == "book":
        classifieur = book_classifier()
        if classifieur is not None:
            resultat = classifieur(texte, truncation=True, max_length=256)[0]
            return resultat["label"], float(resultat["score"])
        labels = FALLBACK_BOOK_GENRES
    else:
        labels = QUOTE_THEMES

    # Repli zero-shot : le texte est limité à 1000 caractères.
    resultat = zero_shot()(texte[:1000], candidate_labels=labels)
    return resultat["labels"][0], float(resultat["scores"][0])


def enrich(record):
    """Renvoie une copie du record avec category et category_score remplis."""
    copie = copy.deepcopy(record)
    label, score = classify(record)
    copie["category"] = label
    copie["category_score"] = score
    # Les entités nommées seront ajoutées dans une étape suivante.
    copie["entities"] = []
    return copie


def enrich_all(records):
    """Enrichit tous les enregistrements et affiche la progression tous les 50."""
    enrichis = []
    total = len(records)
    for i, record in enumerate(records, start=1):
        enrichis.append(enrich(record))
        if i % 50 == 0 or i == total:
            print(f"Progression : {i}/{total} enregistrements enrichis")
    return enrichis


def main():
    """Lit un JSON d'enregistrements et écrit le fichier *_enriched.json."""
    if len(sys.argv) < 2:
        print("Usage : python -m nlp.enrich data/sample.json")
        sys.exit(1)

    chemin = Path(sys.argv[1])
    records = json.loads(chemin.read_text(encoding="utf-8"))
    enrichis = enrich_all(records)
    sortie = chemin.with_name(chemin.stem + "_enriched.json")
    sortie.write_text(
        json.dumps(enrichis, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{len(enrichis)} enregistrements écrits dans {sortie}")


if __name__ == "__main__":
    main()
