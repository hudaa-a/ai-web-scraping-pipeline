"""Pipeline : control room, lancement et historique des runs."""

import html
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

# Permet d'importer api_client, theme et ui depuis dashboard/.
DOSSIER_DASHBOARD = Path(__file__).resolve().parents[1]
if str(DOSSIER_DASHBOARD) not in sys.path:
    sys.path.insert(0, str(DOSSIER_DASHBOARD))

from api_client import get, post
from theme import AMBER, CORAL, CYAN, MUTED, VIOLET
from ui import empty_state, pipeline_flow, section_label

# Choix hors catalogue, affichés en premier et en dernier dans la liste des sites.
SITE_ORIGINE = "Sources d'origine — livres + citations JS"
SITE_LIBRE = "Autre site — adresse libre"

# Couleur du badge selon le type d'enregistrement.
COULEURS_TYPE = {
    "book": CYAN,
    "quote": VIOLET,
    "product": AMBER,
}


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
    """Mêmes 5 étapes que l'Observatoire, avec les chiffres de /stats."""
    totaux = stats.get("totals") or {}
    n_items = int(totaux.get("n_items") or 0)
    n_collecte = _somme(stats.get("by_source"))
    n_sources = len(stats.get("by_source") or [])
    n_classes = _somme(stats.get("by_category"))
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


def _parse_date(valeur):
    """Convertit une date ISO en datetime, ou None."""
    if not valeur:
        return None
    texte = str(valeur).replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(texte)
    except ValueError:
        return None


def _duree(debut, fin):
    """Durée lisible entre started_at et finished_at."""
    t0 = _parse_date(debut)
    t1 = _parse_date(fin)
    if t0 is None:
        return "—"
    if t1 is None:
        return "en cours"
    secondes = int((t1 - t0).total_seconds())
    if secondes < 60:
        return f"{secondes} s"
    minutes, reste = divmod(secondes, 60)
    return f"{minutes} min {reste} s"


def _couleur_statut(statut):
    """CYAN si succès, AMBER si running, CORAL si échec."""
    valeur = (statut or "").lower()
    if valeur in ("success", "ok", "done"):
        return CYAN
    if valeur == "running":
        return AMBER
    if valeur in ("failed", "error", "ko"):
        return CORAL
    return MUTED


def charger_sources():
    """Lit /sources, ou None si l'API échoue."""
    try:
        return get("/sources")
    except Exception:
        return None


def _message_api(corps):
    """Extrait le message d'erreur renvoyé par FastAPI."""
    if not isinstance(corps, dict):
        return "L'API a refusé la collecte."
    detail = corps.get("detail")
    if isinstance(detail, str) and detail:
        return detail
    if isinstance(detail, list):
        morceaux = []
        for item in detail:
            if isinstance(item, dict):
                morceaux.append(str(item.get("msg") or item))
            else:
                morceaux.append(str(item))
        return " ".join(morceaux) or "L'API a refusé la collecte."
    return "L'API a refusé la collecte."


def _badge_type(type_item):
    """Badge coloré book / quote / product."""
    couleur = COULEURS_TYPE.get(type_item, MUTED)
    texte = html.escape(str(type_item or "—"))
    return (
        f'<span class="badge" style="color:{couleur};'
        f'background:{couleur}26;border-color:{couleur}">{texte}</span>'
    )


def _carte_erreur(message):
    """Carte CORAL avec le message renvoyé par l'API."""
    st.markdown(
        '<div class="glass glass-error">'
        f'{section_label("COLLECTE")}'
        f'<p class="msg-coral">{html.escape(str(message))}</p>'
        "</div>",
        unsafe_allow_html=True,
    )


