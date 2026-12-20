"""Enrichit les enregistrements avec une catégorie et des entités nommées."""

import copy
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from nlp.labels import ARTICLE_TOPICS, FALLBACK_BOOK_GENRES, PRODUCT_USES, QUOTE_THEMES

load_dotenv()

# Chemin local du classifieur de livres, ou identifiant Hugging Face.
BOOK_MODEL = os.getenv("BOOK_MODEL", "models/book-classifier")
ZERO_SHOT_MODEL = "valhalla/distilbart-mnli-12-3"
NER_MODEL = "dslim/bert-base-NER"
NER_CHUNK_SIZE = 1500
NER_MIN_SCORE = 0.80
NER_MAX_ENTITIES = 30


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


@lru_cache(maxsize=1)
def ner():
    """Charge le pipeline NER une seule fois."""
    from transformers import pipeline

    return pipeline("ner", model=NER_MODEL, aggregation_strategy="simple")


def clean_entities(raw):
    """Garde les entités fiables, nettoie les sous-mots et dédoublonne."""
    propres = []
    vus = set()
    for entite in raw:
        score = float(entite.get("score", 0))
        if score < NER_MIN_SCORE:
            continue

        # Recolle les sous-mots BERT du type " ##".
        texte = (entite.get("word") or "").replace(" ##", "").strip()
        if len(texte) < 2:
            continue

        label = entite.get("entity_group")
        cle = (texte.lower(), label)
        if cle in vus:
            continue
        vus.add(cle)
        propres.append(
            {
                "text": texte,
                "label": label,
                "score": round(score, 3),
            }
        )
    return propres


def extract_entities(text):
    """Extrait les entités d'un texte, découpé en morceaux de 1500 caractères."""
    if not text:
        return []

    # BERT lit au maximum 512 tokens : on découpe le texte avant la NER.
    bruts = []
    for debut in range(0, len(text), NER_CHUNK_SIZE):
        morceau = text[debut : debut + NER_CHUNK_SIZE]
        bruts.extend(ner()(morceau))
    propres = clean_entities(bruts)
    # On garde au plus les 30 entités au meilleur score.
    propres.sort(key=lambda entite: entite["score"], reverse=True)
    return propres[:NER_MAX_ENTITIES]


def text_of(record):
    """Construit le texte à classer : titre, puis description."""
    titre = record.get("title") or ""
    description = record.get("description") or ""
    return titre + ". " + description


def classify(record):
    """Prédit (label, score) pour un livre, une citation, un produit ou un article."""
    texte = text_of(record)
    type_record = record.get("type")

    # Le modèle fine-tuné sert uniquement aux livres, s'il est déjà entraîné.
    if type_record == "book":
        classifieur = book_classifier()
        if classifieur is not None:
            resultat = classifieur(texte, truncation=True, max_length=256)[0]
            return resultat["label"], float(resultat["score"])
        labels = FALLBACK_BOOK_GENRES
        texte = texte[:1000]
    elif type_record == "quote":
        labels = QUOTE_THEMES
        texte = texte[:1000]
    elif type_record == "product":
        labels = PRODUCT_USES
        texte = texte[:1000]
    elif type_record == "article":
        # Pour un article : le titre et les 1000 premiers caractères du texte.
        labels = ARTICLE_TOPICS
        titre = record.get("title") or ""
        texte = titre + ". " + (record.get("description") or "")[:1000]
    else:
        raise ValueError(f"Type d'enregistrement inconnu : {type_record}")

    resultat = zero_shot()(texte, candidate_labels=labels)
    return resultat["labels"][0], float(resultat["scores"][0])


def enrich(record):
    """Renvoie une copie du record avec category, category_score et entities remplis."""
    copie = copy.deepcopy(record)
    label, score = classify(record)
    copie["category"] = label
    copie["category_score"] = score
    # La NER s'applique au texte complet, déjà découpé en morceaux de 1500 caractères.
    copie["entities"] = extract_entities(copie.get("description") or "")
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
