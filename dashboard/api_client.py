"""Client HTTP du dashboard : uniquement l'API FastAPI, jamais PostgreSQL."""

import os

import requests
import streamlit as st
from dotenv import load_dotenv

# Charge API_URL depuis .env s'il existe.
load_dotenv()
API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")


def _params_propres(params):
    """Retire les paramètres vides ou None avant l'appel HTTP."""
    return {
        cle: valeur
        for cle, valeur in (params or {}).items()
        if valeur is not None and valeur != ""
    }


@st.cache_data(ttl=30)
def get(path, params=None):
    """GET JSON vers l'API (timeout 10 s). Les réponses sont mises en cache 30 s."""
    reponse = requests.get(
        f"{API_URL}{path}",
        params=_params_propres(params),
        timeout=10,
    )
    reponse.raise_for_status()
    return reponse.json()


def post(path, params=None):
    """POST vers l'API, sans cache. Renvoie (status_code, json)."""
    try:
        reponse = requests.post(
            f"{API_URL}{path}",
            params=_params_propres(params),
            timeout=10,
        )
    except requests.RequestException:
        return 0, None

    try:
        corps = reponse.json()
    except ValueError:
        corps = None
    return reponse.status_code, corps


def api_ok():
    """True si /health répond status=ok, False sinon (aucune exception levée)."""
    try:
        reponse = requests.get(f"{API_URL}/health", timeout=10)
        return reponse.ok and reponse.json().get("status") == "ok"
    except (requests.RequestException, ValueError):
        return False


def get_all_items(**filtres):
    """Parcourt /items par pages de 500 jusqu'à atteindre le total annoncé."""
    items = []
    offset = 0

    while True:
        page = get("/items", {**filtres, "limit": 500, "offset": offset})
        lot = page.get("items") or []
        items.extend(lot)
        total = page.get("total", 0)
        offset += 500
        # Arrêt si on a tout lu, ou si une page revient vide.
        if offset >= total or not lot:
            break

    return items
