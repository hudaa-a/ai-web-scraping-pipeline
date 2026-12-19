"""Enregistrement des items, des entités et des exécutions du pipeline."""

import json
import sys

from sqlalchemy import text

from api.db import engine

# Colonnes de items, sans id (clé) ni search (colonne générée).
COLONNES_ITEM = (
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
)

# Upsert : insertion, ou mise à jour de toutes les colonnes si l'id existe déjà.
UPSERT_ITEM = text(
    """
    INSERT INTO items (
        id, url, source, type, title, description, price, rating, in_stock,
        author, site_category, tags, published_date, scraped_at, category, category_score
    ) VALUES (
        :id, :url, :source, :type, :title, :description, :price, :rating, :in_stock,
        :author, :site_category, :tags, :published_date, :scraped_at, :category, :category_score
    )
    ON CONFLICT (id) DO UPDATE SET
        url = EXCLUDED.url,
        source = EXCLUDED.source,
        type = EXCLUDED.type,
        title = EXCLUDED.title,
        description = EXCLUDED.description,
        price = EXCLUDED.price,
        rating = EXCLUDED.rating,
        in_stock = EXCLUDED.in_stock,
        author = EXCLUDED.author,
        site_category = EXCLUDED.site_category,
        tags = EXCLUDED.tags,
        published_date = EXCLUDED.published_date,
        scraped_at = EXCLUDED.scraped_at,
        category = EXCLUDED.category,
        category_score = EXCLUDED.category_score
    """
)

DELETE_ENTITIES = text("DELETE FROM entities WHERE item_id = :item_id")

INSERT_ENTITY = text(
    """
    INSERT INTO entities (item_id, text, label, score)
    VALUES (:item_id, :text, :label, :score)
    """
)


def _params_item(record):
    """Extrait les paramètres nommés d'un enregistrement du contrat JSON."""
    params = {"id": record["id"]}
    for colonne in COLONNES_ITEM:
        params[colonne] = record.get(colonne)
    return params


def save_records(records):
    """Upsert des items et remplacement de leurs entités, dans une seule transaction.

    Renvoie le nombre d'enregistrements traités.
    """
    with engine.begin() as conn:
        for record in records:
            conn.execute(UPSERT_ITEM, _params_item(record))
            # On remplace les entités pour rester aligné avec le JSON reçu.
            conn.execute(DELETE_ENTITIES, {"item_id": record["id"]})
            for entite in record.get("entities") or []:
                conn.execute(
                    INSERT_ENTITY,
                    {
                        "item_id": record["id"],
                        "text": entite.get("text"),
                        "label": entite.get("label"),
                        "score": entite.get("score"),
                    },
                )
    return len(records)


def start_run():
    """Insère une exécution en cours et renvoie son id."""
    with engine.begin() as conn:
        result = conn.execute(
            text("INSERT INTO pipeline_runs DEFAULT VALUES RETURNING id")
        )
        return result.scalar_one()


def finish_run(run_id, status, n_items=None, message=None):
    """Termine une exécution : finished_at = now(), plus statut, compteur et message."""
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE pipeline_runs
                SET finished_at = now(),
                    status = :status,
                    n_items = :n_items,
                    message = :message
                WHERE id = :run_id
                """
            ),
            {
                "run_id": run_id,
                "status": status,
                "n_items": n_items,
                "message": message,
            },
        )


def main():
    """Charge un fichier JSON en base : python -m api.store data/sample.json."""
    if len(sys.argv) != 2:
        print("Usage : python -m api.store <fichier.json>")
        sys.exit(1)

    chemin = sys.argv[1]
    with open(chemin, encoding="utf-8") as fichier:
        records = json.load(fichier)

    n = save_records(records)
    print(f"{n} enregistrements chargés.")


if __name__ == "__main__":
    main()
