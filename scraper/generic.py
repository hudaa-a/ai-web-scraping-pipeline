"""Collecte générique d'une page web publique, avec refus des adresses privées."""

import ipaddress
import socket
from datetime import datetime, timezone
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
import trafilatura

USER_AGENT = (
    "ai-web-scraping-pipeline/1.0 "
    "(projet etudiant; https://github.com/hudaa-a/ai-web-scraping-pipeline)"
)
TIMEOUT = 15
TAILLE_MAX = 5 * 1024 * 1024
TEXTE_MIN = 200
DESCRIPTION_MAX = 20_000


def check_url(url):
    """Accepte une URL http(s) publique, ou lève ValueError."""
    parties = urlparse(url)
    if parties.scheme not in ("http", "https"):
        raise ValueError(f"Adresse refusée, schéma non autorisé : {url}")
    hote = parties.hostname
    if not hote:
        raise ValueError(f"Adresse refusée, nom de domaine absent : {url}")

    try:
        infos = socket.getaddrinfo(hote, None)
    except socket.gaierror as erreur:
        raise ValueError(f"Adresse refusée, nom de domaine introuvable : {hote}") from erreur

    for info in infos:
        adresse = ipaddress.ip_address(info[4][0].split("%")[0])
        # Une IPv6 mappée se juge sur l'IPv4 qu'elle contient
        if getattr(adresse, "ipv4_mapped", None):
            adresse = adresse.ipv4_mapped
        if (
            adresse.is_private
            or adresse.is_loopback
            or adresse.is_link_local
            or adresse.is_reserved
        ):
            raise ValueError(f"Adresse refusée, réseau privé ou réservé : {hote}")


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


def _est_html(reponse):
    """True si l'en-tête Content-Type indique une page HTML."""
    return "html" in reponse.headers.get("Content-Type", "").lower()


def _telecharger(url):
    """Télécharge une page HTML publique, après robots.txt et contrôle de l'adresse finale."""
    _verifier_robots(url)
    reponse = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=TIMEOUT,
        allow_redirects=True,
        stream=True,
    )
    try:
        reponse.raise_for_status()
        # L'adresse après redirection doit rester publique
        check_url(reponse.url)
        if not _est_html(reponse):
            raise ValueError(f"La réponse n'est pas du HTML : {reponse.url}")
        annonce = reponse.headers.get("Content-Length")
        if annonce and int(annonce) > TAILLE_MAX:
            raise ValueError(f"Page trop volumineuse : {reponse.url}")
        contenu = reponse.content
        if len(contenu) > TAILLE_MAX:
            raise ValueError(f"Page trop volumineuse : {reponse.url}")
        return reponse.url, contenu.decode(reponse.encoding or "utf-8", errors="replace")
    finally:
        reponse.close()


def _date_iso(valeur):
    """Garde une date AAAA-MM-JJ, ou None si le format est illisible."""
    if not valeur:
        return None
    texte = str(valeur).strip()[:10]
    if len(texte) == 10 and texte[4] == "-" and texte[7] == "-":
        return texte
    return None


def _extraire(html, url):
    """Extrait le texte principal, le titre, l'auteur et la date avec trafilatura."""
    texte = trafilatura.extract(html, url=url) or ""
    meta = trafilatura.extract_metadata(html, default_url=url)
    titre = getattr(meta, "title", None) if meta else None
    auteur = getattr(meta, "author", None) if meta else None
    date = _date_iso(getattr(meta, "date", None) if meta else None)
    return texte.strip(), titre, auteur, date


def _html_playwright(url):
    """Charge la page dans Chromium headless et renvoie le HTML rendu."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        navigateur = playwright.chromium.launch(headless=True)
        contexte = navigateur.new_context(user_agent=USER_AGENT)
        page = contexte.new_page()
        page.goto(url, timeout=TIMEOUT * 1000, wait_until="domcontentloaded")
        html = page.content()
        url_finale = page.url
        navigateur.close()
    check_url(url_finale)
    return url_finale, html


def scrape_url(url):
    """Télécharge une page publique et renvoie un enregistrement brut de type article."""
    check_url(url)
    url_finale, html = _telecharger(url)
    texte, titre, auteur, date = _extraire(html, url_finale)

    # Page trop courte : souvent construite en JavaScript
    if len(texte) < TEXTE_MIN:
        url_finale, html = _html_playwright(url_finale)
        texte, titre_js, auteur_js, date_js = _extraire(html, url_finale)
        titre = titre or titre_js
        auteur = auteur or auteur_js
        date = date or date_js

    if len(texte) < TEXTE_MIN:
        raise ValueError("Pas assez de texte sur cette page")

    hote = urlparse(url_finale).hostname
    return [
        {
            "url": url_finale,
            "source": hote,
            "type": "article",
            "title": titre or hote,
            "description": texte[:DESCRIPTION_MAX],
            "price_raw": None,
            "rating_raw": None,
            "availability_raw": None,
            "author": auteur,
            "site_category": None,
            "tags": [],
            "published_date": date,
            "scraped_at": datetime.now(timezone.utc).isoformat(),
        }
    ]