def carte_lancement():
    """Carte Nouvelle collecte : site, page ou URL, puis POST /run-pipeline."""
    st.markdown(
        '<div class="glass">'
        f'{section_label("NOUVELLE COLLECTE")}'
        '<div class="kpi-value" style="font-size:28px">Nouvelle collecte</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    catalogue = charger_sources()
    if not catalogue:
        st.markdown(
            empty_state("Sources", "Le catalogue des sites est indisponible."),
            unsafe_allow_html=True,
        )
        return

    noms_sites = [SITE_ORIGINE] + [groupe["site"] for groupe in catalogue] + [SITE_LIBRE]
    site = st.selectbox("Site", noms_sites)

    pages = []
    page = None
    adresse = ""
    nom_collecte = site

    if site == SITE_LIBRE:
        adresse = st.text_input("Adresse de la page", placeholder="https://…")
        st.markdown(
            f'<p style="color:{MUTED};margin:8px 0 0 0">'
            "Le texte principal sera extrait, puis analysé par l'IA "
            "(sujet et entités). robots.txt respecté."
            "</p>",
            unsafe_allow_html=True,
        )
        nom_collecte = adresse or "Autre site"
        avec_scraping = True
    elif site == SITE_ORIGINE:
        avec_scraping = st.toggle("Relancer aussi le scraping", value=True)
        nom_collecte = "Sources d'origine"
    else:
        groupe = next(item for item in catalogue if item["site"] == site)
        pages = groupe.get("pages") or []
        labels = [p.get("label") or p.get("key") for p in pages]
        # La clé dépend du site : la liste des pages se réinitialise au changement.
        label_page = st.selectbox("Page", labels, key=f"page_{site}")
        page = next(p for p in pages if (p.get("label") or p.get("key")) == label_page)
        nom_collecte = page.get("label") or page.get("key")
        url_page = html.escape(str(page.get("url") or ""))
        technique = html.escape(str(page.get("technique") or ""))
        st.markdown(
            f'<p><a href="{url_page}" target="_blank" rel="noopener noreferrer">{url_page}</a></p>'
            f"{_badge_type(page.get('type'))}"
            f'<div class="label-tech">{technique}</div>',
            unsafe_allow_html=True,
        )
        avec_scraping = st.toggle("Relancer aussi le scraping", value=True)

    if st.button("Lancer la collecte"):
        params = {"skip_scrape": not avec_scraping}
        if site == SITE_LIBRE:
            if not adresse.strip():
                _carte_erreur("Indiquez l'adresse de la page.")
                return
            params = {"url": adresse.strip(), "skip_scrape": False}
        elif site != SITE_ORIGINE:
            params["sources"] = [page["key"]]

        statut, corps = post("/run-pipeline", params)
        if statut == 202:
            st.toast(f"Collecte de {nom_collecte} lancée")
            st.cache_data.clear()
        elif statut == 422:
            _carte_erreur(_message_api(corps))
        else:
            _carte_erreur(
                f"Impossible de lancer la collecte (statut {statut})."
            )


def frise_runs(stats):
    """Frise verticale des 5 derniers lancements."""
    runs = (stats or {}).get("last_runs") or []
    if not runs:
        st.markdown(
            empty_state(
                "Historique",
                "Aucun lancement de pipeline n'a encore été enregistré.",
            ),
            unsafe_allow_html=True,
        )
        return

    blocs = []
    for run in runs:
        couleur = _couleur_statut(run.get("status"))
        date = html.escape(str(run.get("started_at") or "—"))
        duree = html.escape(_duree(run.get("started_at"), run.get("finished_at")))
        n_items = run.get("n_items")
        n_txt = "—" if n_items is None else html.escape(str(n_items))
        statut_brut = (run.get("status") or "").lower()
        statut = html.escape(str(run.get("status") or "—"))
        message = run.get("message")
        # Un échec affiche le message d'erreur (robots.txt, texte trop court…).
        if statut_brut in ("failed", "error", "ko") and message:
            ligne_message = (
                f'<div class="msg-coral">{html.escape(str(message))}</div>'
            )
        elif message:
            ligne_message = (
                f'<div class="timeline-meta">{html.escape(str(message))}</div>'
            )
        else:
            ligne_message = ""
        blocs.append(
            '<div class="timeline-item">'
            f'<span class="timeline-dot" style="background:{couleur}"></span>'
            f'<div class="timeline-date">{date}</div>'
            f'<div class="timeline-meta">{statut} · {duree} · {n_txt} items</div>'
            f"{ligne_message}"
            "</div>"
        )

    st.markdown(
        f'<div class="glass"><div class="timeline">{"".join(blocs)}</div></div>',
        unsafe_allow_html=True,
    )


def main():
    """Assemble le flux, le lancement, l'historique et le bouton Actualiser."""
    st.markdown(section_label("CONTROL ROOM"), unsafe_allow_html=True)
    st.title("Pipeline")

    stats = charger_stats()
    if stats:
        st.markdown(pipeline_flow(etapes_pipeline(stats)), unsafe_allow_html=True)
    else:
        st.markdown(
            empty_state("Pipeline", "Les statistiques sont indisponibles."),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    carte_lancement()

    st.subheader("Historique")
    frise_runs(stats)

    if st.button("Actualiser"):
        st.cache_data.clear()
        st.rerun()


main()
