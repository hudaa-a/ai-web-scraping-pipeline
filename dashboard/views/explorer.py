"""Explorer : recherche, filtres, tableau et vue signature brut → structuré."""

import html
import math
import re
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
    "Produits": "product",
    "Articles": "article",
}

# Libellé de la prédiction selon le type d'item.
LIBELLES_CATEGORIE = {
    "book": "Genre prédit",
    "quote": "Thème",
    "product": "Usage prédit",
    "article": "Sujet",
}

# Libellé du filtre de catégorie selon le type choisi.
LIBELLES_FILTRE = {
    "book": "Genre",
    "quote": "Thème",
    "product": "Usage",
    "article": "Thème",
}

# Devise du curseur et du tableau selon le type.
DEVISES = {
    "book": "£",
    "product": "$",
}


def _vide(valeur):
    """True si la valeur est absente, NaN ou le texte None."""
    if valeur is None:
        return True
    if isinstance(valeur, float) and pd.isna(valeur):
        return True
    return str(valeur) == "None"


def _etoiles(note):
    """Convertit une note 1-5 en étoiles ★, ou — si absente."""
    if _vide(note):
        return "—"
    return "★" * int(note)


def _nettoyer_article(texte):
    """Retire les lignes de tableau Markdown qui ne contiennent que |, - et espaces."""
    texte = str(texte or "")
    lignes = []
    for ligne in texte.splitlines():
        depouillee = ligne.strip()
        if depouillee and set(depouillee) <= {"|", "-", " "}:
            continue
        lignes.append(ligne)
    texte = "\n".join(lignes)
    # Séparateur aplati sur une seule ligne, par exemple |---|---|.
    texte = re.sub(r"\|[\s|-]*-{3,}[\s|-]*\|*", " ", texte)
    return re.sub(r" {2,}", " ", texte).strip()


def _prix_txt(item):
    """Affiche le prix en £ pour un livre, en $ pour un produit, sinon —."""
    prix = item.get("price")
    if _vide(prix):
        return "—"
    devise = DEVISES.get(item.get("type"), "")
    return f"{devise}{float(prix):.2f}"


def _libelle_categorie(type_item):
    """Libellé de la catégorie prédite selon le type."""
    return LIBELLES_CATEGORIE.get(type_item, "Catégorie")


def _categories_depuis_items(items):
    """Catégories distinctes des items chargés, triées par ordre alphabétique."""
    noms = sorted({item["category"] for item in items if item.get("category")})
    return noms


def _sources_depuis_items(items):
    """Sites distincts des items chargés, triés par ordre alphabétique."""
    return sorted({item["source"] for item in items if item.get("source")})


def _items_du_site(items, site):
    """Items du site choisi, ou tous les items si le site vaut Tous."""
    if not site or site == "Tous":
        return items
    return [item for item in items if item.get("source") == site]


def _revenir_a_tous(cle, options):
    """Si la valeur mémorisée n'est plus dans la liste, revient à Tous."""
    if cle in st.session_state and st.session_state[cle] not in options:
        st.session_state[cle] = "Tous"


def _prix_max(items):
    """Plus grand prix du type, arrondi au-dessus. Au moins 1 s'il n'y a aucun prix."""
    prix = [float(item["price"]) for item in items if not _vide(item.get("price"))]
    if not prix:
        return 1
    return max(1, math.ceil(max(prix)))


def barre_recherche():
    """Grande barre de recherche plein texte."""
    return st.text_input(
        "Recherche",
        placeholder="Rechercher dans tout le catalogue… ex. London, tablet, love, deep learning",
        label_visibility="collapsed",
    )


def choisir_type():
    """Sélecteur de type. Renvoie le code API, ou None pour Tous."""
    type_choix = st.segmented_control(
        "Type",
        options=["Tous", "Livres", "Citations", "Produits", "Articles"],
        default="Tous",
    )
    return TYPES.get(type_choix or "Tous")


def charger_items_type(type_api):
    """Charge les items du type choisi, pour construire les filtres."""
    params = {}
    if type_api:
        params["type"] = type_api
    try:
        return get_all_items(**params)
    except Exception:
        return None


