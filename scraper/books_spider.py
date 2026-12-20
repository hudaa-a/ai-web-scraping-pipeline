"""Spider Scrapy pour extraire les fiches brutes de https://books.toscrape.com/."""

from datetime import datetime, timezone

import scrapy


class BooksSpider(scrapy.Spider):
    """Parcourt le catalogue et renvoie les champs bruts de chaque livre."""

    name = "books"
    start_urls = ["https://books.toscrape.com/"]

    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "DOWNLOAD_DELAY": 0.5,
        "AUTOTHROTTLE_ENABLED": True,
        "USER_AGENT": "ai-web-scraping-pipeline (projet etudiant)",
        "FEED_EXPORT_ENCODING": "utf-8",
    }

    def __init__(self, start_url=None, max_pages=None, **kwargs):
        """Accepte start_url et max_pages passés par Scrapy avec -a."""
        super().__init__(**kwargs)
        # Adresse de départ : catalogue complet, ou une catégorie
        self.start_urls = [start_url or "https://books.toscrape.com/"]
        # None = pas de limite ; sinon on s'arrête après N pages de liste
        self.max_pages = int(max_pages) if max_pages not in (None, "") else None
        self.pages_liste = 0

    def parse(self, response):
        """Suit chaque fiche livre, puis la page suivante du catalogue."""
        self.pages_liste += 1

        # Liens des livres : le titre cliquable dans chaque carte produit
        for lien_livre in response.css("article.product_pod h3 a::attr(href)").getall():
            yield response.follow(lien_livre, callback=self.parse_book)

        # Arrêt demandé : on ne suit plus la pagination
        if self.max_pages is not None and self.pages_liste >= self.max_pages:
            return

        # Pagination : le lien "next" en bas de liste, s'il existe
        lien_suivant = response.css("li.next a::attr(href)").get()
        if lien_suivant:
            yield response.follow(lien_suivant, callback=self.parse)

    def parse_book(self, response):
        """Renvoie les champs bruts d'une fiche livre, sans nettoyage."""
        # Note en toutes lettres : le 2e mot de la classe du 1er p.star-rating
        # (la fiche affiche aussi des livres similaires plus bas)
        classes_note = response.css("p.star-rating::attr(class)").get() or ""
        mots_classe = classes_note.split()
        rating_raw = mots_classe[1] if len(mots_classe) > 1 else None

        # Disponibilité du livre courant : 1er p.availability
        # Le texte est découpé par l'icône <i>, on récupère tous les nœuds de ce bloc
        bloc_dispo = response.css("p.availability")
        availability_raw = (
            "".join(bloc_dispo[0].css("::text").getall()) if bloc_dispo else None
        )

        return {
            "url": response.url,
            "source": "books.toscrape.com",
            "type": "book",
            # Titre principal de la fiche
            "title": response.css("h1::text").get(),
            # Paragraphe placé juste après le bloc #product_description
            "description": response.css("#product_description + p::text").get(),
            # Prix affiché tel quel, ex. "£51.77" (1er p.price_color = le livre courant)
            "price_raw": response.css("p.price_color::text").get(),
            "rating_raw": rating_raw,
            "availability_raw": availability_raw,
            # 3e élément du fil d'Ariane : Home > Books > genre
            "site_category": response.css("ul.breadcrumb li:nth-child(3) a::text").get(),
            "author": None,
            "tags": [],
            "published_date": None,
            "scraped_at": datetime.now(timezone.utc).isoformat(),
        }
