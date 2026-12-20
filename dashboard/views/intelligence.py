"""Intelligence : modèles NLP, catégories prédites, confiance et entités."""

import sys
from collections import Counter
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# Permet d'importer api_client, theme et ui depuis dashboard/.
DOSSIER_DASHBOARD = Path(__file__).resolve().parents[1]
if str(DOSSIER_DASHBOARD) not in sys.path:
    sys.path.insert(0, str(DOSSIER_DASHBOARD))

from api_client import get, get_all_items
from theme import AMBER, CORAL, CYAN, ENTITY_COLORS, VIOLET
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

# Tableau de comparaison du notebook : classe majoritaire, zero-shot, fine-tuné.
COMPARAISON_MODELES = [
    {"approche": "Classe majoritaire", "accuracy": 0.217822, "f1_macro": 0.035772},
    {"approche": "Zero-shot distilbart-mnli", "accuracy": 0.326733, "f1_macro": 0.236042},
    {"approche": "DistilBERT fine-tuné", "accuracy": 0.673267, "f1_macro": 0.570645},
]

# Libellés du sélecteur → paramètre type de get_all_items.
TYPES_GRAPH = {
    "Livres": "book",
    "Citations": "quote",
    "Produits": "product",
    "Articles": "article",
}

# Couleurs TRACE par type, sans vert.
COULEURS_TYPE = {
    "Livres": CYAN,
    "Citations": VIOLET,
    "Produits": AMBER,
    "Articles": CORAL,
}

LIBELLES_TYPE = {
    "book": "Livres",
    "quote": "Citations",
    "product": "Produits",
    "article": "Articles",
}

MSG_VIDE = (
    "En attente de l'analyse IA",
    "Les catégories et les entités apparaîtront après le lancement du pipeline complet.",
)


def charger_stats():
    """Lit /stats, ou None si l'API échoue."""
    try:
        return get("/stats")
    except Exception:
        return None


def charger_items(type_item=None):
    """Lit les items d'un type, ou tous les items, ou une liste vide si l'API échoue."""
    try:
        if type_item:
            return get_all_items(type=type_item)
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
    """Deux fiches de classification, puis la fiche NER."""
    cartes = [
        (
            "Classification de genre (livres)",
            f"{MODELE_CLASSIF} fine-tuné · {N_GENRES} genres · "
            f"accuracy {ACCURACY_TEST:.3f} · F1 macro {F1_MACRO_TEST:.3f} "
            f"sur {N_LIVRES_TEST} livres de test.",
        ),
        (
            "Zero-shot : citations, produits et articles",
            f"{MODELE_ZEROSHOT}, sans entraînement.",
        ),
    ]
    colonnes = st.columns(2)
    for colonne, (titre, texte) in zip(colonnes, cartes):
        with colonne:
            st.markdown(carte_modele(titre, texte), unsafe_allow_html=True)

    st.markdown(
        carte_modele(
            "Entités nommées",
            f"{MODELE_NER} · labels PER, LOC, ORG, MISC · seuil {SEUIL_NER:.2f}.",
        ),
        unsafe_allow_html=True,
    )


def afficher_comparaison():
    """Tableau des accuracy et F1 macro du notebook d'évaluation."""
    st.markdown(section_label("COMPARAISON DES MODÈLES"), unsafe_allow_html=True)
    tableau = pd.DataFrame(COMPARAISON_MODELES)
    st.dataframe(
        tableau,
        hide_index=True,
        width="stretch",
        column_config={
            "approche": "Approche",
            "accuracy": st.column_config.NumberColumn("Accuracy", format="%.6f"),
            "f1_macro": st.column_config.NumberColumn("F1 macro", format="%.6f"),
        },
    )


def graphique_categories():
    """Barres horizontales des catégories prédites, un type à la fois."""
    type_choix = st.segmented_control(
        "Type",
        options=list(TYPES_GRAPH.keys()),
        default="Livres",
        key="intelligence_type_categories",
    )
    type_item = TYPES_GRAPH.get(type_choix or "Livres")
    items = charger_items(type_item)
    comptes = Counter(
        item["category"] for item in items if item.get("category")
    )
    if not comptes:
        afficher_vide()
        return

    df = pd.DataFrame(
        [{"category": nom, "count": n} for nom, n in comptes.items()]
    ).sort_values("count", ascending=True)
    fig = px.bar(
        df,
        x="count",
        y="category",
        orientation="h",
        color_discrete_sequence=[VIOLET],
        labels={"count": "Items", "category": "Catégorie"},
        title="Catégories prédites par l'IA",
    )
    fig.update_layout(template="trace", showlegend=False)
    st.plotly_chart(fig, width="stretch")


def graphique_confiance(items):
    """Histogramme des scores de confiance, coloré par type."""
    lignes = []
    for item in items:
        if item.get("category_score") is None:
            continue
        lignes.append(
            {
                "score": item["category_score"],
                "type": LIBELLES_TYPE.get(item.get("type"), "Autre"),
            }
        )
    if not lignes:
        afficher_vide()
        return

    fig = px.histogram(
        pd.DataFrame(lignes),
        x="score",
        color="type",
        nbins=12,
        color_discrete_map=COULEURS_TYPE,
        labels={"score": "Score", "type": "Type", "count": "Items"},
        title="Confiance du modèle",
    )
    fig.update_layout(template="trace", yaxis_title="Items")
    st.plotly_chart(fig, width="stretch")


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
    st.plotly_chart(fig, width="stretch")

    # Légende : une pastille par label NER.
    legende = [
        {"text": label, "label": label}
        for label in ("PER", "LOC", "ORG", "MISC")
    ]
    st.markdown(entity_badges(legende), unsafe_allow_html=True)


def main():
    """Assemble les fiches modèles, la comparaison, les graphiques et les entités."""
    st.markdown(
        section_label("MODULE 03 · DEEP LEARNING & NLP"),
        unsafe_allow_html=True,
    )
    st.title("Intelligence")

    afficher_modeles()
    st.markdown(glow_line(), unsafe_allow_html=True)
    afficher_comparaison()
    st.markdown(glow_line(), unsafe_allow_html=True)

    stats = charger_stats()
    if not stats:
        afficher_vide()
        return

    col_genres, col_score = st.columns(2)
    with col_genres:
        graphique_categories()
    with col_score:
        graphique_confiance(charger_items())

    st.markdown(glow_line(), unsafe_allow_html=True)
    graphique_entites(stats)


main()
