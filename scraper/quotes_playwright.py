"""Collecte des citations rendues en JavaScript sur https://quotes.toscrape.com/js/."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from playwright.sync_api import sync_playwright

URL_DEPART = "https://quotes.toscrape.com/js/"
URL_ROBOTS = "https://quotes.toscrape.com/robots.txt"
USER_AGENT = "ai-web-scraping-pipeline (projet etudiant)"
# Guillemets typographiques autour du texte de chaque citation
GUILLEMET_OUVRANT = "\u201c"
GUILLEMET_FERMANT = "\u201d"


def _verifier_robots(url):
    """Lit robots.txt et lève une erreur si l'URL est interdite."""
    parser = RobotFileParser()
    parser.set_url(URL_ROBOTS)
    parser.read()
    if not parser.can_fetch(USER_AGENT, url):
        raise PermissionError(f"robots.txt interdit le scraping de {url}")


def _sans_guillemets(texte):
    """Retire les guillemets typographiques en début et fin de citation."""
    texte = texte.strip()
    if texte.startswith(GUILLEMET_OUVRANT):
        texte = texte[len(GUILLEMET_OUVRANT) :]
    if texte.endswith(GUILLEMET_FERMANT):
        texte = texte[: -len(GUILLEMET_FERMANT)]
    return texte


def scrape_quotes(start_url="https://quotes.toscrape.com/js/", max_pages=10, delay=0.5):
    """Parcourt les pages JS et renvoie les enregistrements bruts des citations."""
    _verifier_robots(start_url)

    citations = []
    url_page = start_url
    pages_vues = 0

    with sync_playwright() as playwright:
        # Chromium sans interface graphique, avec le User-Agent du projet
        navigateur = playwright.chromium.launch(headless=True)
        contexte = navigateur.new_context(user_agent=USER_AGENT)
        page = contexte.new_page()

        while url_page and pages_vues < max_pages:
            _verifier_robots(url_page)
            page.goto(url_page)
            # Attend que le JavaScript ait injecté au moins une citation
            page.wait_for_selector("div.quote")

            url_actuelle = page.url
            # Chaque bloc div.quote contient une citation, un auteur et des tags
            for index, bloc in enumerate(page.query_selector_all("div.quote")):
                # Texte de la citation, sans les guillemets typographiques
                texte = _sans_guillemets(bloc.query_selector("span.text").inner_text())
                # Nom de l'auteur
                auteur = bloc.query_selector("small.author").inner_text()
                # Tags associés à la citation
                tags = [tag.inner_text() for tag in bloc.query_selector_all("a.tag")]

                citations.append(
                    {
                        "url": f"{url_actuelle}#quote-{index}",
                        "source": "quotes.toscrape.com",
                        "type": "quote",
                        "title": texte[:60],
                        "description": texte,
                        "price_raw": None,
                        "rating_raw": None,
                        "availability_raw": None,
                        "author": auteur,
                        "site_category": tags[0] if tags else None,
                        "tags": tags,
                        "published_date": None,
                        "scraped_at": datetime.now(timezone.utc).isoformat(),
                    }
                )

            pages_vues += 1
            # Pagination : le lien "Next", absent sur la dernière page
            lien_suivant = page.query_selector("li.next a")
            if lien_suivant and pages_vues < max_pages:
                href = lien_suivant.get_attribute("href")
                url_page = urljoin(url_actuelle, href)
                time.sleep(delay)
            else:
                url_page = None

        navigateur.close()

    return citations


if __name__ == "__main__":
    resultats = scrape_quotes()
    dossier = Path("data/raw")
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / "quotes.json"
    with chemin.open("w", encoding="utf-8") as fichier:
        json.dump(resultats, fichier, ensure_ascii=False, indent=2)
    print(len(resultats))
