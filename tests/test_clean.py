"""Tests des fonctions de nettoyage et du format du contrat JSON."""

from scraper.clean import clean, normalize_text, parse_price, remove_repeated_prefix


def test_parse_price_extrait_le_montant():
    """parse_price accepte £ et Â£, et renvoie None s'il n'y a pas de nombre."""
    assert parse_price("£51.77") == 51.77
    assert parse_price("Â£13.99") == 13.99
    assert parse_price("prix inconnu") is None
    assert parse_price(None) is None


def test_normalize_text_nettoie_et_gere_le_vide():
    """normalize_text réduit les espaces, retire '...more' et renvoie None si vide."""
    assert normalize_text("  Un   texte  ...more") == "Un texte"
    assert normalize_text("   ") is None
    assert normalize_text(None) is None


def test_remove_repeated_prefix_garde_le_texte_complet():
    """Si le début tronqué est répété, on ne conserve que le texte complet."""
    debut = "It's hard to imagine a world without A Light in the Attic."
    texte = debut + " This now-classic collection..." + debut + " Full description here."
    assert texte[:40] == debut[:40]
    assert remove_repeated_prefix(texte) == debut + " Full description here."
    assert remove_repeated_prefix("Texte unique sans répétition.") == (
        "Texte unique sans répétition."
    )


def test_clean_dedoublonne_et_respecte_le_contrat():
    """Deux enregistrements identiques n'en laissent qu'un, au format du contrat."""
    brut = {
        "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "source": "books.toscrape.com",
        "type": "book",
        "title": "A Light in the Attic",
        "description": "It's hard to imagine a world without A Light in the Attic.",
        "price_raw": "£51.77",
        "rating_raw": "Three",
        "availability_raw": "In stock (22 available)",
        "author": None,
        "site_category": "Poetry",
        "tags": [],
        "published_date": None,
        "scraped_at": "2026-12-19T12:00:00+00:00",
    }

    resultats = clean([brut, dict(brut)])

    assert len(resultats) == 1
    item = resultats[0]
    assert isinstance(item["price"], float)
    assert item["price"] == 51.77
    assert isinstance(item["rating"], int)
    assert item["rating"] == 3
    assert item["in_stock"] is True
    assert isinstance(item["id"], str)
    assert len(item["id"]) == 16
    assert item["entities"] == []


def test_clean_accepte_un_produit_sans_stock():
    """Un produit garde type product, un prix en dollars, et in_stock à None."""
    brut = {
        "url": "https://webscraper.io/test-sites/e-commerce/allinone/product/60",
        "source": "webscraper.io",
        "type": "product",
        "title": "Asus VivoBook X441NA-GA190",
        "description": "Asus VivoBook X441NA-GA190 Chocolate Black, 14 pouces.",
        "price_raw": "$295.99",
        "rating_raw": 3,
        "availability_raw": None,
        "author": None,
        "site_category": "laptops",
        "tags": ["14 reviews"],
        "published_date": None,
        "scraped_at": "2026-12-20T12:00:00+00:00",
    }

    resultats = clean([brut])
    assert len(resultats) == 1
    item = resultats[0]
    assert item["type"] == "product"
    assert item["price"] == 295.99
    assert item["rating"] == 3
    assert item["in_stock"] is None

