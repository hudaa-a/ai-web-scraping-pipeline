"""Pipeline complet : collecte, enrichissement NLP, puis stockage et API."""

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from api.store import finish_run, save_records, start_run
from nlp.enrich import enrich_all
from scraper.run import scrape_and_clean

FICHIER_CLEAN = Path("data/clean.json")
FICHIER_ENRICHED = Path("data/enriched.json")


def run(skip_scrape=False, limit=None, sources=None, url=None):
    """Enchaîne les étapes du pipeline et renvoie les enregistrements."""
    debut = time.perf_counter()
    run_id = start_run()

    try:
        # Étape 1 (Sabrine)
        print("1/3 Collecte et nettoyage")
        if skip_scrape and FICHIER_CLEAN.exists() and sources is None and url is None:
            with FICHIER_CLEAN.open(encoding="utf-8") as fichier:
                enregistrements = json.load(fichier)
        else:
            enregistrements = scrape_and_clean(
                sources=sources,
                skip_scrape=skip_scrape,
                url=url,
            )

        if limit is not None:
            enregistrements = enregistrements[:limit]

        # Étape 2 (Rania) : uniquement les enregistrements renvoyés par l'étape 1.
        print(f"2/3 Enrichissement IA de {len(enregistrements)} enregistrements")
        enregistrements = enrich_all(enregistrements)
        comptes = Counter(record.get("type") for record in enregistrements)
        print(
            "Types enrichis : "
            + ", ".join(f"{typ}={n}" for typ, n in sorted(comptes.items(), key=lambda item: str(item[0])))
        )
        FICHIER_ENRICHED.write_text(
            json.dumps(enregistrements, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # Étape 3 (Huda) : uniquement les enregistrements enrichis de ce lancement.
        print("3/3 Stockage dans PostgreSQL")
        nombre = save_records(enregistrements)

        duree = round(time.perf_counter() - debut, 2)
        finish_run(run_id, "success", nombre, duree)
        print(f"Durée totale : {duree} s")
        return enregistrements
    except Exception as erreur:
        finish_run(run_id, "failed", message=str(erreur)[:500])
        raise


def main():
    """Point d'entrée : python pipeline.py [--skip-scrape] [--limit N]."""
    parser = argparse.ArgumentParser(description="Pipeline de scraping, NLP et stockage")
    parser.add_argument(
        "--skip-scrape",
        action="store_true",
        help="Réutilise data/clean.json s'il existe, sans relancer les scrapers",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Ne garder que les N premiers enregistrements",
    )
    parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        help="Clé d'une source à collecter (répétable)",
    )
    parser.add_argument(
        "--url",
        default=None,
        help="Adresse d'une page publique à collecter comme article",
    )
    args = parser.parse_args()
    run(
        skip_scrape=args.skip_scrape,
        limit=args.limit,
        sources=args.sources,
        url=args.url,
    )


if __name__ == "__main__":
    main()
