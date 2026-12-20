"""Nettoyage des enregistrements bruts des livres, citations, produits et articles."""

import hashlib
import re
import unicodedata
from datetime import datetime

import pandas as pd

# Correspondance des notes textuelles du site des livres
NOTES = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}

# Ordre exact des champs du contrat JSON
CHAMPS_CONTRAT = [
    "id",
    "url",
    "source",
    "type",
    "title",
    "description",
    "price",
    "rating",
    "in_stock",
    "author",
    "site_category",
    "tags",
    "published_date",
    "scraped_at",
    "category",
    "category_score",
    "entities",
]


def _est_vide(valeur):
    """Indique si une valeur est absente, NaN ou une chaîne vide."""
    if valeur is None:
        return True
    if isinstance(valeur, float) and pd.isna(valeur):
        return True
    try:
        if pd.isna(valeur):
            return True
    except (TypeError, ValueError):
        pass
    if isinstance(valeur, str) and not valeur.strip():
        return True
    return False


def parse_price(valeur):
    """Extrait un prix float depuis un texte comme '£51.77' ou 'Â£13.99'."""
    if _est_vide(valeur):
        return None
    # Cherche le premier nombre, éventuellement décimal
    trouve = re.search(r"\d+(?:[.,]\d+)?", str(valeur))
    if not trouve:
        return None
    return float(trouve.group(0).replace(",", "."))


def normalize_text(valeur):
    """Normalise un texte : NFKC, sans '...more' final, espaces réduits."""
    if _est_vide(valeur):
        return None
    texte = unicodedata.normalize("NFKC", str(valeur))
    # Retire le suffixe de troncature présent sur certaines fiches livres
    texte = re.sub(r"\.\.\.more\s*$", "", texte, flags=re.IGNORECASE)
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte or None


def remove_repeated_prefix(text):
    """Si les 40 premiers caractères réapparaissent plus loin, garde la 2e occurrence."""
    if _est_vide(text):
        return text
    texte = str(text)
    if len(texte) < 40:
        return texte
    prefixe = texte[:40]
    # Cherche le préfixe après le début, pour ignorer la première occurrence
    deuxieme = texte.find(prefixe, 1)
    if deuxieme != -1:
        return texte[deuxieme:]
    return texte


def parse_rating(valeur):
    """Convertit 'One'..'Five' en entier 1..5, ou None si inconnu."""
    if _est_vide(valeur):
        return None
    if isinstance(valeur, (int, float)) and not isinstance(valeur, bool):
        note = int(valeur)
        return note if 1 <= note <= 5 else None
    return NOTES.get(str(valeur).strip())


def parse_stock(valeur):
    """True si le texte contient 'In stock', None s'il n'y a pas de texte."""
    if _est_vide(valeur):
        return None
    texte = str(valeur)
    if "In stock" in texte:
        return True
    return False


def make_id(url):
    """Renvoie les 16 premiers caractères du SHA-1 de l'URL."""
    return hashlib.sha1(str(url).encode("utf-8")).hexdigest()[:16]


def _parse_date(valeur):
    """Convertit une date en AAAA-MM-JJ, ou None si illisible."""
    if _est_vide(valeur):
        return None
    texte = str(valeur).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(texte[:10], fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    try:
        return pd.to_datetime(texte, utc=False).strftime("%Y-%m-%d")
    except (ValueError, TypeError, OverflowError):
        return None


def _en_liste(valeur):
    """Garantit une liste Python, jamais NaN."""
    if _est_vide(valeur):
        return []
    if isinstance(valeur, list):
        return valeur
    return [valeur]


def _sans_nan(valeur):
    """Remplace NaN / NA par None pour la sortie JSON."""
    if valeur is None:
        return None
    if isinstance(valeur, float) and pd.isna(valeur):
        return None
    try:
        if pd.isna(valeur):
            return None
    except (TypeError, ValueError):
        pass
    return valeur


def clean(records):
    """Transforme les enregistrements bruts au format du contrat JSON."""
    if not records:
        return []

    df = pd.DataFrame(records)

    # Colonnes brutes éventuellement absentes selon la source
    for colonne in (
        "url",
        "source",
        "type",
        "title",
        "description",
        "price_raw",
        "rating_raw",
        "availability_raw",
        "price",
        "rating",
        "in_stock",
        "author",
        "site_category",
        "tags",
        "published_date",
        "scraped_at",
    ):
        if colonne not in df.columns:
            df[colonne] = None

    df["url"] = df["url"].apply(lambda v: None if _est_vide(v) else str(v).strip())
    df["title"] = df["title"].apply(normalize_text)
    df["description"] = df["description"].apply(normalize_text).apply(
        lambda v: remove_repeated_prefix(v) if not _est_vide(v) else v
    )
    df["author"] = df["author"].apply(normalize_text)
    df["site_category"] = df["site_category"].apply(normalize_text)
    df["source"] = df["source"].apply(lambda v: None if _est_vide(v) else str(v).strip())
    df["type"] = df["type"].apply(lambda v: None if _est_vide(v) else str(v).strip())

    # Prix, note et stock : champs bruts prioritaires, sinon champs déjà nommés
    df["price"] = df.apply(
        lambda row: parse_price(
            row["price_raw"] if not _est_vide(row["price_raw"]) else row["price"]
        ),
        axis=1,
    )
    df["rating"] = df.apply(
        lambda row: parse_rating(
            row["rating_raw"] if not _est_vide(row["rating_raw"]) else row["rating"]
        ),
        axis=1,
    )
    df["in_stock"] = df.apply(
        lambda row: None
        if row["type"] in ("product", "article")
        else parse_stock(
            row["availability_raw"]
            if not _est_vide(row["availability_raw"])
            else row["in_stock"]
        ),
        axis=1,
    )

    df["tags"] = df["tags"].apply(_en_liste)
    df["published_date"] = df["published_date"].apply(_parse_date)
    df["scraped_at"] = df["scraped_at"].apply(
        lambda v: None if _est_vide(v) else str(v).strip()
    )

    # Suppression des lignes incomplètes, puis dédoublonnage
    df = df.dropna(subset=["url", "title", "description"])
    df = df.drop_duplicates(subset=["url"], keep="first")
    df = df.drop_duplicates(subset=["type", "description"], keep="first")

    df["id"] = df["url"].apply(make_id)
    df["category"] = None
    df["category_score"] = None
    df["entities"] = [[] for _ in range(len(df))]

    resultats = []
    for ligne in df.to_dict(orient="records"):
        item = {champ: _sans_nan(ligne.get(champ)) for champ in CHAMPS_CONTRAT}
        # rating doit rester un int Python, pas un float Pandas
        if item["rating"] is not None:
            item["rating"] = int(item["rating"])
        if item["price"] is not None:
            item["price"] = float(item["price"])
        if item["in_stock"] is not None:
            item["in_stock"] = bool(item["in_stock"])
        item["tags"] = _en_liste(item["tags"])
        item["entities"] = []
        item["category"] = None
        item["category_score"] = None
        resultats.append(item)

    return resultats
