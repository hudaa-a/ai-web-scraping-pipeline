"""Observatoire : vue d'ensemble du pipeline à partir de /stats."""

import html
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# Permet d'importer api_client, theme et ui depuis dashboard/.
DOSSIER_DASHBOARD = Path(__file__).resolve().parents[1]
if str(DOSSIER_DASHBOARD) not in sys.path:
    sys.path.insert(0, str(DOSSIER_DASHBOARD))

from api_client import get
from theme import AMBER, CYAN
from ui import empty_state, glow_line, kpi_card, pipeline_flow, section_label


def charger_stats():
    """Lit /stats, ou None si l'API échoue."""
    try:
        return get("/stats")
    except Exception:
        return None


def _somme(lignes):
    """Somme des champs count d'une liste de groupes."""
    return sum(int(ligne.get("count") or 0) for ligne in (lignes or []))


def _pipeline_en_cours(stats):
    """True si le dernier lancement a le statut running."""
    runs = stats.get("last_runs") or []
    if not runs:
        return False
    return (runs[0].get("status") or "").lower() == "running"


def _etat(chiffre, en_cours):
    """waiting si le chiffre vaut 0, running si le pipeline tourne, sinon done."""
    if en_cours:
        return "running"
    if not chiffre:
        return "waiting"
    return "done"


def etapes_pipeline(stats):
    """Construit les 5 étapes COLLECT → EXPLORE avec les vrais chiffres."""
    totaux = stats.get("totals") or {}
    n_items = int(totaux.get("n_items") or 0)
    n_collecte = _somme(stats.get("by_source"))
    n_classes = _somme(stats.get("by_category"))
    en_cours = _pipeline_en_cours(stats)

    return [
        {
            "nom": "COLLECT",
            "etat": _etat(n_collecte, en_cours),
            "chiffre": n_collecte,
            "phrase": "2 sources web",
        },
        {
            "nom": "CLEAN",
            "etat": _etat(n_items, en_cours),
            "chiffre": n_items,
            "phrase": "normalisés en 17 champs",
        },
        {
            "nom": "UNDERSTAND",
            "etat": _etat(n_classes, en_cours),
            "chiffre": n_classes,
            "phrase": "classés par l'IA",
        },
        {
            "nom": "STORE",
            "etat": _etat(n_items, en_cours),
            "chiffre": n_items,
            "phrase": "dans PostgreSQL",
        },
        {
            "nom": "EXPLORE",
            "etat": _etat(n_items, en_cours),
            "chiffre": n_items,
            "phrase": "API FastAPI",
        },
    ]


def afficher_hero():
    """En-tête de l'observatoire."""
    st.markdown(
        f"{section_label('WEB INTELLIGENCE OBSERVATORY')}"
        '<div class="hero-title">TRACE</div>'
        '<p class="hero-lead">De la page web brute à l\'information structurée, par le Deep Learning.</p>',
        unsafe_allow_html=True,
    )


def afficher_kpis(stats):
    """Quatre cartes : items, livres, citations, prix moyen."""
    totaux = stats.get("totals") or {}
    prix = totaux.get("avg_price")
    prix_txt = "—" if prix is None else f"{float(prix):.2f} £"

    colonnes = st.columns(4)
    cartes = [
        ("Items", totaux.get("n_items") or 0, "catalogue", CYAN),
        ("Livres", totaux.get("n_books") or 0, "books.toscrape.com", CYAN),
        ("Citations", totaux.get("n_quotes") or 0, "quotes.toscrape.com", CYAN),
        ("Prix moyen", prix_txt, "livres uniquement", AMBER),
    ]
    for colonne, (label, valeur, sous_titre, couleur) in zip(colonnes, cartes):
        with colonne:
            st.markdown(
                kpi_card(label, valeur, sous_titre, couleur),
                unsafe_allow_html=True,
            )


def carte_sources(stats):
    """Petit donut Plotly des items par source."""
    st.markdown(
        f'<div class="glass">{section_label("Sources")}</div>',
        unsafe_allow_html=True,
    )
    lignes = stats.get("by_source") or []
    if not lignes:
        st.markdown(
            empty_state("Sources", "Aucune source n'est encore disponible."),
            unsafe_allow_html=True,
        )
        return

    fig = px.pie(
        pd.DataFrame(lignes),
        names="source",
        values="count",
        hole=0.62,
    )
    fig.update_layout(template="trace", showlegend=True, margin=dict(l=8, r=8, t=8, b=8))
    st.plotly_chart(fig, width="stretch")


def carte_dernier_run(stats):
    """Statut, date et nombre d'items du dernier lancement."""
    st.markdown(
        f'<div class="glass">{section_label("Dernier lancement")}</div>',
        unsafe_allow_html=True,
    )
    runs = stats.get("last_runs") or []
    if not runs:
        st.markdown(
            empty_state(
                "Dernier lancement",
                "Aucun lancement de pipeline n'a encore été enregistré.",
            ),
            unsafe_allow_html=True,
        )
        return

    run = runs[0]
    statut = html.escape(str(run.get("status") or "—"))
    date = html.escape(str(run.get("started_at") or "—"))
    n_items = run.get("n_items")
    n_txt = "—" if n_items is None else html.escape(str(n_items))
    st.markdown(
        '<div class="glass">'
        f'{section_label("Statut")}'
        f'<div class="kpi-value" style="font-size:28px">{statut}</div>'
        f'<p class="hero-lead">Date · {date}</p>'
        f'<p class="hero-lead">Items · {n_txt}</p>'
        "</div>",
        unsafe_allow_html=True,
    )


def main():
    """Assemble le hero, le pipeline, les KPI et les deux cartes du bas."""
    stats = charger_stats()
    if not stats:
        st.markdown(
            empty_state("Observatoire", "Les statistiques sont indisponibles."),
            unsafe_allow_html=True,
        )
        return

    afficher_hero()
    st.markdown(glow_line(), unsafe_allow_html=True)
    st.markdown(pipeline_flow(etapes_pipeline(stats)), unsafe_allow_html=True)
    st.markdown(glow_line(), unsafe_allow_html=True)
    afficher_kpis(stats)
    st.markdown(glow_line(), unsafe_allow_html=True)

    col_sources, col_run = st.columns(2)
    with col_sources:
        carte_sources(stats)
    with col_run:
        carte_dernier_run(stats)


main()
