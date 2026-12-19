"""API FastAPI pour consulter les items scrapés."""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from api.db import engine

app = FastAPI(title="AI Web Scraping API")

# CORS ouvert : le dashboard pourra appeler l'API depuis le navigateur.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Colonnes renvoyées au client (sans le vecteur search, interne à PostgreSQL).
COLONNES_ITEM = """
    id, url, source, type, title, description, price, rating, in_stock,
    author, site_category, tags, published_date, scraped_at, category, category_score
"""


def _item_depuis_ligne(ligne):
    """Convertit une ligne SQL en dictionnaire JSON (price en float, dates ISO)."""
    item = dict(ligne)
    if item.get("price") is not None:
        item["price"] = float(item["price"])
    if item.get("published_date") is not None:
        item["published_date"] = item["published_date"].isoformat()
    if item.get("scraped_at") is not None:
        item["scraped_at"] = item["scraped_at"].isoformat()
    if item.get("tags") is None:
        item["tags"] = []
    return item


@app.get("/health")
def health():
    """Vérifie que la base répond."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/items")
def list_items(
    q: str | None = None,
    category: str | None = None,
    item_type: str | None = Query(None, alias="type"),
    source: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    sort: str = Query(
        "scraped_at",
        pattern="^(scraped_at|price|rating|title|category_score)$",
    ),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """Liste paginée des items, avec filtres optionnels et recherche plein texte."""
    conditions = []
    params = {}

    # WHERE dynamique : uniquement des paramètres nommés, jamais de valeurs concaténées.
    if q:
        conditions.append("search @@ plainto_tsquery('english', :q)")
        params["q"] = q
    if category:
        conditions.append("category = :category")
        params["category"] = category
    if item_type:
        conditions.append("type = :item_type")
        params["item_type"] = item_type
    if source:
        conditions.append("source = :source")
        params["source"] = source
    if min_price is not None:
        conditions.append("price >= :min_price")
        params["min_price"] = min_price
    if max_price is not None:
        conditions.append("price <= :max_price")
        params["max_price"] = max_price

    where = ""
    if conditions:
        where = " WHERE " + " AND ".join(conditions)

    # sort est déjà validé par le pattern : on peut l'insérer dans ORDER BY.
    sql_total = text(f"SELECT COUNT(*) FROM items{where}")
    sql_items = text(
        f"""
        SELECT {COLONNES_ITEM}
        FROM items
        {where}
        ORDER BY {sort} DESC NULLS LAST
        LIMIT :limit OFFSET :offset
        """
    )
    params_page = {**params, "limit": limit, "offset": offset}

    with engine.connect() as conn:
        total = conn.execute(sql_total, params).scalar_one()
        lignes = conn.execute(sql_items, params_page).mappings().all()

    return {"total": total, "items": [_item_depuis_ligne(ligne) for ligne in lignes]}


@app.get("/items/{item_id}")
def get_item(item_id: str):
    """Renvoie un item et ses entités, ou 404 s'il n'existe pas."""
    with engine.connect() as conn:
        ligne = conn.execute(
            text(f"SELECT {COLONNES_ITEM} FROM items WHERE id = :item_id"),
            {"item_id": item_id},
        ).mappings().first()

        if ligne is None:
            raise HTTPException(status_code=404, detail="Item introuvable")

        entites = conn.execute(
            text(
                """
                SELECT text, label, score
                FROM entities
                WHERE item_id = :item_id
                ORDER BY score DESC NULLS LAST
                """
            ),
            {"item_id": item_id},
        ).mappings().all()

    item = _item_depuis_ligne(ligne)
    item["entities"] = [dict(entite) for entite in entites]
    return item
