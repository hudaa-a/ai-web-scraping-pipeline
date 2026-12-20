"""Explorer : recherche, filtres, tableau et vue signature brut → structuré."""

import html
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

PRIX_DEFAUT = (0, 2000)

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


def _etoiles(note):
    """Convertit une note 1-5 en étoiles ★, ou — si absente."""
    if note is None or pd.isna(note):
        return "—"
    return "★" * int(note)


def _nettoyer_article(texte):
    """Retire les lignes de tableau Markdown et réduit les espaces multiples."""
    texte = str(texte or "")
    # Certains articles arrivent sans saut de ligne : on rétablit les lignes du tableau.
    if "\n" not in texte and re.search(r"\|[\s:|-]*-{3,}", texte):
        texte = re.sub(r"\s*\|\s*", "\n| ", texte)

    lignes = []
    for ligne in texte.splitlines():
        depouillee = ligne.strip()
        # Ligne de tableau : commence par |, ou ne contient que |, - et espaces.
        if depouillee.startswith("|"):
            # Si la prose suit la dernière cellule, on la conserve.
            reste = depouillee.rsplit("|", 1)[-1].strip()
            if reste and (len(reste) > 80 or ". " in reste):
                lignes.append(reste)
            continue
        if depouillee and set(depouillee) <= {"|", "-", " "}:
            continue
        lignes.append(ligne)
    return re.sub(r" {2,}", " ", "\n".join(lignes)).strip()


def _prix_txt(item):
    """Affiche le prix en $ (webscraper.io), en £ (books.toscrape.com), ou —."""
    prix = item.get("price")
    if prix is None or (isinstance(prix, float) and pd.isna(prix)):
        return "—"
    source = item.get("source") or ""
    if source == "webscraper.io":
        return f"${float(prix):.2f}"
    if source == "books.toscrape.com":
        return f"£{float(prix):.2f}"
    return f"{float(prix):.2f}"


def _libelle_categorie(type_item):
    """Libellé de la catégorie prédite selon le type."""
    return LIBELLES_CATEGORIE.get(type_item, "Catégorie")


def _categories():
    """Liste des catégories prédites, ou liste vide si l'API échoue."""
    try:
        lignes = get("/categories") or []
    except Exception:
        return []
    return [ligne["category"] for ligne in lignes if ligne.get("category")]


def _sources():
    """Liste des sites de /stats by_source, ou liste vide si l'API échoue."""
    try:
        stats = get("/stats") or {}
    except Exception:
        return []
    return [
        ligne["source"]
        for ligne in (stats.get("by_source") or [])
        if ligne.get("source")
    ]


def barre_recherche():
    """Grande barre de recherche plein texte."""
    return st.text_input(
        "Recherche",
        placeholder="Rechercher dans le catalogue… ex. London, love, laptop, scraping",
        label_visibility="collapsed",
    )


def ligne_filtres():
    """Filtres type, site, catégorie, prix, tri, et dates pour les articles."""
    type_choix = st.segmented_control(
        "Type",
        options=["Tous", "Livres", "Citations", "Produits", "Articles"],
        default="Tous",
    )
    type_api = TYPES.get(type_choix or "Tous")

    # Les articles n'ont pas de prix : on masque le curseur.
    if type_api == "article":
        col_site, col_genre, col_tri = st.columns(3)
        prix = PRIX_DEFAUT
    else:
        col_site, col_genre, col_prix, col_tri = st.columns(4)

    with col_site:
        site = st.selectbox("Site", ["Tous"] + _sources())
    with col_genre:
        genre = st.selectbox("Catégorie", ["Tous"] + _categories())
    if type_api != "article":
        with col_prix:
            prix = st.slider("Prix", 0, 2000, PRIX_DEFAUT)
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
    if tuple(prix) != PRIX_DEFAUT:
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

    # L'API actuelle ignore date_from / date_to : on filtre aussi côté dashboard.
    if date_from or date_to:
        items = [item for item in items if _dans_periode(item, date_from, date_to)]
    return items, len(items)


def tableau_items(items):
    """Affiche le dataframe sélectionnable et renvoie l'index de ligne choisi."""
    tableau = pd.DataFrame(items)
    tableau["rating"] = tableau["rating"].apply(_etoiles)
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
    note = item.get("rating")
    note_txt = "—" if note is None else ("★" * int(note))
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
