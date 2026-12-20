"""Collecte des citations HTML et de l'API JSON de quotes.toscrape.com."""

import time
from datetime import datetime, timezone
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = (
    "ai-web-scraping-pipeline/1.0 "
    "(projet etudiant; https://github.com/hudaa-a/ai-web-scraping-pipeline)"
)
PAUSE = 0.5
TIMEOUT = 15
# Guillemets typographiques autour du texte de chaque citation
GUILLEMET_OUVRANT = "\u201c"
GUILLEMET_FERMANT = "\u201d"


def _verifier_robots(url):
    """Lit robots.txt avec le User-Agent du projet et refuse si l'URL est interdite."""
    parties = urlparse(url)
    url_robots = f"{parties.scheme}://{parties.netloc}/robots.txt"
    try:
        reponse = requests.get(
            url_robots,
            headers={"User-Agent": USER_AGENT},
            timeout=10,
        )
    except requests.RequestException as erreur:
        raise PermissionError(
            f"Impossible de lire robots.txt pour {url}"
        ) from erreur

    parser = RobotFileParser()
    parser.set_url(url_robots)
    if reponse.status_code == 200:
        parser.parse(reponse.text.splitlines())
    elif reponse.status_code in (404, 410):
        # Pas de robots.txt : tout est autorisé
        parser.allow_all = True
    elif reponse.status_code in (401, 403):
        raise PermissionError(
            f"robots.txt inaccessible ({reponse.status_code}) pour {url}"
        )
    else:
        raise PermissionError(
            f"Lecture de robots.txt impossible ({reponse.status_code}) pour {url}"
        )

    if not parser.can_fetch(USER_AGENT, url):
        raise PermissionError(f"robots.txt interdit le scraping de {url}")


def _telecharger(url):
    """Vérifie robots.txt puis télécharge une page avec le User-Agent du projet."""
    _verifier_robots(url)
    reponse = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=TIMEOUT,
    )
    reponse.raise_for_status()
    return reponse


def _sans_guillemets(texte):
    """Retire les guillemets typographiques en début et fin de citation."""
    texte = (texte or "").strip()
    if texte.startswith(GUILLEMET_OUVRANT):
        texte = texte[len(GUILLEMET_OUVRANT) :]
    if texte.endswith(GUILLEMET_FERMANT):
        texte = texte[: -len(GUILLEMET_FERMANT)]
    return texte


def _enregistrement(url, texte, auteur, tags):
    """Construit un enregistrement brut avec les mêmes clés que quotes_playwright."""
    return {
        "url": url,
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


def parse_html(html, url):
    """Extrait les citations d'une page HTML déjà téléchargée."""
    soup = BeautifulSoup(html, "html.parser")
    citations = []
    # Chaque bloc div.quote contient le texte, l'auteur et les tags
    for index, bloc in enumerate(soup.select("div.quote")):
        texte = _sans_guillemets(bloc.select_one("span.text").get_text())
        auteur = bloc.select_one("small.author").get_text(strip=True)
        tags = [tag.get_text(strip=True) for tag in bloc.select("a.tag")]
        citations.append(
            _enregistrement(
                f"{url}#quote-{index}",
                texte,
                auteur,
                tags,
            )
        )
    return citations


def scrape_quotes_html(start_url, max_pages):
    """Lit les pages HTML (accueil ou /tag/<tag>/) et renvoie les citations brutes."""
    citations = []
    url_page = start_url
    pages_vues = 0

    while url_page and pages_vues < max_pages:
        reponse = _telecharger(url_page)
        soup = BeautifulSoup(reponse.text, "html.parser")
        url_actuelle = reponse.url
        citations.extend(parse_html(reponse.text, url_actuelle))

        pages_vues += 1
        # Pagination : le lien Next, y compris sur les pages de tag
        lien_suivant = soup.select_one("li.next a")
        if lien_suivant and pages_vues < max_pages:
            url_page = urljoin(url_actuelle, lien_suivant.get("href"))
            time.sleep(PAUSE)
        else:
            url_page = None

    return citations


def scrape_quotes_api(start_url, max_pages):
    """Parcourt l'API JSON tant que has_next est vrai, dans la limite max_pages."""
    citations = []
    pages_vues = 0
    page = int(parse_qs(urlparse(start_url).query).get("page", ["1"])[0])
    encore = True

    while encore and pages_vues < max_pages:
        url_api = f"https://quotes.toscrape.com/api/quotes?page={page}"
        if pages_vues == 0:
            url_api = start_url
        donnees = _telecharger(url_api).json()

        # Chaque objet JSON fournit text, author.name et tags
        for index, item in enumerate(donnees.get("quotes", [])):
            texte = _sans_guillemets(item.get("text", ""))
            auteur = (item.get("author") or {}).get("name")
            tags = list(item.get("tags") or [])
            citations.append(
                _enregistrement(
                    f"https://quotes.toscrape.com/scroll#page-{page}-quote-{index}",
                    texte,
                    auteur,
                    tags,
                )
            )

        pages_vues += 1
        encore = bool(donnees.get("has_next"))
        page += 1
        if encore and pages_vues < max_pages:
            time.sleep(PAUSE)

    return citations