def ligne_filtres(type_api, items_type):
    """Filtres adaptés au type : site, catégorie, prix, tri, dates des articles."""
    montrer_prix = type_api in ("book", "product")
    if montrer_prix:
        col_site, col_genre, col_prix, col_tri = st.columns(4)
    else:
        col_site, col_genre, col_tri = st.columns(3)

    libelle_filtre = LIBELLES_FILTRE.get(type_api, "Catégorie")
    # La liste Site ne propose que les sites qui ont des items de ce type.
    options_sites = ["Tous"] + _sources_depuis_items(items_type)
    cle_site = f"filtre_site_{type_api or 'tous'}"
    _revenir_a_tous(cle_site, options_sites)
    with col_site:
        site = st.selectbox("Site", options_sites, key=cle_site)

    # La liste Catégorie dépend du type et du site choisis.
    items_site = _items_du_site(items_type, site)
    options_categories = ["Tous"] + _categories_depuis_items(items_site)
    cle_categorie = f"filtre_categorie_{type_api or 'tous'}"
    _revenir_a_tous(cle_categorie, options_categories)
    with col_genre:
        genre = st.selectbox(
            libelle_filtre,
            options_categories,
            key=cle_categorie,
        )

    prix = None
    prix_max = None
    if montrer_prix:
        prix_max = _prix_max(items_type)
        devise = DEVISES[type_api]
        with col_prix:
            prix = st.slider(
                f"Prix ({devise})",
                0,
                prix_max,
                (0, prix_max),
                key=f"filtre_prix_{type_api}",
            )
    with col_tri:
        tri = st.selectbox("Tri", list(TRIS.keys()))

    date_from = None
    date_to = None
    # Les dates de publication n'existent que pour les articles.
    if type_api == "article":
        col_debut, col_fin = st.columns(2)
        with col_debut:
            date_from = st.date_input("Publié à partir du", value=None)
        with col_fin:
            date_to = st.date_input("Publié jusqu'au", value=None)

    filtres = {"sort": TRIS[tri]}
    if type_api:
        filtres["type"] = type_api
    if site != "Tous":
        filtres["source"] = site
    if genre != "Tous":
        filtres["category"] = genre
    # Sans ce garde-fou, les items sans prix (price = null) disparaîtraient.
    if prix is not None and tuple(prix) != (0, prix_max):
        filtres["min_price"] = prix[0]
        filtres["max_price"] = prix[1]
    if date_from:
        filtres["date_from"] = date_from.isoformat()
    if date_to:
        filtres["date_to"] = date_to.isoformat()
    return filtres


def _dans_periode(item, date_from, date_to):
    """True si published_date est dans [date_from, date_to]."""
    publie = item.get("published_date")
    if not publie:
        return False
    publie = str(publie)[:10]
    if date_from and publie < date_from:
        return False
    if date_to and publie > date_to:
        return False
    return True


def charger_items(recherche, filtres):
    """Charge tous les items correspondant à la recherche et aux filtres."""
    params = dict(filtres)
    date_from = params.pop("date_from", None)
    date_to = params.pop("date_to", None)
    if recherche:
        params["q"] = recherche
    try:
        items = get_all_items(**params)
    except Exception:
        return None, 0

    if date_from or date_to:
        items = [item for item in items if _dans_periode(item, date_from, date_to)]
    return items, len(items)


def tableau_items(items):
    """Affiche le dataframe sélectionnable et renvoie l'index de ligne choisi."""
    tableau = pd.DataFrame(items)
    tableau["rating"] = [_etoiles(item.get("rating")) for item in items]
    tableau["prix"] = [_prix_txt(item) for item in items]

    evenement = st.dataframe(
        tableau,
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        column_order=[
            "title",
            "type",
            "source",
            "category",
            "category_score",
            "prix",
            "rating",
            "url",
        ],
        column_config={
            "title": "Titre",
            "type": "Type",
            "source": "Site",
            "category": "Catégorie",
            "category_score": st.column_config.ProgressColumn(
                "Confiance IA",
                min_value=0,
                max_value=1,
                format="%.2f",
            ),
            "prix": "Prix",
            "rating": "Note",
            "url": st.column_config.LinkColumn("Lien", display_text="ouvrir ↗"),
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
    texte = item.get("description") or ""
    if item.get("type") == "article":
        texte = _nettoyer_article(texte)
    description = highlight_entities(
        texte,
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
    """Colonne droite : sortie du modèle (catégorie, score, attributs, entités)."""
    categorie = item.get("category")
    libelle = _libelle_categorie(item.get("type"))
    if categorie:
        badge = (
            f'<span class="badge" style="color:{VIOLET};'
            f'background:{VIOLET}26;border-color:{VIOLET}">'
            f"{html.escape(str(categorie))}</span>"
        )
        confiance = _barre_confiance(item.get("category_score"))
        score = item.get("category_score")
        score_txt = f"{score:.2f}" if isinstance(score, (int, float)) else "—"
        genre_html = (
            f'<div class="label-tech">{html.escape(libelle)}</div>'
            + badge
            + confiance
            + f'<div class="label-tech">score {html.escape(score_txt)}</div>'
        )
    else:
        genre_html = (
            f'<div class="label-tech">{html.escape(libelle)}</div>'
            '<p class="muted-wait">En attente de l\'analyse IA</p>'
        )

    prix_txt = _prix_txt(item)
    note_txt = _etoiles(item.get("rating"))
    badges = entity_badges(item.get("entities") or [])
    if not badges:
        badges = '<p class="muted-wait">Aucune entité extraite.</p>'

    lignes_extra = [
        f'<div class="struct-row">Prix · {html.escape(prix_txt)}</div>',
        f'<div class="struct-row">Note · {html.escape(note_txt)}</div>',
    ]
    auteur = item.get("author")
    if auteur:
        lignes_extra.append(
            f'<div class="struct-row">Auteur · {html.escape(str(auteur))}</div>'
        )
    publie = item.get("published_date")
    if publie:
        lignes_extra.append(
            f'<div class="struct-row">Date de publication · {html.escape(str(publie)[:10])}</div>'
        )

    st.markdown(
        '<div class="glass">'
        f'{section_label("STRUCTURED · SORTIE DU MODÈLE")}'
        f"{genre_html}"
        + "".join(lignes_extra)
        + f'<div style="margin-top:14px">{badges}</div>'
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
    type_api = choisir_type()
    items_type = charger_items_type(type_api)
    if items_type is None:
        st.markdown(
            empty_state("Explorer", "Impossible de charger les items."),
            unsafe_allow_html=True,
        )
        return

    filtres = ligne_filtres(type_api, items_type)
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
