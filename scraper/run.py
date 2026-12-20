"""Orchestration de la collecte brute et du nettoyage."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from scraper.clean import clean, make_id
from scraper.generic import scrape_url
from scraper.products_static import scrape_products
from scraper.quotes_playwright import scrape_quotes
from scraper.quotes_static import scrape_quotes_api, scrape_quotes_html
from scraper.sources import DEFAULT_SOURCES, get_source, list_sources

DOSSIER_RAW = Path("data/raw")
FICHIER_CLEAN = Path("data/clean.json")
# Anciens noms de fichiers, encore lus pour les 2 sources d'origine
ANCIENS_FICHIERS = {
    "books_all": DOSSIER_RAW / "books.json",
    "quotes_js": DOSSIER_RAW / "quotes.json",
}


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


def _fichier_raw(cle):
    """Chemin du JSON brut d'une source : data/raw/<cle>.json."""
    return DOSSIER_RAW / f"{cle}.json"


def _charger_raw_source(cle):
    """Lit data/raw/<cle>.json, ou l'ancien books.json / quotes.json si besoin."""
    chemin = _fichier_raw(cle)
    if chemin.exists():
        return _lire_json(chemin)
    ancien = ANCIENS_FICHIERS.get(cle)
    if ancien is not None:
        return _lire_json(ancien)
    return []


def scrape_source(cle):
    """Lance le scraper d'une source et écrit data/raw/<cle>.json."""
    source = get_source(cle)
    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    sortie = _fichier_raw(cle)
    nom_scraper = source["scraper"]

    if nom_scraper == "books_scrapy":
        # Scrapy ne peut pas redémarrer son moteur dans le même processus
        subprocess.run(
            [
                sys.executable,
                "-m",
                "scrapy",
                "runspider",
                "scraper/books_spider.py",
                "-a",
                f"start_url={source['url']}",
                "-a",
                f"max_pages={source['max_pages']}",
                "-O",
                str(sortie).replace("\\", "/"),
            ],
            check=True,
        )
        return _lire_json(sortie)

    if nom_scraper == "quotes_playwright":
        enregistrements = scrape_quotes(
            start_url=source["url"],
            max_pages=source["max_pages"],
        )
    elif nom_scraper == "quotes_html":
        enregistrements = scrape_quotes_html(source["url"], source["max_pages"])
    elif nom_scraper == "quotes_api":
        enregistrements = scrape_quotes_api(source["url"], source["max_pages"])
    elif nom_scraper == "products_html":
        enregistrements = scrape_products(source["url"])
    else:
        raise ValueError(f"Scraper inconnu pour {cle} : {nom_scraper}")

    _ecrire_json(sortie, enregistrements)
    return enregistrements


def _fusionner_par_id(anciens, nouveaux):
    """Fusionne deux listes : un nouvel enregistrement remplace l'ancien de même id."""
    par_id = {}
    ordre = []
    for item in anciens + nouveaux:
        identifiant = item.get("id")
        if identifiant not in par_id:
            ordre.append(identifiant)
        par_id[identifiant] = item
    return [par_id[identifiant] for identifiant in ordre]


def _traiter_url(url, skip_scrape):
    """Collecte une URL libre, la nettoie et la fusionne dans data/clean.json."""
    identifiant = make_id(url)
    chemin = DOSSIER_RAW / f"url_{identifiant}.json"
    if skip_scrape and chemin.exists():
        bruts = _lire_json(chemin)
    else:
        bruts = scrape_url(url)
        _ecrire_json(chemin, bruts)
    return clean(bruts)


def scrape_and_clean(sources=None, skip_scrape=False, url=None):
    """Collecte les sources choisies, nettoie, fusionne data/clean.json et renvoie ces enregistrements."""
    if url:
        choisis = _traiter_url(url, skip_scrape)
        anciens = _lire_json(FICHIER_CLEAN) if FICHIER_CLEAN.exists() else []
        _ecrire_json(FICHIER_CLEAN, _fusionner_par_id(anciens, choisis))
        return choisis

    if sources is None:
        sources = list(DEFAULT_SOURCES)

    if not skip_scrape:
        for cle in sources:
            scrape_source(cle)

    choisis = []
    for cle in sources:
        choisis.extend(clean(_charger_raw_source(cle)))

    anciens = _lire_json(FICHIER_CLEAN) if FICHIER_CLEAN.exists() else []
    _ecrire_json(FICHIER_CLEAN, _fusionner_par_id(anciens, choisis))
    return choisis


def _afficher_sources():
    """Affiche la clé, le site, la page et la technique de chaque source."""
    for source in list_sources():
        print(
            f"{source['key']}\t{source['site']}\t{source['label']}\t{source['technique']}"
        )


def main():
    """Point d'entrée : python -m scraper.run [--source CLE] [--list] [--skip-scrape]."""
    parser = argparse.ArgumentParser(
        description="Collecte et nettoyage des sources du catalogue"
    )
    parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        help="Clé d'une source à collecter (répétable)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Affiche les sources disponibles puis quitte",
    )
    parser.add_argument(
        "--skip-scrape",
        action="store_true",
        help="Réutilise data/raw/*.json sans relancer les scrapers",
    )
    parser.add_argument(
        "--url",
        default=None,
        help="Adresse d'une page publique à collecter comme article",
    )
    args = parser.parse_args()

    if args.list:
        _afficher_sources()
        return

    enregistrements = scrape_and_clean(
        sources=args.sources,
        skip_scrape=args.skip_scrape,
        url=args.url,
    )
    print(len(enregistrements))


if __name__ == "__main__":
    main()
