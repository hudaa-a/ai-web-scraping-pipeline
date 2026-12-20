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

from api_client import get, get_all_items
from theme import AMBER, CORAL, CYAN, MUTED, VIOLET
from ui import glow_line, kpi_card, pipeline_flow, section_label

# Cartes KPI de même hauteur, sous-titres sur une seule ligne
CSS_KPI = """
<style>
.kpi-observatoire {
    height: 100%;
    min-height: 148px;
    display: flex;
    flex-direction: column;
    box-sizing: border-box;
}
.kpi-observatoire .kpi-value {
    white-space: nowrap;
    font-size: clamp(22px, 2.2vw, 38px);
}
.kpi-observatoire .kpi-sous-titre {
    font-size: 9px;
    letter-spacing: 0.08em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 100%;
}
.kpi-observatoire .kpi-bar {
    margin-top: auto;
}
div[data-testid="stHorizontalBlock"]:has(.kpi-observatoire) > div[data-testid="column"],
div[data-testid="stHorizontalBlock"]:has(.kpi-observatoire) [data-testid="stVerticalBlock"] {
    height: 100%;
}
</style>
"""

LIBELLES_TYPES = {
    "book": "Livres",
    "quote": "Citations",
    "product": "Produits",
    "article": "Articles",
}


def etat_vide(titre, texte):
    """Carte TRACE pour des données absentes, sans icône."""
    return (
        '<div class="glass" style="text-align:center">'
        f'<div class="label-tech">{html.escape(str(titre))}</div>'
        f'<p style="color:{MUTED};margin:8px 0 0 0">{html.escape(str(texte))}</p>'
        "</div>"
    )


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


def _somme_by_type(by_type):
    """Additionne les counts de by_type, liste ou dictionnaire."""
    if isinstance(by_type, dict):
        total = 0
        for valeur in by_type.values():
            if isinstance(valeur, dict):
                total += int(valeur.get("count") or 0)
            else:
                total += int(valeur or 0)
        return total
    return _somme(by_type)


def _n_classes(stats):
    """Compte les items classés : by_category, sinon by_type, sinon get_all_items."""
    by_category = stats.get("by_category") or []
    if by_category:
        return _somme(by_category)

    by_type = stats.get("by_type")
    if by_type:
        return _somme_by_type(by_type)

    try:
        items = get_all_items()
    except Exception:
        return 0
    return sum(1 for item in items if item.get("category") not in (None, ""))


