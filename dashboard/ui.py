"""Petits blocs HTML du dashboard, stylés uniquement via les classes de theme.py."""

import html

try:
    from dashboard.theme import ENTITY_COLORS, MUTED
except ImportError:
    # Streamlit lance dashboard/app.py : le dossier dashboard/ est alors sur sys.path.
    from theme import ENTITY_COLORS, MUTED


def section_label(texte):
    """Étiquette technique, par exemple « MODULE 03 · NLP »."""
    return f'<div class="label-tech">{html.escape(str(texte))}</div>'


def glow_line():
    """Séparateur lumineux horizontal."""
    return '<div class="glow-line"></div>'


def kpi_card(label, valeur, sous_titre, couleur):
    """Carte KPI vitrée : étiquette, grand chiffre, sous-titre, trait de couleur."""
    return (
        '<div class="glass">'
        f"{section_label(label)}"
        f'<div class="kpi-value">{html.escape(str(valeur))}</div>'
        f'<div class="label-tech">{html.escape(str(sous_titre))}</div>'
        f'<div class="kpi-bar" style="background:{html.escape(str(couleur))}"></div>'
        "</div>"
    )


def pipeline_flow(etapes):
    """Les 5 étapes COLLECT → EXPLORE, chacune done / waiting / running.

    Chaque élément de `etapes` est un dict :
    nom, etat ("done"|"waiting"|"running"), chiffre, phrase.
    """
    blocs = []
    dernier = len(etapes) - 1

    for index, etape in enumerate(etapes):
        etat = etape.get("etat") or "waiting"
        if etat not in ("done", "waiting", "running"):
            etat = "waiting"

        classes = f"pipeline-node {etat}"
        if etat == "running":
            classes += " node-running"

        # Relie le cercle au suivant, sauf pour la dernière étape.
        lien = '<span class="pipeline-link"></span>' if index < dernier else ""
        nom = html.escape(str(etape.get("nom") or ""))
        chiffre = html.escape(str(etape.get("chiffre") if etape.get("chiffre") is not None else "—"))
        phrase = html.escape(str(etape.get("phrase") or ""))

        blocs.append(
            '<div class="pipeline-step">'
            f'<div class="pipeline-track"><span class="{classes}"></span>{lien}</div>'
            f'<div class="label-tech">{nom}</div>'
            f'<div class="pipeline-value">{chiffre}</div>'
            f'<div class="pipeline-text">{phrase}</div>'
            "</div>"
        )

    return f'<div class="pipeline-flow">{"".join(blocs)}</div>'


def _couleur_label(label):
    """Couleur d'un label NER, MUTED si le label est inconnu."""
    return ENTITY_COLORS.get(label, MUTED)


def entity_badges(entites):
    """Une pastille .badge par entité, colorée selon son label."""
    if not entites:
        return ""

    pastilles = []
    for entite in entites:
        label = entite.get("label") or "MISC"
        couleur = _couleur_label(label)
        texte = html.escape(str(entite.get("text") or ""))
        # Fond de la couleur à 15 %, bordure 1px de la même couleur.
        pastilles.append(
            f'<span class="badge" style="color:{couleur};'
            f'background:{couleur}26;border-color:{couleur}">{texte}</span>'
        )
    return "".join(pastilles)


def _premiere_occurrence_libre(texte_html, cible):
    """Index de `cible` hors des <mark> déjà posés, ou -1."""
    debut = 0
    while True:
        pos = texte_html.find(cible, debut)
        if pos < 0:
            return -1
        avant = texte_html[:pos]
        # Hors d'un mark si le nombre d'ouvertures égale celui des fermetures.
        if avant.count("<mark") == avant.count("</mark>"):
            return pos
        debut = pos + 1


def highlight_entities(texte, entites):
    """Échappe le texte puis surligne chaque entité une seule fois (plus longue d'abord)."""
    if not texte:
        return ""

    resultat = html.escape(str(texte))
    deja_vues = set()
    # Les plus longues d'abord pour ne pas découper « New York » en « York ».
    triees = sorted(
        entites or [],
        key=lambda entite: len(str(entite.get("text") or "")),
        reverse=True,
    )

    for entite in triees:
        brut = str(entite.get("text") or "")
        if not brut or brut in deja_vues:
            continue
        deja_vues.add(brut)

        cible = html.escape(brut)
        pos = _premiere_occurrence_libre(resultat, cible)
        if pos < 0:
            continue

        label = entite.get("label") or "MISC"
        couleur = _couleur_label(label)
        score = entite.get("score")
        score_txt = f"{score:.2f}" if isinstance(score, (int, float)) else "—"
        titre = html.escape(f"{label} · {score_txt}")
        marque = (
            f'<mark title="{titre}" style="background:{couleur}38;'
            f'border-bottom:1px solid {couleur};color:inherit;padding:0 1px;">'
            f"{cible}</mark>"
        )
        resultat = resultat[:pos] + marque + resultat[pos + len(cible) :]

    return resultat


def empty_state(titre, texte):
    """Carte centrée pour des données pas encore disponibles."""
    return (
        '<div class="glass" style="text-align:center">'
        '<div class="empty-icon">◌</div>'
        f'<div class="label-tech">{html.escape(str(titre))}</div>'
        f'<p style="color:{MUTED};margin:8px 0 0 0">{html.escape(str(texte))}</p>'
        "</div>"
    )
