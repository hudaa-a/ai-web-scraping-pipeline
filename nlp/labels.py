"""Listes de labels utilisées par la classification des livres, citations et produits."""

# Thèmes candidats pour le zero-shot des citations.
QUOTE_THEMES = [
    "love",
    "inspirational",
    "life",
    "humor",
    "books",
    "friendship",
    "truth",
]

# Genres de repli si le classifieur de livres fine-tuné n'est pas encore disponible.
FALLBACK_BOOK_GENRES = [
    "Fiction",
    "Nonfiction",
    "Mystery",
    "Romance",
    "Fantasy",
    "Young Adult",
    "Poetry",
    "Food and Drink",
    "Sequential Art",
]

# Catégories du site books.toscrape.com à ignorer lors de l'entraînement.
EXCLUDED_BOOK_CATEGORIES = {"Default", "Add a comment"}

# Nombre minimum de livres par genre pour conserver une classe.
MIN_BOOKS_PER_CLASS = 25

# Usages candidats pour le zero-shot des produits.
PRODUCT_USES = [
    "gaming",
    "business and office",
    "student and budget",
    "multimedia and entertainment",
    "portable and lightweight",
]