def etapes_pipeline(stats):
    """Construit les 5 étapes COLLECT vers EXPLORE avec les vrais chiffres."""
    totaux = stats.get("totals") or {}
    n_items = int(totaux.get("n_items") or 0)
    n_collecte = _somme(stats.get("by_source"))
    n_classes = _n_classes(stats)
    n_sources = len(stats.get("by_source") or [])
    en_cours = _pipeline_en_cours(stats)

    return [
        {
            "nom": "COLLECT",
            "etat": _etat(n_collecte, en_cours),
            "chiffre": n_collecte,
            "phrase": f"{n_sources} sources web",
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


def _prix_depuis_by_type(by_type, type_cherche):
    """Lit le prix moyen d'un type dans by_type, liste ou dictionnaire."""
    if isinstance(by_type, dict):
        bloc = by_type.get(type_cherche) or {}
        if isinstance(bloc, dict):
            return bloc.get("avg_price")
        return None
    for ligne in by_type or []:
        if (ligne.get("type") or "") == type_cherche:
            return ligne.get("avg_price")
    return None


def _texte_prix(valeur, symbole):
    """Formate un prix moyen, ou un tiret s'il est absent."""
    if valeur is None:
        return "—"
    return f"{symbole}{float(valeur):.2f}"


def _carte_kpi(label, valeur, sous_titre, couleur):
    """Carte KPI TRACE, avec sous-titre sur une seule ligne."""
    carte = kpi_card(label, valeur, sous_titre, couleur)
    carte = carte.replace('<div class="glass">', '<div class="glass kpi-observatoire">', 1)
    # Le sous-titre est le second label-tech de la carte.
    premier = carte.find('<div class="label-tech">')
    second = carte.find('<div class="label-tech">', premier + 1)
    if second >= 0:
        carte = (
            carte[:second]
            + '<div class="label-tech kpi-sous-titre" title="'
            + html.escape(str(sous_titre))
            + '">'
            + carte[second + len('<div class="label-tech">') :]
        )
    return carte


def afficher_kpis(stats):
    """Cinq cartes : items, livres, citations, produits, articles."""
    totaux = stats.get("totals") or {}

    st.markdown(CSS_KPI, unsafe_allow_html=True)
    colonnes = st.columns(5)
    cartes = [
        ("Items", totaux.get("n_items") or 0, "catalogue complet", CYAN),
        ("Livres", totaux.get("n_books") or 0, "books.toscrape.com", CYAN),
        ("Citations", totaux.get("n_quotes") or 0, "quotes.toscrape.com", VIOLET),
        ("Produits", totaux.get("n_products") or 0, "webscraper.io", AMBER),
        ("Articles", totaux.get("n_articles") or 0, "adresse libre", CORAL),
    ]
    for colonne, (label, valeur, sous_titre, couleur) in zip(colonnes, cartes):
        with colonne:
            st.markdown(
                _carte_kpi(label, valeur, sous_titre, couleur),
                unsafe_allow_html=True,
            )

    # Prix séparés par devise, seulement si /stats expose by_type
    by_type = stats.get("by_type")
    if by_type:
        prix_livres = _texte_prix(_prix_depuis_by_type(by_type, "book"), "£")
        prix_produits = _texte_prix(_prix_depuis_by_type(by_type, "product"), "$")
        st.markdown(
            f'<p class="label-tech" style="margin-top:12px">'
            f"Prix moyen livres {html.escape(prix_livres)} · produits {html.escape(prix_produits)}"
            f"</p>",
            unsafe_allow_html=True,
        )


def _donut(lignes, noms, valeurs, couleurs=None):
    """Donut Plotly commun aux sources et aux types."""
    fig = px.pie(
        pd.DataFrame(lignes),
        names=noms,
        values=valeurs,
        hole=0.62,
        color=noms if couleurs else None,
        color_discrete_map=couleurs,
        color_discrete_sequence=[CYAN, VIOLET, AMBER, CORAL],
    )
    fig.update_layout(template="trace", showlegend=True, margin=dict(l=8, r=8, t=8, b=8))
    st.plotly_chart(fig, width="stretch")


def carte_sources(stats):
    """Petit donut Plotly des items par source."""
    st.markdown(
        f'<div class="glass">{section_label("Sources")}</div>',
        unsafe_allow_html=True,
    )
    lignes = stats.get("by_source") or []
    if not lignes:
        st.markdown(
            etat_vide("Sources", "Aucune source n'est encore disponible."),
            unsafe_allow_html=True,
        )
        return
    _donut(lignes, "source", "count")


def _lignes_types(stats):
    """Construit la répartition par type depuis by_type, sinon depuis totals."""
    by_type = stats.get("by_type")
    if isinstance(by_type, list) and by_type:
        lignes = []
        for ligne in by_type:
            type_item = ligne.get("type")
            if type_item in LIBELLES_TYPES:
                lignes.append(
                    {
                        "type": LIBELLES_TYPES[type_item],
                        "count": int(ligne.get("count") or 0),
                    }
                )
        return lignes

    totaux = stats.get("totals") or {}
    return [
        {"type": "Livres", "count": int(totaux.get("n_books") or 0)},
        {"type": "Citations", "count": int(totaux.get("n_quotes") or 0)},
        {"type": "Produits", "count": int(totaux.get("n_products") or 0)},
        {"type": "Articles", "count": int(totaux.get("n_articles") or 0)},
    ]


def carte_types(stats):
    """Donut de la répartition des items par type de contenu."""
    st.markdown(
        f'<div class="glass">{section_label("Répartition par type")}</div>',
        unsafe_allow_html=True,
    )
    lignes = [ligne for ligne in _lignes_types(stats) if ligne["count"] > 0]
    if not lignes:
        st.markdown(
            etat_vide("Répartition par type", "Aucun type n'est encore disponible."),
            unsafe_allow_html=True,
        )
        return
    couleurs = {
        "Livres": CYAN,
        "Citations": VIOLET,
        "Produits": AMBER,
        "Articles": CORAL,
    }
    _donut(lignes, "type", "count", couleurs)


def carte_dernier_run(stats):
    """Statut, date et nombre d'items du dernier lancement."""
    st.markdown(
        f'<div class="glass">{section_label("Dernier lancement")}</div>',
        unsafe_allow_html=True,
    )
    runs = stats.get("last_runs") or []
    if not runs:
        st.markdown(
            etat_vide(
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
    """Assemble le hero, le pipeline, les KPI et les cartes du bas."""
    stats = charger_stats()
    if not stats:
        st.markdown(
            etat_vide("Observatoire", "Les statistiques sont indisponibles."),
            unsafe_allow_html=True,
        )
        return

    afficher_hero()
    st.markdown(glow_line(), unsafe_allow_html=True)
    st.markdown(pipeline_flow(etapes_pipeline(stats)), unsafe_allow_html=True)
    st.markdown(glow_line(), unsafe_allow_html=True)
    afficher_kpis(stats)
    st.markdown(glow_line(), unsafe_allow_html=True)

    col_sources, col_types = st.columns(2)
    with col_sources:
        carte_sources(stats)
    with col_types:
        carte_types(stats)

    st.markdown(glow_line(), unsafe_allow_html=True)
    carte_dernier_run(stats)


main()
