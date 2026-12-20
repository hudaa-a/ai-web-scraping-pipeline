"""Point d'entrée du dashboard TRACE : thème, santé de l'API, navigation."""

import sys
from pathlib import Path

import streamlit as st

# Streamlit place dashboard/ sur sys.path ; on le garantit aussi pour les vues.
DOSSIER_DASHBOARD = Path(__file__).resolve().parent
if str(DOSSIER_DASHBOARD) not in sys.path:
    sys.path.insert(0, str(DOSSIER_DASHBOARD))

from api_client import api_ok
from theme import inject_css
from ui import section_label

st.set_page_config(
    page_title="TRACE · Web to Intelligence",
    page_icon="◈",
    layout="wide",
)

inject_css()


def afficher_api_injoignable():
    """Carte d'erreur si /health ne répond pas, puis arrêt de l'application."""
    st.markdown(
        '<div class="glass glass-error">'
        f'{section_label("API")}'
        '<div class="kpi-value" style="font-size:28px">API injoignable</div>'
        '<p class="hero-lead">Lancez le serveur FastAPI depuis la racine du dépôt :</p>'
        '<p class="label-tech" style="margin-top:12px">uvicorn api.main:app --reload</p>'
        "</div>",
        unsafe_allow_html=True,
    )
    st.stop()


def barre_laterale():
    """Logo TRACE, slogan, puis navigation multipage."""
    st.sidebar.markdown(
        '<div class="logo-trace">TRACE</div>'
        f'{section_label("Web scraping · Deep Learning · NLP")}',
        unsafe_allow_html=True,
    )


if not api_ok():
    afficher_api_injoignable()

barre_laterale()

# Navigation : Observatoire est la page par défaut.
pages = [
    st.Page("views/observatoire.py", title="Observatoire", default=True),
    st.Page("views/explorer.py", title="Explorer"),
    st.Page("views/intelligence.py", title="Intelligence"),
    st.Page("views/pipeline_view.py", title="Pipeline"),
]
st.navigation(pages).run()
