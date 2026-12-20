"""Tests du chargement en base (api.store)."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from api.db import engine
from api.store import finish_run, save_records, start_run

# Identifiants réservés aux tests, pour ne pas toucher aux données d'exemple.
ITEM_ID = "test-store-0001"


def _db_disponible():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


pytestmark = pytest.mark.skipif(
    not _db_disponible(),
    reason="PostgreSQL indisponible",
)


def _enregistrement(entities=None, title="Titre test"):
    return {
        "id": ITEM_ID,
        "url": "https://example.test/item-store",
        "source": "example.test",
        "type": "book",
        "title": title,
        "description": "Description de test.",
        "price": 12.5,
        "rating": 4,
        "in_stock": True,
        "author": None,
        "site_category": "Fiction",
        "tags": ["test"],
        "published_date": None,
        "scraped_at": "2026-12-19T12:00:00Z",
        "category": "Fiction",
        "category_score": 0.8,
        "entities": entities or [],
    }


@pytest.fixture
def nettoyer():
    """Supprime l'item de test avant et après chaque test."""
    def _purge():
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM items WHERE id = :id"), {"id": ITEM_ID})

    _purge()
    yield
    _purge()


def test_save_records_upsert_et_entites(nettoyer):
    n = save_records(
        [
            _enregistrement(
                entities=[{"text": "Ada", "label": "PER", "score": 0.9}]
            )
        ]
    )
    assert n == 1

    # Deuxième passage : mise à jour du titre et remplacement des entités.
    save_records(
        [
            _enregistrement(
                title="Titre mis à jour",
                entities=[{"text": "Londres", "label": "LOC", "score": 0.7}],
            )
        ]
    )

    with engine.connect() as conn:
        item = conn.execute(
            text("SELECT title FROM items WHERE id = :id"),
            {"id": ITEM_ID},
        ).one()
        entites = conn.execute(
            text("SELECT text, label FROM entities WHERE item_id = :id"),
            {"id": ITEM_ID},
        ).all()

    assert item.title == "Titre mis à jour"
    assert len(entites) == 1
    assert entites[0].text == "Londres"
    assert entites[0].label == "LOC"


def test_start_et_finish_run():
    run_id = start_run()
    finish_run(run_id, status="ok", n_items=3, message="terminé")

    with engine.connect() as conn:
        row = conn.execute(
            text(
                """
                SELECT status, n_items, message, finished_at
                FROM pipeline_runs
                WHERE id = :id
                """
            ),
            {"id": run_id},
        ).one()

    assert row.status == "ok"
    assert row.n_items == 3
    assert row.message == "terminé"
    assert row.finished_at is not None

    with engine.begin() as conn:
        conn.execute(
            text("DELETE FROM pipeline_runs WHERE id = :id"),
            {"id": run_id},
        )
