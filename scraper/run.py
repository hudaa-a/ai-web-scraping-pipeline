"""Orchestration de la collecte brute et du nettoyage."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from scraper.clean import clean
from scraper.quotes_playwright import scrape_quotes

DOSSIER_RAW = Path("data/raw")
FICHIER_LIVRES = DOSSIER_RAW / "books.json"
FICHIER_CITATIONS = DOSSIER_RAW / "quotes.json"
FICHIER_CLEAN = Path("data/clean.json")


def _ecrire_json(chemin, donnees):
    """Écrit un fichier JSON en UTF-8, lisible et sans échappement ASCII."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, indent=2)


def _lire_json(chemin):
    """Lit un fichier JSON et renvoie une liste, ou [] si le fichier est absent."""
    if not chemin.exists():
        return []
    with chemin.open(encoding="utf-8") as fichier:
        return json.load(fichier)


def scrape_all():
    """Lance le spider des livres, puis le scraper Playwright des citations."""
    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    # Scrapy ne peut pas redémarrer son moteur dans le même processus
    subprocess.run(
        [
            sys.executable,
            "-m",
            "scrapy",
            "runspider",
            "scraper/books_spider.py",
            "-O",
            "data/raw/books.json",
        ],
        check=True,
    )
    citations = scrape_quotes()
    _ecrire_json(FICHIER_CITATIONS, citations)


def load_raw():
    """Lit les JSON bruts des livres et des citations s'ils existent."""
    return _lire_json(FICHIER_LIVRES) + _lire_json(FICHIER_CITATIONS)


def scrape_and_clean(skip_scrape=False):
    """Collecte (sauf skip_scrape), nettoie, écrit data/clean.json et renvoie les enregistrements."""
    if not skip_scrape:
        scrape_all()
    enregistrements = clean(load_raw())
    _ecrire_json(FICHIER_CLEAN, enregistrements)
    return enregistrements


def main():
    """Point d'entrée : python -m scraper.run [--skip-scrape]."""
    parser = argparse.ArgumentParser(description="Collecte et nettoyage des livres et citations")
    parser.add_argument(
        "--skip-scrape",
        action="store_true",
        help="Réutilise data/raw/*.json sans relancer les scrapers",
    )
    args = parser.parse_args()
    enregistrements = scrape_and_clean(skip_scrape=args.skip_scrape)
    print(len(enregistrements))


if __name__ == "__main__":
    main()
