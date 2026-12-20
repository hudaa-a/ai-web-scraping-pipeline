"""Catalogue des pages à scraper, sans dépendance aux bibliothèques de collecte."""

# Phrases courtes affichées dans le dashboard, une par technique de scraping
TECHNIQUES = {
    "books_scrapy": "Scrapy, HTML statique paginé",
    "quotes_playwright": "Playwright, citations rendues en JavaScript",
    "quotes_html": "HTML statique, citations déjà présentes",
    "quotes_api": "API JSON, chargement au défilement",
    "products_html": "HTML e-commerce, fiches produits",
}

# Catalogue ordonné : clé interne → métadonnées de la page
SOURCES = {
    "books_all": {
        "site": "Books to Scrape",
        "label": "Tout le catalogue",
        "url": "https://books.toscrape.com/",
        "type": "book",
        "scraper": "books_scrapy",
        "technique": TECHNIQUES["books_scrapy"],
        "max_pages": 50,
    },
    "books_mystery": {
        "site": "Books to Scrape",
        "label": "Mystery",
        "url": "https://books.toscrape.com/catalogue/category/books/mystery_3/index.html",
        "type": "book",
        "scraper": "books_scrapy",
        "technique": TECHNIQUES["books_scrapy"],
        "max_pages": 5,
    },
    "books_travel": {
        "site": "Books to Scrape",
        "label": "Travel",
        "url": "https://books.toscrape.com/catalogue/category/books/travel_2/index.html",
        "type": "book",
        "scraper": "books_scrapy",
        "technique": TECHNIQUES["books_scrapy"],
        "max_pages": 5,
    },
    "books_scifi": {
        "site": "Books to Scrape",
        "label": "Science Fiction",
        "url": "https://books.toscrape.com/catalogue/category/books/science-fiction_16/index.html",
        "type": "book",
        "scraper": "books_scrapy",
        "technique": TECHNIQUES["books_scrapy"],
        "max_pages": 5,
    },
    "books_poetry": {
        "site": "Books to Scrape",
        "label": "Poetry",
        "url": "https://books.toscrape.com/catalogue/category/books/poetry_23/index.html",
        "type": "book",
        "scraper": "books_scrapy",
        "technique": TECHNIQUES["books_scrapy"],
        "max_pages": 5,
    },
    "books_history": {
        "site": "Books to Scrape",
        "label": "History",
        "url": "https://books.toscrape.com/catalogue/category/books/history_32/index.html",
        "type": "book",
        "scraper": "books_scrapy",
        "technique": TECHNIQUES["books_scrapy"],
        "max_pages": 5,
    },
    "quotes_js": {
        "site": "Quotes to Scrape",
        "label": "Version JavaScript",
        "url": "https://quotes.toscrape.com/js/",
        "type": "quote",
        "scraper": "quotes_playwright",
        "technique": TECHNIQUES["quotes_playwright"],
        "max_pages": 10,
    },
    "quotes_html": {
        "site": "Quotes to Scrape",
        "label": "Version HTML",
        "url": "https://quotes.toscrape.com/",
        "type": "quote",
        "scraper": "quotes_html",
        "technique": TECHNIQUES["quotes_html"],
        "max_pages": 10,
    },
    "quotes_scroll": {
        "site": "Quotes to Scrape",
        "label": "Défilement infini",
        "url": "https://quotes.toscrape.com/api/quotes?page=1",
        "type": "quote",
        "scraper": "quotes_api",
        "technique": TECHNIQUES["quotes_api"],
        "max_pages": 10,
    },
    "quotes_love": {
        "site": "Quotes to Scrape",
        "label": "Tag love",
        "url": "https://quotes.toscrape.com/tag/love/",
        "type": "quote",
        "scraper": "quotes_html",
        "technique": TECHNIQUES["quotes_html"],
        "max_pages": 10,
    },
    "quotes_humor": {
        "site": "Quotes to Scrape",
        "label": "Tag humor",
        "url": "https://quotes.toscrape.com/tag/humor/",
        "type": "quote",
        "scraper": "quotes_html",
        "technique": TECHNIQUES["quotes_html"],
        "max_pages": 10,
    },
    "products_laptops": {
        "site": "Web Scraper (e-commerce)",
        "label": "Ordinateurs portables",
        "url": "https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops",
        "type": "product",
        "scraper": "products_html",
        "technique": TECHNIQUES["products_html"],
        "max_pages": 5,
    },
    "products_tablets": {
        "site": "Web Scraper (e-commerce)",
        "label": "Tablettes",
        "url": "https://webscraper.io/test-sites/e-commerce/allinone/computers/tablets",
        "type": "product",
        "scraper": "products_html",
        "technique": TECHNIQUES["products_html"],
        "max_pages": 5,
    },
    "products_phones": {
        "site": "Web Scraper (e-commerce)",
        "label": "Téléphones",
        "url": "https://webscraper.io/test-sites/e-commerce/allinone/phones/touch",
        "type": "product",
        "scraper": "products_html",
        "technique": TECHNIQUES["products_html"],
        "max_pages": 5,
    },
}

# Sources d'origine, utilisées quand l'utilisateur n'en choisit aucune
DEFAULT_SOURCES = ["books_all", "quotes_js"]


def list_sources():
    """Renvoie la liste des sources, chaque dict contenant aussi sa clé."""
    return [{"key": cle, **infos} for cle, infos in SOURCES.items()]


def get_source(cle):
    """Renvoie une source, ou lève ValueError si la clé est inconnue."""
    if cle not in SOURCES:
        raise ValueError(f"Source inconnue : {cle}")
    return {"key": cle, **SOURCES[cle]}
