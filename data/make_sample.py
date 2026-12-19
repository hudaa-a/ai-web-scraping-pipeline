"""Génère data/sample.json : 20 enregistrements au format du contrat JSON."""

import json
import random
from pathlib import Path

# Graine fixe pour que le fichier d'exemple soit reproductible.
random.seed(42)

SORTIE = Path(__file__).resolve().parent / "sample.json"
SCRAPED_AT = "2026-12-19T12:00:00Z"

# 14 livres fictifs : deux titres par genre, descriptions avec personnes, villes et organisations.
LIVRES = [
    {
        "title": "The Lantern on Baker Street",
        "site_category": "Fiction",
        "description": "In London, editor Amelia Hart asks the BBC to follow a missing manuscript from Bloomsbury to Edinburgh.",
    },
    {
        "title": "Harbour Lights",
        "site_category": "Fiction",
        "description": "Jonah Reed leaves Liverpool for Marseille after a letter from UNESCO changes the fate of his family.",
    },
    {
        "title": "The Quiet Witness",
        "site_category": "Mystery",
        "description": "Detective Clara Bennett investigates a locked room in London while the BBC questions the official story.",
    },
    {
        "title": "Ashes in Prague",
        "site_category": "Mystery",
        "description": "Inspector Tomas Novak follows a coded diary from Prague to Vienna, with help from Interpol.",
    },
    {
        "title": "A Promise in Seville",
        "site_category": "Romance",
        "description": "Elena Vargas meets pianist Marc Dubois in Seville, where Radio France records their first concert.",
    },
    {
        "title": "Letters from the Lake",
        "site_category": "Romance",
        "description": "Hannah Cole returns to Geneva and finds old letters that mention the Red Cross and a lost summer.",
    },
    {
        "title": "The Glass Citadel",
        "site_category": "Fantasy",
        "description": "Mage Liora Sen travels from Oxford to Kyoto to warn the Royal Society about a waking dragon.",
    },
    {
        "title": "Crown of Winter Ash",
        "site_category": "Fantasy",
        "description": "Prince Adrian of Oslo seeks the last oracle in Reykjavik before the Northern Council seals the gates.",
    },
    {
        "title": "Night Trains and Small Gods",
        "site_category": "Poetry",
        "description": "A collection by Nadia Rahman, written between Cairo and London and first read on the BBC World Service.",
    },
    {
        "title": "Salt on the Window",
        "site_category": "Poetry",
        "description": "Poems by Elias Moreau about Brest, Lisbon and the sailors named by Amnesty International.",
    },
    {
        "title": "Maps of a Restless Century",
        "site_category": "Nonfiction",
        "description": "Historian Priya Shah traces migration from Mumbai to London and cites reports from the United Nations.",
    },
    {
        "title": "The Archive Keepers",
        "site_category": "Nonfiction",
        "description": "Journalist Owen Clarke visits Berlin and Washington to explain how the Library of Congress saved wartime papers.",
    },
    {
        "title": "The Last Bus to Willow Creek",
        "site_category": "Young Adult",
        "description": "Sixteen-year-old Maya Thompson leaves Chicago for Dublin after a scholarship from UNICEF changes her plans.",
    },
    {
        "title": "Star Maps for Beginners",
        "site_category": "Young Adult",
        "description": "Leo Martins and his sister Ana follow a NASA contest from Houston to Cape Town with their science club.",
    },
]

# 6 vraies citations célèbres de quotes.toscrape.com, avec auteur et tags du site.
CITATIONS = [
    {
        "text": "The world as we have created it is a process of our thinking. It cannot be changed without changing our thinking.",
        "author": "Albert Einstein",
        "tags": ["change", "deep-thoughts", "thinking", "world"],
        "url": "https://quotes.toscrape.com/#sample-quote-00",
    },
    {
        "text": "It is our choices, Harry, that show what we truly are, far more than our abilities.",
        "author": "J.K. Rowling",
        "tags": ["abilities", "choices"],
        "url": "https://quotes.toscrape.com/#sample-quote-01",
    },
    {
        "text": "There are only two ways to live your life. One is as though nothing is a miracle. The other is as though everything is a miracle.",
        "author": "Albert Einstein",
        "tags": ["inspirational", "life", "live", "miracle", "miracles"],
        "url": "https://quotes.toscrape.com/#sample-quote-02",
    },
    {
        "text": "The person, be it gentleman or lady, who has not pleasure in a good novel, must be intolerably stupid.",
        "author": "Jane Austen",
        "tags": ["aliteracy", "books", "classic", "humor"],
        "url": "https://quotes.toscrape.com/#sample-quote-03",
    },
    {
        "text": "Imperfection is beauty, madness is genius and it's better to be absolutely ridiculous than absolutely boring.",
        "author": "Marilyn Monroe",
        "tags": ["be-yourself", "inspirational"],
        "url": "https://quotes.toscrape.com/#sample-quote-04",
    },
    {
        "text": "Try not to become a man of success. Rather become a man of value.",
        "author": "Albert Einstein",
        "tags": ["adulthood", "success", "value"],
        "url": "https://quotes.toscrape.com/#sample-quote-05",
    },
]


def enregistrement_vide_nlp(base):
    """Ajoute les champs NLP encore vides, remplis plus tard par Rania."""
    base["category"] = None
    base["category_score"] = None
    base["entities"] = []
    return base


def construire_livres():
    """Construit 14 livres d'exemple avec prix, note et stock tirés au hasard."""
    livres = []
    for i, livre in enumerate(LIVRES):
        url = f"https://books.toscrape.com/catalogue/sample-book-{i:02d}/index.html"
        livres.append(
            enregistrement_vide_nlp(
                {
                    "id": f"sample-book-{i:02d}",
                    "url": url,
                    "source": "books.toscrape.com",
                    "type": "book",
                    "title": livre["title"],
                    "description": livre["description"],
                    "price": round(random.uniform(10.0, 60.0), 2),
                    "rating": random.randint(1, 5),
                    "in_stock": random.choice([True, False]),
                    "author": None,
                    "site_category": livre["site_category"],
                    "tags": [],
                    "published_date": None,
                    "scraped_at": SCRAPED_AT,
                }
            )
        )
    return livres


def construire_citations():
    """Construit 6 citations réelles ; le premier tag devient site_category."""
    citations = []
    for i, citation in enumerate(CITATIONS):
        citations.append(
            enregistrement_vide_nlp(
                {
                    "id": f"sample-quote-{i:02d}",
                    "url": citation["url"],
                    "source": "quotes.toscrape.com",
                    "type": "quote",
                    "title": citation["text"],
                    "description": citation["text"],
                    "price": None,
                    "rating": None,
                    "in_stock": None,
                    "author": citation["author"],
                    "site_category": citation["tags"][0],
                    "tags": citation["tags"],
                    "published_date": None,
                    "scraped_at": SCRAPED_AT,
                }
            )
        )
    return citations


def main():
    """Écrit les 20 enregistrements dans data/sample.json."""
    enregistrements = construire_livres() + construire_citations()
    SORTIE.write_text(
        json.dumps(enregistrements, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{len(enregistrements)} enregistrements écrits dans {SORTIE}")


if __name__ == "__main__":
    main()
