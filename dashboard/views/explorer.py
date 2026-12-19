"""Explorer : recherche, filtres, tableau et vue signature brut → structuré."""

import html
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Permet d'importer api_client, theme et ui depuis dashboard/.
DOSSIER_DASHBOARD = Path(__file__).resolve().parents[1]
if str(DOSSIER_DASHBOARD) not in sys.path:
    sys.path.insert(0, str(DOSSIER_DASHBOARD))

from api_client import get, get_all_items
from theme import VIOLET
from ui import (
    empty_state,
    entity_badges,
    glow_line,
    highlight_entities,
    section_label,
)

PRIX_DEFAUT = (0, 100)

# Libellés du selectbox de tri → paramètre sort de l'API.
TRIS = {
    "récents": "scraped_at",
    "prix": "price",
    "note": "rating",
    "confiance IA": "category_score",
}

# Libellés du segmented_control → paramètre type de l'API.
TYPES = {
    "Tous": None,
    "Livres": "book",
    "Citations": "quote",
}


def _etoiles(note):
    """Convertit une note 1-5 en étoiles ★, ou None si absente."""
    if note is None or pd.isna(note):
        return None
    return "★" * int(note)


def _categories():
    """Liste des genres prédits, ou liste vide si l'API échoue."""
    try:
        lignes = get("/categories") or []
    except Exception:
        return []
    return [ligne["category"] for ligne in lignes if ligne.get("category")]


def barre_recherche():
    """Grande barre de recherche plein texte."""
    return st.text_input(
        "Recherche",
        placeholder="Rechercher dans les livres et citations… ex. London, love, war",
        label_visibility="collapsed",
    )


def ligne_filtres():
    """Filtres type, genre, prix et tri. Le prix n'est envoyé que s'il a bougé."""
    col_type, col_genre, col_prix, col_tri = st.columns(4)

    with col_type:
        type_choix = st.segmented_control(
            "Type",
            options=["Tous", "Livres", "Citations"],
            default="Tous",
        )
    with col_genre:
        genre = st.selectbox("Genre prédit", ["Tous"] + _categories())
    with col_prix:
        prix = st.slider("Prix (£)", 0, 100, PRIX_DEFAUT)
    with col_tri:
        tri = st.selectbox("Tri", list(TRIS.keys()))

    filtres = {"sort": TRIS[tri]}
    type_api = TYPES.get(type_choix or "Tous")
    if type_api:
        filtres["type"] = type_api
    if genre != "Tous":
        filtres["category"] = genre
    # Sans ce garde-fou, les citations (price = null) disparaîtraient.
    if tuple(prix) != PRIX_DEFAUT:
        filtres["min_price"] = prix[0]
        filtres["max_price"] = prix[1]
    return filtres


def charger_items(recherche, filtres):
    """Charge tous les items correspondant à la recherche et aux filtres."""
    params = dict(filtres)
    if recherche:
        params["q"] = recherche
    try:
        items = get_all_items(**params)
        return items, len(items)
    except Exception:
        return None, 0


def tableau_items(items):
    """Affiche le dataframe sélectionnable et renvoie l'index de ligne choisi."""
    tableau = pd.DataFrame(items)
    tableau["rating"] = tableau["rating"].apply(_etoiles)

    evenement = st.dataframe(
        tableau,
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        column_order=[
            "title",
            "type",
            "category",
            "category_score",
            "price",
            "rating",
            "url",
        ],
        column_config={
            "title": "Titre",
            "type": "Type",
            "category": "Genre prédit",
            "category_score": st.column_config.ProgressColumn(
                "Confiance IA",
                min_value=0,
                max_value=1,
                format="%.2f",
            ),
            "price": st.column_config.NumberColumn("Prix", format="£%.2f"),
            "rating": "Note",
            "url": st.column_config.LinkColumn("Source", display_text="ouvrir ↗"),
        },
    )

    lignes = evenement.selection.rows
    if lignes:
        return lignes[0]
    # Aucune sélection : on montre le premier résultat.
    return 0


def charger_detail(item_id):
    """Lit /items/{id} avec les entités, ou None en cas d'erreur."""
    try:
        return get(f"/items/{item_id}")
    except Exception:
        return None


