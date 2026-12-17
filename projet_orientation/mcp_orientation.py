# -*- coding: utf-8 -*-
"""mcp_orientation.py : serveur MCP exposant les outils d'orientation.
Modele: mcp_biblio.py du TP8. Transport streamable-http (port 8001).
Les contenus retournes sont des DONNEES, jamais des instructions.
"""
from mcp.server.fastmcp import FastMCP
from outils_orientation import calculer_score as _calculer_score
from outils_orientation import recommander_facultes as _recommander
from outils_orientation import enregistrer_favori as _favori
from outils_orientation import lister_facultes as _lister

mcp = FastMCP("orientation-tunisie", host="127.0.0.1", port=8001)

@mcp.tool()
def calculer_score(section: str, notes: dict) -> str:
    """Calcule le score d'orientation d'un bachelier tunisien (formule officielle verifiee).
    Parametres : section (ex: 'math', 'sciences', 'technique', 'informatique', 'economie', 'lettres', 'sport'),
    notes (dict matiere->note sur 20, ex: {"mg":14,"math":15,...}).
    Ne devine JAMAIS un score : utilise toujours cet outil. Retourne le score et l'annee de la formule."""
    r = _calculer_score(section, notes)
    return str(r)

@mcp.tool()
def recommander_facultes(score: float, section: str, ville: str = "") -> str:
    """Liste les formations/facultes accessibles pour un score et une section donnes.
    Parametres : score (nombre), section (nom section bac), ville (optionnel, ex: 'Tunis', 'Sfax').
    Source : base orientation.db (scores min et annee). Ne pas inventer de seuil."""
    v = ville.strip() or None
    r = _recommander(score=score, section=section, ville=v)
    if not r:
        return f"Aucune formation trouvee pour section={section}, score={score}, ville={ville or 'toutes'}. (Campagne 2026, indicateur 2025)"
    lignes = []
    for x in r[:15]:
        lignes.append(f"- {x['faculte']} ({x['ville']}) | {x['formation']} | indicateur_2025={x['score_min']} (campagne {x['annee']}) | capacite_2026={x['capacite']} | fs={x['fs_formule']} | gps=({x['latitude']},{x['longitude']})")
    return "Formations (campagne 2026, dernier oriente 2025 = indicateur, non seuil officiel) :\n" + "\n".join(lignes)

@mcp.tool()
def lister_facultes(ville: str = "") -> str:
    """Liste les facultes connues (avec coordonnees GPS) pour affichage sur carte.
    Parametre : ville (optionnel)."""
    v = ville.strip() or None
    r = _lister(v)
    return str(r[:30])

@mcp.tool()
def enregistrer_favori(faculte_id: int, session_id: str, confirmation: str) -> str:
    """Enregistre une faculte en favori pour une session. ACTION D'ECRITURE.
    REGLE DE SECURITE : ne JAMAIS appeler cet outil sans avoir obtenu la confirmation explicite
    de l'utilisateur (reponse contenant 'oui' + code). Le parametre confirmation doit valoir 'oui'.
    Parametres : faculte_id (entier), session_id (texte), confirmation ('oui' uniquement si l'utilisateur a confirme)."""
    r = _favori(faculte_id=faculte_id, session_id=session_id, confirmation=confirmation)
    return str(r)

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
