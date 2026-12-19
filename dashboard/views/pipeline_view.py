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
from theme import AMBER, CORAL, CYAN, MUTED
from ui import empty_state, pipeline_flow, section_label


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


def carte_lancement():
    """Toggle scraping + bouton qui POST /run-pipeline."""
    # Les widgets Streamlit ne peuvent pas vivre dans le HTML : la carte glass
    # encadre visuellement le bloc, les contrôles restent juste en dessous.
    st.markdown(
        '<div class="glass">'
        f'{section_label("LANCEMENT")}'
        '<p class="model-text">Le pipeline tourne en arrière-plan via l\'API.</p>'
        "</div>",
        unsafe_allow_html=True,
    )
    avec_scraping = st.toggle("Relancer aussi le scraping (plus long)", value=False)
    if st.button("Lancer le pipeline"):
        statut, _corps = post("/run-pipeline", {"skip_scrape": not avec_scraping})
        if statut == 202:
            st.toast("Pipeline lancé en arrière-plan")
            st.cache_data.clear()
        else:
            st.markdown(
                f'<p class="msg-coral">Impossible de lancer le pipeline '
                f"(statut {html.escape(str(statut))}).</p>",
                unsafe_allow_html=True,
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
        message = html.escape(str(run.get("message") or "—"))
        statut = html.escape(str(run.get("status") or "—"))
        blocs.append(
            '<div class="timeline-item">'
            f'<span class="timeline-dot" style="background:{couleur}"></span>'
            f'<div class="timeline-date">{date}</div>'
            f'<div class="timeline-meta">{statut} · {duree} · {n_txt} items</div>'
            f'<div class="timeline-meta">{message}</div>'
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
