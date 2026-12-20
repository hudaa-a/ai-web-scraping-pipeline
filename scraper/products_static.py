"""Collecte des fiches produits allinone de webscraper.io."""

from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "ai-web-scraping-pipeline (projet etudiant)"
TIMEOUT = 15
SOURCE = "webscraper.io"


def _verifier_robots(url):
    """Lit robots.txt et lève PermissionError si l'URL est interdite."""
    parties = urlparse(url)
    parser = RobotFileParser()
    parser.set_url(f"{parties.scheme}://{parties.netloc}/robots.txt")
    parser.read()
    if not parser.can_fetch(USER_AGENT, url):
        raise PermissionError(f"robots.txt interdit le scraping de {url}")


def _lien_interdit(url):
    """True si l'adresse est une pagination ou une fiche produit interdite."""
    return "?page=" in url or "/test-sites/product/" in url


def _texte(noeud):
    """Renvoie le texte d'un nœud, ou None s'il est absent."""
    if noeud is None:
        return None
    texte = " ".join(noeud.get_text(" ", strip=True).split())
    return texte or None


def parse_html(html, url):
    """Extrait les produits d'une page HTML déjà téléchargée."""
    soup = BeautifulSoup(html, "html.parser")
    # Cartes produit : div.thumbnail, sinon div.card
    cartes = soup.select("div.thumbnail") or soup.select("div.card")
    if not cartes:
        raise RuntimeError(
            "Aucune carte produit trouvée. Début du HTML :\n" + html[:500]
        )

    # Dernière partie de l'adresse : laptops, tablets ou touch
    site_category = urlparse(url).path.rstrip("/").split("/")[-1]
    produits = []

    for carte in cartes:
        # Nom complet dans l'attribut title ; le href sert seulement d'url
        lien = carte.select_one("a.title")
        titre = lien.get("title") if lien else None
        href = lien.get("href") if lien else None
        url_produit = urljoin(url, href) if href else None

        # Prix affiché, ex. "$416.99"
        prix = _texte(carte.select_one("h4.price"))
        # Note entière 1 à 5 dans data-rating
        bloc_note = carte.select_one("p[data-rating]")
        note = None
        if bloc_note and bloc_note.get("data-rating"):
            note = int(bloc_note.get("data-rating"))

        # Nombre d'avis, ex. "14 reviews"
        avis = _texte(carte.select_one("p.review-count"))
        tags = [avis] if avis else []

        produits.append(
            {
                "url": url_produit,
                "source": SOURCE,
                "type": "product",
                "title": titre,
                "description": _texte(carte.select_one("p.description")),
                "price_raw": prix,
                "rating_raw": note,
                "availability_raw": None,
                "author": None,
                "site_category": site_category,
                "tags": tags,
                "published_date": None,
                "scraped_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    return produits


def scrape_products(start_url):
    """Lit une seule page allinone et renvoie les produits bruts."""
    if _lien_interdit(start_url):
        raise PermissionError(f"Adresse interdite : {start_url}")

    _verifier_robots(start_url)
    reponse = requests.get(
        start_url,
        headers={"User-Agent": USER_AGENT},
        timeout=TIMEOUT,
    )
    reponse.raise_for_status()
    return parse_html(reponse.text, reponse.url)