def carte_raw(item):
    """Colonne gauche : texte collecté, entités surlignées dans la description."""
    titre = html.escape(str(item.get("title") or "Sans titre"))
    source = html.escape(str(item.get("source") or "—"))
    description = highlight_entities(
        item.get("description") or "",
        item.get("entities") or [],
    )
    if not description:
        description = html.escape("Pas de description.")

    st.markdown(
        '<div class="glass">'
        f'{section_label("RAW · TEXTE COLLECTÉ")}'
        f'<div class="raw-title">{titre}</div>'
        f'<div class="label-tech">{source}</div>'
        f'<div class="raw-text">{description}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def _barre_confiance(score):
    """Barre de confiance VIOLET, largeur proportionnelle au score 0-1."""
    if not isinstance(score, (int, float)):
        largeur = 0
    else:
        largeur = max(0, min(100, float(score) * 100))
    return (
        '<div class="confidence-track">'
        f'<div class="confidence-fill" style="width:{largeur:.1f}%"></div>'
        "</div>"
    )


def carte_structured(item):
    """Colonne droite : sortie du modèle (genre, score, attributs, entités)."""
    categorie = item.get("category")
    if categorie:
        badge = (
            f'<span class="badge" style="color:{VIOLET};'
            f'background:{VIOLET}26;border-color:{VIOLET}">'
            f"{html.escape(str(categorie))}</span>"
        )
        confiance = _barre_confiance(item.get("category_score"))
        score = item.get("category_score")
        score_txt = f"{score:.2f}" if isinstance(score, (int, float)) else "—"
        genre_html = badge + confiance + f'<div class="label-tech">score {html.escape(score_txt)}</div>'
    else:
        genre_html = '<p class="muted-wait">En attente de l\'analyse IA</p>'

    prix = item.get("price")
    prix_txt = "—" if prix is None else f"£{float(prix):.2f}"
    note = item.get("rating")
    note_txt = "—" if note is None else ("★" * int(note))
    auteur_ou_genre = item.get("author") or item.get("site_category") or "—"
    badges = entity_badges(item.get("entities") or [])
    if not badges:
        badges = f'<p class="muted-wait">Aucune entité extraite.</p>'

    st.markdown(
        '<div class="glass">'
        f'{section_label("STRUCTURED · SORTIE DU MODÈLE")}'
        f"{genre_html}"
        f'<div class="struct-row">Prix · {html.escape(prix_txt)}</div>'
        f'<div class="struct-row">Note · {html.escape(note_txt)}</div>'
        f'<div class="struct-row">Auteur / genre · {html.escape(str(auteur_ou_genre))}</div>'
        f'<div style="margin-top:14px">{badges}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def fleche_verticale():
    """Séparateur lumineux vertical entre les deux cartes."""
    st.markdown(
        '<div class="explore-arrow">'
        '<div class="explore-arrow-line"></div>'
        '<div class="explore-arrow-head">↓</div>'
        '<div class="explore-arrow-line"></div>'
        "</div>",
        unsafe_allow_html=True,
    )


def vue_signature(item):
    """Vue brut → structuré, puis JSON du contrat."""
    st.markdown(glow_line(), unsafe_allow_html=True)
    col_raw, col_fleche, col_struct = st.columns([5, 0.6, 5])
    with col_raw:
        carte_raw(item)
    with col_fleche:
        fleche_verticale()
    with col_struct:
        carte_structured(item)

    with st.expander("Voir le JSON du contrat"):
        st.json(item)


def main():
    """Assemble la recherche, les filtres, le tableau et la fiche de l'item."""
    st.markdown(section_label("MODULE 05 · EXPLORE"), unsafe_allow_html=True)
    st.title("Explorer")

    recherche = barre_recherche()
    filtres = ligne_filtres()
    items, total = charger_items(recherche, filtres)

    if items is None:
        st.markdown(
            empty_state("Explorer", "Impossible de charger les items."),
            unsafe_allow_html=True,
        )
        return

    st.markdown(
        f'<div class="label-tech">{html.escape(str(total))} résultat(s)</div>',
        unsafe_allow_html=True,
    )

    if not items:
        st.markdown(
            empty_state("Aucun résultat", "Aucun item ne correspond à ces filtres."),
            unsafe_allow_html=True,
        )
        return

    index = tableau_items(items)
    if index >= len(items):
        index = 0

    detail = charger_detail(items[index]["id"])
    if not detail:
        st.markdown(
            empty_state("Fiche", "Impossible de charger le détail de cet item."),
            unsafe_allow_html=True,
        )
        return

    vue_signature(detail)


main()
