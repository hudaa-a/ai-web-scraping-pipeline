"""Tests du catalogue et du parsing HTML hors réseau."""

from pathlib import Path

import pytest

from scraper.clean import clean
from scraper.generic import _verifier_robots, check_url
from scraper.products_static import parse_html as parse_products
from scraper.quotes_static import parse_html as parse_quotes
from scraper.sources import SOURCES, get_source

FIXTURES = Path(__file__).parent / "fixtures"
SCRAPERS_CONNUS = {
    "books_scrapy",
    "quotes_playwright",
    "quotes_html",
    "quotes_api",
    "products_html",
}
TYPES_CONNUS = {"book", "quote", "product"}
CLES_ATTENDUES = [
    "books_all",
    "books_mystery",
    "books_travel",
    "books_scifi",
    "books_poetry",
    "books_history",
    "quotes_js",
    "quotes_html",
    "quotes_scroll",
    "quotes_love",
    "quotes_humor",
    "products_laptops",
    "products_tablets",
    "products_phones",
]


def test_catalogue_14_cles_types_et_scrapers():
    """Les 14 sources existent, avec un type et un scraper connus."""
    assert list(SOURCES) == CLES_ATTENDUES
    for cle in CLES_ATTENDUES:
        source = get_source(cle)
        assert source["type"] in TYPES_CONNUS
        assert source["scraper"] in SCRAPERS_CONNUS


def test_get_source_inconnu_leve_value_error():
    """Une clé absente du catalogue provoque une ValueError."""
    with pytest.raises(ValueError, match="Source inconnue"):
        get_source("inconnu")


def test_parse_html_produits_sans_reseau():
    """La fixture produits renvoie 2 fiches brutes, sans requête HTTP."""
    html = (FIXTURES / "products.html").read_text(encoding="utf-8")
    url = "https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops"
    produits = parse_products(html, url)

    assert len(produits) == 2
    for produit in produits:
        assert produit["type"] == "product"
        assert produit["price_raw"]
        assert 1 <= produit["rating_raw"] <= 5


def test_parse_html_citations_sans_reseau():
    """La fixture citations renvoie 2 citations avec auteur et tags."""
    html = (FIXTURES / "quotes.html").read_text(encoding="utf-8")
    citations = parse_quotes(html, "https://quotes.toscrape.com/")

    assert len(citations) == 2
    for citation in citations:
        assert citation["author"]
        assert citation["tags"]


def test_clean_produit_brut_donne_un_contrat():
    """clean() transforme un produit brut : prix float, note int, id de 16 caractères."""
    html = (FIXTURES / "products.html").read_text(encoding="utf-8")
    url = "https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops"
    brut = parse_products(html, url)[0]

    item = clean([brut])[0]
    assert isinstance(item["price"], float)
    assert isinstance(item["rating"], int)
    assert isinstance(item["id"], str)
    assert len(item["id"]) == 16


def test_check_url_refuse_les_adresses_privees():
    """check_url n'accepte que les pages http(s) publiques."""
    for adresse in (
        "http://localhost",
        "http://127.0.0.1",
        "http://192.168.1.1",
        "ftp://exemple.com",
    ):
        with pytest.raises(ValueError):
            check_url(adresse)
    check_url("https://example.com")


def test_robots_autorise_wiki_et_interdit_w(monkeypatch):
    """Un robots.txt Disallow: /w/ laisse /wiki/ ouvert et bloque /w/index.php."""

    class ReponseRobots:
        status_code = 200
        text = "User-agent: *\nDisallow: /w/"

    def faux_get(url, headers=None, timeout=None):
        assert url.endswith("/robots.txt")
        return ReponseRobots()

    monkeypatch.setattr("scraper.generic.requests.get", faux_get)

    _verifier_robots("https://fr.wikipedia.org/wiki/Page")
    with pytest.raises(PermissionError, match="interdit"):
        _verifier_robots("https://fr.wikipedia.org/w/index.php")
