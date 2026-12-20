"""Tests de l'API FastAPI (api.main)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.db import engine
from api.main import app
from api.store import save_records

RACINE = Path(__file__).resolve().parents[1]
FICHIER_SAMPLE = RACINE / "data" / "sample.json"

client = TestClient(app)


def _db_disponible():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        # Toute erreur de connexion (y compris UnicodeDecodeError sous Windows) :
        # les tests API sont alors ignorés proprement.
        return False


pytestmark = pytest.mark.skipif(
    not _db_disponible(),
    reason="PostgreSQL indisponible",
)


def _supprimer_samples():
    """Supprime les items d'exemple (les entités suivent en CASCADE)."""
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM items WHERE id LIKE 'sample-%'"))


@pytest.fixture(scope="module", autouse=True)
def charger_sample():
    """Charge data/sample.json, enrichit le premier item, puis nettoie."""
    with open(FICHIER_SAMPLE, encoding="utf-8") as fichier:
        records = json.load(fichier)

    # Le premier enregistrement reçoit une catégorie et l'entité London.
    records[0]["category"] = "Fiction"
    records[0]["entities"] = [{"text": "London", "label": "LOC", "score": 0.99}]
    # Dates distinctes pour tester le filtre date_from.
    records[0]["published_date"] = "2024-06-15"
    records[1]["published_date"] = "2019-01-01"
    save_records(records)

    yield

    _supprimer_samples()


def test_health():
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json() == {"status": "ok"}


def test_pagination_limit_5():
    reponse = client.get("/items", params={"limit": 5})
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["total"] >= 20
    assert len(data["items"]) == 5


def test_recherche_london():
    reponse = client.get("/items", params={"q": "London"})
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


def test_min_price_30():
    reponse = client.get("/items", params={"min_price": 30, "limit": 500})
    assert reponse.status_code == 200
    items = reponse.json()["items"]
    assert items
    for item in items:
        assert item["price"] is not None
        assert item["price"] >= 30


def test_detail_sample_book_00_avec_london():
    reponse = client.get("/items/sample-book-00")
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["id"] == "sample-book-00"
    assert data["category"] == "Fiction"
    textes = [entite["text"] for entite in data["entities"]]
    assert "London" in textes
    london = next(entite for entite in data["entities"] if entite["text"] == "London")
    assert london["label"] == "LOC"
    assert london["score"] == 0.99


def test_item_inconnu_404():
    reponse = client.get("/items/id-inconnu")
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == "Item introuvable"


def test_sort_malveillant_422():
    reponse = client.get("/items", params={"sort": "id;drop"})
    assert reponse.status_code == 422


def test_stats_au_moins_20_items():
    reponse = client.get("/stats")
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["totals"]["n_items"] >= 20


def test_stats_by_type():
    reponse = client.get("/stats")
    assert reponse.status_code == 200
    by_type = reponse.json()["by_type"]
    assert by_type
    types = {ligne["type"] for ligne in by_type}
    assert "book" in types
    assert "quote" in types
    for ligne in by_type:
        assert {"type", "count", "avg_price"} <= set(ligne)
        assert ligne["count"] >= 1
        if ligne["type"] in ("quote", "article"):
            assert ligne["avg_price"] is None


def test_sources_trois_sites_quatorze_pages():
    reponse = client.get("/sources")
    assert reponse.status_code == 200
    data = reponse.json()
    assert len(data) == 3
    assert sum(len(site["pages"]) for site in data) == 14
    page = data[0]["pages"][0]
    assert {"key", "label", "url", "type", "technique"} <= set(page)


def test_run_pipeline_source_inconnue_422():
    reponse = client.post("/run-pipeline", params={"sources": "inconnu"})
    assert reponse.status_code == 422
    detail = reponse.json()["detail"]
    assert "inconnu" in detail
    assert "books_all" in detail


def test_run_pipeline_url_locale_422():
    reponse = client.post("/run-pipeline", params={"url": "http://localhost:8000"})
    assert reponse.status_code == 422
    assert reponse.json()["detail"]


def test_run_pipeline_sources_et_url_422():
    reponse = client.post(
        "/run-pipeline",
        params={"sources": "books_all", "url": "https://example.com"},
    )
    assert reponse.status_code == 422


def test_date_from_filtre_les_items():
    reponse = client.get("/items", params={"date_from": "2024-01-01", "limit": 500})
    assert reponse.status_code == 200
    items = reponse.json()["items"]
    ids = [item["id"] for item in items]
    assert "sample-book-00" in ids
    assert "sample-book-01" not in ids
    for item in items:
        assert item["published_date"] is not None
        assert item["published_date"] >= "2024-01-01"
