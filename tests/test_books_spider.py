"""Tests du spider Scrapy des livres, à partir d'une fiche HTML figée."""

from pathlib import Path

from scrapy.http import HtmlResponse

from scraper.books_spider import BooksSpider

FIXTURE = Path(__file__).parent / "fixtures" / "book.html"
URL_LIVRE = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"


def _reponse_fiche():
    """Construit une HtmlResponse Scrapy à partir de la fixture locale."""
    corps = FIXTURE.read_bytes()
    return HtmlResponse(url=URL_LIVRE, body=corps, encoding="utf-8")


def test_parse_book_extrait_les_champs_bruts():
    """parse_book lit le titre, le prix, la note, le genre et la description."""
    item = BooksSpider().parse_book(_reponse_fiche())

    assert item["title"] == "A Light in the Attic"
    assert "51.77" in item["price_raw"]
    assert item["rating_raw"] == "Three"
    assert item["site_category"] == "Poetry"
    assert len(item["description"]) > 100
