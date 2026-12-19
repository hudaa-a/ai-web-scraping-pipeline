"""API FastAPI pour consulter les items scrapés."""

from datetime import date, datetime
from decimal import Decimal

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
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


def _json_valeur(valeur):
    """Convertit Decimal, dates et datetime en types JSON (float, int, str)."""
    if isinstance(valeur, Decimal):
        return float(valeur)
    if isinstance(valeur, datetime):
        return valeur.isoformat()
    if isinstance(valeur, date):
        return valeur.isoformat()
    return valeur


def _json_ligne(ligne):
    """Convertit une ligne SQL en dictionnaire sérialisable en JSON."""
    return {cle: _json_valeur(val) for cle, val in dict(ligne).items()}


def _item_depuis_ligne(ligne):
    """Convertit une ligne SQL en dictionnaire JSON (price en float, dates ISO)."""
    item = _json_ligne(ligne)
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
    item["entities"] = [_json_ligne(entite) for entite in entites]
    return item


@app.get("/categories")
def list_categories():
    """Liste chaque catégorie avec son nombre d'items, du plus grand au plus petit."""
    with engine.connect() as conn:
        lignes = conn.execute(
            text(
                """
                SELECT category, COUNT(*) AS count
                FROM items
                WHERE category IS NOT NULL
                GROUP BY category
                ORDER BY count DESC, category
                """
            )
        ).mappings().all()
    return [_json_ligne(ligne) for ligne in lignes]


@app.get("/stats")
def stats():
    """Agrège les totaux, catégories, sources, entités fréquentes et derniers runs."""
    with engine.connect() as conn:
        totaux = conn.execute(
            text(
                """
                SELECT
                    COUNT(*) AS n_items,
                    COUNT(*) FILTER (WHERE type = 'book') AS n_books,
                    COUNT(*) FILTER (WHERE type = 'quote') AS n_quotes,
                    ROUND(AVG(price)::numeric, 2) AS avg_price
                FROM items
                """
            )
        ).mappings().one()

        par_categorie = conn.execute(
            text(
                """
                SELECT
                    category,
                    COUNT(*) AS count,
                    ROUND(AVG(price)::numeric, 2) AS avg_price,
                    ROUND(AVG(category_score)::numeric, 2) AS avg_score
                FROM items
                WHERE category IS NOT NULL
                GROUP BY category
                ORDER BY count DESC, category
                """
            )
        ).mappings().all()

        par_source = conn.execute(
            text(
                """
                SELECT source, COUNT(*) AS count
                FROM items
                GROUP BY source
                ORDER BY count DESC, source
                """
            )
        ).mappings().all()

        top_entites = conn.execute(
            text(
                """
                SELECT text, label, COUNT(*) AS count
                FROM entities
                GROUP BY text, label
                ORDER BY count DESC, text, label
                LIMIT 15
                """
            )
        ).mappings().all()

        derniers_runs = conn.execute(
            text(
                """
                SELECT id, started_at, finished_at, status, n_items, message
                FROM pipeline_runs
                ORDER BY started_at DESC, id DESC
                LIMIT 5
                """
            )
        ).mappings().all()

    return {
        "totals": _json_ligne(totaux),
        "by_category": [_json_ligne(ligne) for ligne in par_categorie],
        "by_source": [_json_ligne(ligne) for ligne in par_source],
        "top_entities": [_json_ligne(ligne) for ligne in top_entites],
        "last_runs": [_json_ligne(ligne) for ligne in derniers_runs],
    }


def _lancer_pipeline(skip_scrape):
    """Importe pipeline.run au moment de l'exécution (modèles lourds, fichier pas encore là)."""
    from pipeline import run

    run(skip_scrape=skip_scrape)


@app.post("/run-pipeline", status_code=202)
def run_pipeline(background_tasks: BackgroundTasks, skip_scrape: bool = False):
    """Lance le pipeline en arrière-plan et répond tout de suite (202)."""
    background_tasks.add_task(_lancer_pipeline, skip_scrape)
    return {"status": "accepted", "skip_scrape": skip_scrape}
