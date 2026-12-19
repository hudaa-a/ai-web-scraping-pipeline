"""Intelligence : modèles NLP, genres prédits, confiance et entités."""

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# Permet d'importer api_client, theme et ui depuis dashboard/.
DOSSIER_DASHBOARD = Path(__file__).resolve().parents[1]
if str(DOSSIER_DASHBOARD) not in sys.path:
    sys.path.insert(0, str(DOSSIER_DASHBOARD))

from api_client import get, get_all_items
from theme import ENTITY_COLORS, VIOLET
from ui import empty_state, entity_badges, glow_line, section_label

# Métriques du classifieur, issues du notebook d'évaluation (notebooks/).
MODELE_CLASSIF = "distilbert-base-uncased"
N_GENRES = 10
ACCURACY_TEST = 0.673
F1_MACRO_TEST = 0.571
N_LIVRES_TEST = 101

MODELE_ZEROSHOT = "valhalla/distilbart-mnli-12-3"
MODELE_NER = "dslim/bert-base-NER"
SEUIL_NER = 0.80

MSG_VIDE = (
    "En attente de l'analyse IA",
    "Les genres et les entités apparaîtront après le lancement du pipeline complet.",
)


def charger_stats():
    """Lit /stats, ou None si l'API échoue."""
    try:
        return get("/stats")
    except Exception:
        return None


def charger_items():
    """Lit tous les items, ou une liste vide si l'API échoue."""
    try:
        return get_all_items()
    except Exception:
        return []


def afficher_vide():
    """Carte d'attente commune aux graphiques sans données IA."""
    st.markdown(empty_state(*MSG_VIDE), unsafe_allow_html=True)


def carte_modele(titre, texte):
    """Carte vitrée d'un modèle, avec bordure haute violette."""
    return (
        '<div class="glass glass-model">'
        f'{section_label("MODÈLE")}'
        f'<div class="model-title">{titre}</div>'
        f'<p class="model-text">{texte}</p>'
        "</div>"
    )


def afficher_modeles():
    """Trois cartes côte à côte : classification, zero-shot, NER."""
    cartes = [
        (
            "Classification de genre",
            f"{MODELE_CLASSIF} fine-tuné · {N_GENRES} genres · "
            f"accuracy {ACCURACY_TEST:.3f} · F1 macro {F1_MACRO_TEST:.3f} "
            f"sur {N_LIVRES_TEST} livres de test.",
        ),
        (
            "Zero-shot des citations",
            f"{MODELE_ZEROSHOT}, sans entraînement.",
        ),
        (
            "Entités nommées",
            f"{MODELE_NER} · labels PER, LOC, ORG, MISC · seuil {SEUIL_NER:.2f}.",
        ),
    ]
    colonnes = st.columns(3)
    for colonne, (titre, texte) in zip(colonnes, cartes):
        with colonne:
            st.markdown(carte_modele(titre, texte), unsafe_allow_html=True)


def graphique_genres(stats):
    """Barres horizontales violettes des genres prédits, triées."""
    lignes = [
        ligne
        for ligne in (stats.get("by_category") or [])
        if ligne.get("category")
    ]
    if not lignes:
        afficher_vide()
        return

    df = pd.DataFrame(lignes).sort_values("count", ascending=True)
    fig = px.bar(
        df,
        x="count",
        y="category",
        orientation="h",
        color_discrete_sequence=[VIOLET],
        labels={"count": "Items", "category": "Genre"},
        title="Genres prédits",
    )
    fig.update_layout(template="trace", showlegend=False)
    st.plotly_chart(fig, use_container_width=True)


def graphique_confiance(items):
    """Histogramme violet des scores de confiance du modèle."""
    scores = [
        item["category_score"]
        for item in items
        if item.get("category_score") is not None
    ]
    if not scores:
        afficher_vide()
        return

    fig = px.histogram(
        x=scores,
        nbins=12,
        color_discrete_sequence=[VIOLET],
        labels={"x": "Score", "y": "Items"},
        title="Confiance du modèle",
    )
    fig.update_layout(template="trace", showlegend=False, yaxis_title="Items")
    st.plotly_chart(fig, use_container_width=True)


def graphique_entites(stats):
    """Top 15 des entités, barres colorées par label, plus légende."""
    lignes = stats.get("top_entities") or []
    if not lignes:
        afficher_vide()
        return

    df = pd.DataFrame(lignes).sort_values("count", ascending=True)
    fig = px.bar(
        df,
        x="count",
        y="text",
        orientation="h",
        color="label",
        color_discrete_map=ENTITY_COLORS,
        labels={"count": "Occurrences", "text": "Entité", "label": "Label"},
        title="Entités les plus fréquentes",
    )
    fig.update_layout(template="trace")
    st.plotly_chart(fig, use_container_width=True)

    # Légende : une pastille par label NER.
    legende = [
        {"text": label, "label": label}
        for label in ("PER", "LOC", "ORG", "MISC")
    ]
    st.markdown(entity_badges(legende), unsafe_allow_html=True)


def main():
    """Assemble les cartes modèles, les graphiques de genres et les entités."""
    st.markdown(
        section_label("MODULE 03 · DEEP LEARNING & NLP"),
        unsafe_allow_html=True,
    )
    st.title("Intelligence")

    afficher_modeles()
    st.markdown(glow_line(), unsafe_allow_html=True)

    stats = charger_stats()
    if not stats:
        afficher_vide()
        return

    col_genres, col_score = st.columns(2)
    with col_genres:
        graphique_genres(stats)
    with col_score:
        graphique_confiance(charger_items())

    st.markdown(glow_line(), unsafe_allow_html=True)
    graphique_entites(stats)


main()
