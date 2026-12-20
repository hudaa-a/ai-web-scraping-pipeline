"""Thème visuel du dashboard : couleurs, CSS et template Plotly.

C'est le seul endroit où le style est défini. Aucun vert n'est utilisé.
"""

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# Fonds et surfaces
BG = "#080D17"
SURFACE = "#101C2C"

# Accents : données, IA, actions, erreurs
CYAN = "#72DDF4"
VIOLET = "#B39AFF"
AMBER = "#F3B968"
CORAL = "#F28C9D"

# Texte
WHITE = "#F1F5FC"
MUTED = "#94A8BD"

# Couleurs des entités NER selon le label
ENTITY_COLORS = {
    "PER": VIOLET,
    "LOC": CYAN,
    "ORG": AMBER,
    "MISC": MUTED,
}

# Piles de polices, avec secours système si Google Fonts est indisponible
POLICE_TITRE = '"Space Grotesk", "Segoe UI", sans-serif'
POLICE_TEXTE = 'Inter, "Segoe UI", sans-serif'
POLICE_TECH = '"JetBrains Mono", Consolas, monospace'


def inject_css():
    """Injecte tout le CSS du dashboard en un seul appel."""
    st.markdown(
        f"""
        <style>
        @import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Space+Grotesk:wght@500;600;700&display=swap");

        /* Fond général : deux halos très doux, cyan à gauche, violet à droite */
        .stApp {{
            background-color: {BG};
            background-image:
                radial-gradient(ellipse at top left, rgba(114, 221, 244, 0.10), transparent 52%),
                radial-gradient(ellipse at top right, rgba(179, 154, 255, 0.10), transparent 52%);
            background-attachment: fixed;
            color: {WHITE};
            font-family: {POLICE_TEXTE};
        }}

        h1, h2, h3, h4 {{
            font-family: {POLICE_TITRE};
            color: {WHITE};
        }}

        /* Barre latérale vitrée, sans masquer le header (bouton d'ouverture) */
        [data-testid="stSidebar"] {{
            background: rgba(16, 28, 44, 0.85);
            border-right: 1px solid rgba(114, 221, 244, 0.10);
        }}

        /* Logo et slogan au-dessus de la navigation multipage */
        [data-testid="stSidebarContent"] {{
            display: flex;
            flex-direction: column;
        }}
        [data-testid="stSidebarHeader"] {{
            order: 1;
        }}
        [data-testid="stSidebarUserContent"] {{
            order: 2;
        }}
        [data-testid="stSidebarNav"] {{
            order: 3;
        }}

        header[data-testid="stHeader"] {{
            background: transparent;
        }}

        #MainMenu, footer {{
            visibility: hidden;
        }}

        /* Carte vitrée réutilisable */
        .glass {{
            background: rgba(17, 28, 44, 0.55);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(114, 221, 244, 0.12);
            border-radius: 18px;
            padding: 20px;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
        }}

        .label-tech {{
            font-family: {POLICE_TECH};
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            color: {MUTED};
        }}

        .glow-line {{
            height: 1px;
            background: linear-gradient(90deg, transparent, {CYAN}, transparent);
            margin: 28px 0;
            border: 0;
        }}

        .kpi-value {{
            font-family: {POLICE_TITRE};
            font-size: 38px;
            color: {WHITE};
            line-height: 1.15;
        }}

        .badge {{
            display: inline-block;
            padding: 3px 10px;
            margin: 0 8px 8px 0;
            border-radius: 999px;
            border: 1px solid currentColor;
            font-size: 0.82rem;
            font-weight: 500;
        }}

        /* Seule animation du thème : halo ambre de l'étape en cours */
        @keyframes pulse {{
            0% {{ box-shadow: 0 0 0 0 rgba(243, 185, 104, 0.55); }}
            70% {{ box-shadow: 0 0 0 10px rgba(243, 185, 104, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(243, 185, 104, 0); }}
        }}

        .node-running {{
            animation: pulse 1.8s ease-out infinite;
        }}

        /* Boutons : contour ambre, fond ambre léger au survol */
        .stButton > button,
        [data-testid="stBaseButton-secondary"] {{
            background: transparent;
            border: 1px solid {AMBER};
            color: {AMBER};
        }}

        .stButton > button:hover,
        [data-testid="stBaseButton-secondary"]:hover {{
            background: rgba(243, 185, 104, 0.15);
            border: 1px solid {AMBER};
            color: {AMBER};
        }}

        /* Pipeline horizontal : cercles reliés par une ligne lumineuse */
        .pipeline-flow {{
            display: flex;
            align-items: flex-start;
            gap: 0;
            width: 100%;
        }}

        .pipeline-step {{
            flex: 1;
            min-width: 0;
        }}

        .pipeline-track {{
            display: flex;
            align-items: center;
            margin-bottom: 10px;
        }}

        .pipeline-node {{
            width: 14px;
            height: 14px;
            border-radius: 50%;
            flex-shrink: 0;
            box-sizing: border-box;
        }}

        .pipeline-node.done {{
            background: {CYAN};
            border: 1px solid {CYAN};
        }}

        .pipeline-node.waiting {{
            background: transparent;
            border: 1px solid {MUTED};
        }}

        .pipeline-node.running {{
            background: {AMBER};
            border: 1px solid {AMBER};
        }}

        .pipeline-link {{
            flex: 1;
            height: 1px;
            margin: 0 8px;
            background: linear-gradient(90deg, {CYAN}, rgba(114, 221, 244, 0.15));
        }}

        .pipeline-value {{
            font-family: {POLICE_TITRE};
            font-size: 1.25rem;
            color: {WHITE};
            margin: 4px 0;
        }}

        .pipeline-text {{
            color: {MUTED};
            font-size: 0.85rem;
        }}

        .kpi-bar {{
            height: 2px;
            margin-top: 14px;
            border-radius: 999px;
        }}

        .empty-icon {{
            font-size: 1.4rem;
            color: {MUTED};
            margin-bottom: 8px;
        }}

        /* Logo de la barre latérale : dégradé cyan → violet */
        .logo-trace {{
            font-family: {POLICE_TITRE};
            font-size: 2rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            background: linear-gradient(90deg, {CYAN}, {VIOLET});
            -webkit-background-clip: text;
            background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0 0 6px 0;
        }}

        /* Titre très grand de l'observatoire */
        .hero-title {{
            font-family: {POLICE_TITRE};
            font-size: 4.4rem;
            font-weight: 700;
            line-height: 0.95;
            color: {WHITE};
            margin: 8px 0 12px 0;
        }}

        .hero-lead {{
            color: {MUTED};
            font-size: 1.05rem;
            max-width: 42rem;
            margin: 0;
        }}

        /* Carte d'erreur API, bordure corail */
        .glass-error {{
            border-color: {CORAL};
        }}

        /* Grande barre de recherche de l'Explorer */
        [data-testid="stTextInput"] input {{
            font-size: 1.12rem;
            padding: 0.85rem 1rem;
            min-height: 3.1rem;
        }}

        /* Flèche verticale lumineuse entre RAW et STRUCTURED */
        .explore-arrow {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            min-height: 240px;
            height: 100%;
        }}
        .explore-arrow-line {{
            width: 1px;
            flex: 1;
            min-height: 90px;
            background: linear-gradient(180deg, transparent, {CYAN}, {VIOLET}, transparent);
        }}
        .explore-arrow-head {{
            color: {CYAN};
            font-size: 1.2rem;
            line-height: 1;
            text-shadow: 0 0 12px rgba(114, 221, 244, 0.65);
        }}

        .raw-title {{
            font-family: {POLICE_TITRE};
            font-size: 1.35rem;
            color: {WHITE};
            margin: 10px 0 6px 0;
        }}
        .raw-text {{
            color: {WHITE};
            line-height: 1.55;
            margin-top: 14px;
        }}

        /* Barre de confiance IA, remplissage violet */
        .confidence-track {{
            height: 6px;
            border-radius: 999px;
            background: rgba(148, 168, 189, 0.18);
            margin: 10px 0 14px 0;
            overflow: hidden;
        }}
        .confidence-fill {{
            height: 100%;
            background: {VIOLET};
            border-radius: 999px;
        }}
        .muted-wait {{
            color: {MUTED};
            margin: 10px 0 14px 0;
        }}
        .struct-row {{
            color: {WHITE};
            margin: 6px 0;
        }}

        /* Cartes modèles : liseré violet en haut */
        .glass-model {{
            border-top: 3px solid {VIOLET};
            min-height: 180px;
        }}
        .model-title {{
            font-family: {POLICE_TITRE};
            font-size: 1.15rem;
            color: {WHITE};
            margin: 8px 0;
        }}
        .model-text {{
            color: {MUTED};
            font-size: 0.9rem;
            line-height: 1.45;
            margin: 0;
        }}

        /* Frise verticale des lancements du pipeline */
        .timeline {{
            margin-top: 8px;
        }}
        .timeline-item {{
            position: relative;
            padding: 0 0 22px 22px;
            border-left: 1px solid rgba(114, 221, 244, 0.18);
        }}
        .timeline-item:last-child {{
            border-left-color: transparent;
            padding-bottom: 0;
        }}
        .timeline-dot {{
            position: absolute;
            left: -6px;
            top: 4px;
            width: 11px;
            height: 11px;
            border-radius: 50%;
        }}
        .timeline-date {{
            font-family: {POLICE_TITRE};
            color: {WHITE};
            margin-bottom: 4px;
        }}
        .timeline-meta {{
            color: {MUTED};
            font-size: 0.88rem;
        }}
        .msg-coral {{
            color: {CORAL};
            margin-top: 10px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _enregistrer_template_plotly():
    """Enregistre le template Plotly « trace » (fonds transparents, palette du thème)."""
    modele = go.layout.Template(
        layout=go.Layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family=POLICE_TEXTE, color=MUTED),
            colorway=[CYAN, VIOLET, AMBER, CORAL, MUTED],
            margin=dict(l=16, r=16, t=36, b=16),
            hoverlabel=dict(
                bgcolor=SURFACE,
                font=dict(family=POLICE_TEXTE, color=WHITE),
            ),
            xaxis=dict(
                gridcolor="rgba(148, 168, 189, 0.12)",
                zerolinecolor="rgba(148, 168, 189, 0.12)",
            ),
            yaxis=dict(
                gridcolor="rgba(148, 168, 189, 0.12)",
                zerolinecolor="rgba(148, 168, 189, 0.12)",
            ),
        )
    )
    pio.templates["trace"] = modele


_enregistrer_template_plotly()
