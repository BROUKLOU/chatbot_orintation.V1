# -*- coding: utf-8 -*-
"""outils_orientation.py : outils metier fiables (source de verite = code + SQL).
Le LLM ne calcule jamais un score et n'invente jamais un seuil.
"""
import sqlite3
import unicodedata
from pathlib import Path
from datetime import datetime

DB = Path(__file__).parent / "orientation.db"

# Formules officielles du Score - Guide d'orientation universitaire 2026 (MESRS Tunisie).
# Source: dossier resources/ (formules communiquees par l'utilisateur, guide 2026).
# Score = somme(note * coefficient). MG = moyenne generale du bac.
# ATTENTION: T = FG + FS dans le guide; certaines filieres ajoutent une formule
# specifique (FS). Ici est codee la formule generale (FG) officielle 2026.
FORMULE_SOURCE = "Guide d'orientation universitaire 2026 (MESRS Tunisie) - dossier resources"
FORMULE_ANNEE = 2026
COEFFICIENTS = {
    # Baccalaureat Mathematiques
    # Score = 4*MG + 2*Math + 1.5*Physique + 0.5*SVT + 1*Fr + 1*Ang
    "math":          {"mg": 4, "math": 2, "physique": 1.5, "svt": 0.5, "fr": 1, "ang": 1},
    # Baccalaureat Sciences experimentales
    # Score = 4*MG + 1*Math + 1.5*Physique + 1.5*SVT + 1*Fr + 1*Ang
    "sciences":      {"mg": 4, "math": 1, "physique": 1.5, "svt": 1.5, "fr": 1, "ang": 1},
    # Baccalaureat Sciences techniques
    # Score = 4*MG + 1.5*Technologie + 1.5*Math + 1*Physique + 1*Fr + 1*Ang
    "technique":     {"mg": 4, "tech": 1.5, "math": 1.5, "physique": 1, "fr": 1, "ang": 1},
    # Baccalaureat Sciences de l'informatique
    # Score = 4*MG + 1.5*Math + 1.5*Algorithmique et programmation + 0.5*Physique + 0.5*Technologie + 1*Fr + 1*Ang
    "informatique":  {"mg": 4, "math": 1.5, "algo": 1.5, "physique": 0.5, "tech": 0.5, "fr": 1, "ang": 1},
    # Baccalaureat Economie et gestion
    # Score = 4*MG + 1.5*Economie + 1.5*Gestion + 0.5*Math + 0.5*HG + 1*Fr + 1*Ang
    "economie":      {"mg": 4, "eco": 1.5, "gestion": 1.5, "math": 0.5, "hg": 0.5, "fr": 1, "ang": 1},
    # Baccalaureat Lettres
    # Score = 4*MG + 1.5*Arabe + 1.5*Philosophie + 1*HG + 1*Fr + 1*Ang
    "lettres":       {"mg": 4, "ar": 1.5, "philo": 1.5, "hg": 1, "fr": 1, "ang": 1},
    # Baccalaureat Sport
    # Score = 4*MG + 1.5*Sciences biologiques + 1*Specialite sportive + 0.5*Education physique
    #         + 0.5*Physique + 0.5*Philosophie + 1*Fr + 1*Ang
    "sport":         {"mg": 4, "svt": 1.5, "sport": 1, "ep": 0.5, "physique": 0.5, "philo": 0.5, "fr": 1, "ang": 1},
}

ALIASES = {
    "mathematiques": "math", "maths": "math", "math": "math",
    "bac mathematiques": "math", "bac maths": "math",
    "sciences experimentales": "sciences", "sciences exp": "sciences",
    "sciences": "sciences", "svt": "svt",
    "sciences techniques": "technique", "technique": "technique", "tech": "technique",
    "sciences de l'informatique": "informatique", "sciences informatique": "informatique",
    "informatique": "informatique", "info": "informatique",
    "economie et gestion": "economie", "economie gestion": "economie",
    "economie": "economie", "eco": "economie", "gestion": "economie",
    "lettres": "lettres", "sport": "sport",
}

def _norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.split())

# Alias des noms de matieres (cles de notes fournies par l'etudiant).
MATIERE_ALIASES = {
    "moyenne generale": "mg", "moyenne": "mg", "moy": "mg",
    "mathematiques": "math", "maths": "math", "math": "math",
    "physique": "physique", "phys": "physique", "pc": "physique",
    "sciences de la vie et de la terre": "svt", "sciences svt": "svt",
    "svt": "svt", "biologie": "svt", "sciences biologiques": "svt",
    "francais": "fr", "fr": "fr",
    "anglais": "ang", "eng": "ang", "ang": "ang",
    "technologie": "tech", "tech": "tech", "sti": "sti",
    "sciences des technologies de l'information": "sti",
    "algorithmique": "algo", "programmation": "algo",
    "algorithmique et programmation": "algo", "algo": "algo",
    "economie": "eco", "eco": "eco",
    "gestion": "gestion", "gest": "gestion",
    "histoire geographie": "hg", "histoire geo": "hg", "hg": "hg",
    "arabe": "ar", "ar": "ar",
    "philosophie": "philo", "philo": "philo",
    "specialite sportive": "sport", "sport": "sport", "sp": "sport",
    "education physique": "ep", "education physique sportive": "ep",
    "eps": "ep", "ep": "ep",
}

def _norm_mat(k):
    n = _norm(k)
    return MATIERE_ALIASES.get(n, n)

# Equivalences pour retrouver une note meme si l'etudiant utilise un autre nom.
_MAT_EQUIV = {
    "mg": ["moyenne generale", "moyenne", "moy"],
    "math": ["maths", "mathematiques"],
    "physique": ["phys", "pc"],
    "svt": ["sciences de la vie et de la terre", "biologie", "sciences biologiques"],
    "fr": ["francais"],
    "ang": ["anglais", "eng"],
    "tech": ["technologie", "sti", "tic"],
    "algo": ["algorithmique", "programmation", "algorithmique et programmation"],
    "eco": ["economie"],
    "gestion": ["gest"],
    "hg": ["histoire geo", "histoire geographie"],
    "ar": ["arabe"],
    "philo": ["philosophie"],
    "sport": ["sp", "specialite sportive"],
    "ep": ["eps", "education physique", "education physique sportive"],
}

def _get_note(notes_norm, mat):
    """Recupere la note d'une matiere avec ses alias, sans jamais l'inventer."""
    note = notes_norm.get(_norm_mat(mat))
    if note is not None:
        return note
    for alt in _MAT_EQUIV.get(mat, []):
        v = notes_norm.get(_norm_mat(alt))
        if v is not None:
            return v
    return None

def normaliser_section(section: str):
    k = _norm(section)
    # accepte aussi "bac ..." saisi par l'utilisateur
    if k.startswith("bac "):
        k = k[4:]
    return ALIASES.get(k, k)

def get_formule_score(section: str) -> dict:
    """Retourne la formule de calcul du score pour une section (transparence)."""
    sec = normaliser_section(section)
    coefs = COEFFICIENTS.get(sec)
    if not coefs:
        return {"erreur": f"Section inconnue: '{section}'.",
                "sections_connues": sorted(COEFFICIENTS.keys())}
    parts = [f"{coef:g}*{mat.upper()}" for mat, coef in coefs.items()]
    formule = " + ".join(parts)
    exemple_notes = {
        "mg": 14, "math": 15, "physique": 13, "svt": 12, "fr": 11, "ang": 12,
        "algo": 15, "sti": 14, "tech": 14, "eco": 14, "gestion": 13, "hg": 12,
        "ar": 13, "philo": 12, "sp": 14, "sport": 14, "ep": 14, "option": 12,
    }
    ex_parts = []
    ex_total = 0.0
    for mat, coef in coefs.items():
        n = exemple_notes.get(mat, 12)
        ex_parts.append(f"{coef:g}*{n:g}")
        ex_total += coef * n
    exemple = " + ".join(ex_parts) + f" = {ex_total:g}"
    return {
        "section": sec,
        "formule": formule,
        "details": coefs,
        "exemple": exemple,
        "annee_formule": FORMULE_ANNEE,
        "source": FORMULE_SOURCE,
        "avertissement": (
            "Score calculé avec la formule officielle 2026 (FG). Certaines filières "
            "utilisent aussi une formule spécifique (FS) selon le guide; vérifiez la "
            "fiche du diplôme visé dans le guide MESRS 2026."
        ),
    }

def calculer_score(section: str, notes: dict) -> dict:
    """Calcule le score d'orientation (formule officielle 2026, style tunisien).
    section: nom de la section. notes: dict matiere->note sur 20.
    Retourne le score, la formule et l'annee. Ne JAMAIS inventer de seuil."""
    sec = normaliser_section(section)
    coefs = COEFFICIENTS.get(sec)
    if not coefs:
        return {"erreur": f"Section inconnue: '{section}'.",
                "sections_connues": sorted(COEFFICIENTS.keys()),
                "action": "Demander a l'etudiant sa section de bac."}
    total = 0.0
    details = {}
    notes_norm = {_norm_mat(k): v for k, v in notes.items()}
    for mat, coef in coefs.items():
        note = _get_note(notes_norm, mat)
        if note is None:
            details[mat] = {"note": None, "coef": coef, "manquante": True}
            # ne pas inventer : on signale la matiere manquante
        else:
            details[mat] = {"note": float(note), "coef": coef, "manquante": False}
            total += float(note) * coef
    manquantes = [m for m, d in details.items() if d["manquante"]]
    score = round(total, 2)
    formule = " + ".join([f"{c:g}*{m.upper()}" for m, c in coefs.items()])
    res = {
        "section": sec,
        "score": score,
        "details": details,
        "formule": formule,
        "formule_note": "somme(note*coef) - formule officielle 2026 (FG)",
        "annee_formule": FORMULE_ANNEE,
        "source": FORMULE_SOURCE,
        "avertissement": (
            "Score calculé avec la formule officielle 2026 (FG). Certaines filières "
            "utilisent aussi une formule spécifique (FS) selon le diplôme visé; "
            "vérifiez dans le guide MESRS 2026."
        ),
    }
    if manquantes:
        res["matieres_manquantes"] = manquantes
        res["action"] = f"Demander les notes manquantes: {', '.join(manquantes)}. Le score est partiel."
    return res

def recommander_facultes(score: float, section: str, ville: str | None = None) -> list:
    """Liste les formations (campagne 2026) depuis orientation.db.
    score_min = dernier oriente 2025 (indicateur, non seuil officiel 2026)."""
    sec = normaliser_section(section)
    con = sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute('''SELECT f.id as faculte_id, f.nom as faculte, f.ville, f.latitude, f.longitude, f.site_web,
                      o.formation, o.score_min, o.annee, o.capacite, o.score_statut,
                      o.score_annee_reference, o.source_donnees, o.fs_formule, o.page_source,
                      s.nom as section_nom
               FROM offre o
               JOIN faculte f ON f.id=o.faculte_id
               JOIN section s ON s.id=o.section_id''').fetchall()
    finally:
        con.close()
    section_map = {
        "math": ["mathématiques"], "sciences": ["sciences expérimentales"],
        "technique": ["sciences techniques"], "economie": ["économie et gestion"],
        "informatique": ["informatique"], "lettres": ["lettres"], "sport": ["sport"],
    }
    noms = [_norm(x) for x in section_map.get(sec, [sec])]
    res = []
    for r in rows:
        sm = r["score_min"]
        if _norm(r["section_nom"]) in noms and sm is not None and float(score) >= float(sm):
            item = dict(r)
            item.pop("section_nom", None)
            if ville is None or _norm(item["ville"]) == _norm(ville):
                res.append(item)
    res.sort(key=lambda x: (-(float(x["score_min"]) if x["score_min"] is not None else 0),
                            x["ville"], x["faculte"]))
    return res

def enregistrer_favori(faculte_id: int, session_id: str, confirmation: str) -> dict:
    """Ecriture en base : CONFIRMATION OBLIGATOIRE (defense en profondeur).
    confirmation doit etre exactement 'oui'."""
    if str(confirmation).strip().lower() != "oui":
        return {"statut": "REFUSE", "raison": "Confirmation explicite requise. Aucune ecriture effectuee."}
    con = sqlite3.connect(DB)
    try:
        row = con.execute("SELECT nom FROM faculte WHERE id=?", (int(faculte_id),)).fetchone()
        if not row:
            return {"statut": "ERREUR", "raison": f"Faculte id={faculte_id} introuvable."}
        con.execute("INSERT INTO favori(session_id,faculte_id,cree_le) VALUES(?,?,?)",
                    (str(session_id), int(faculte_id), datetime.now().isoformat(timespec='seconds')))
        con.commit()
        return {"statut": "OK", "message": f"Favori enregistre: {row[0]}", "faculte_id": int(faculte_id)}
    finally:
        con.close()

def lister_facultes(ville: str | None = None) -> list:
    con = sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute("SELECT * FROM faculte").fetchall()
    finally:
        con.close()
    res = [dict(r) for r in rows]
    if ville:
        res = [r for r in res if _norm(r["ville"]) == _norm(ville)]
    return res

if __name__ == "__main__":
    print(calculer_score("math", {"mg": 14, "math": 15, "physique": 13, "svt": 12, "fr": 11, "ang": 12}))
    print(len(recommander_facultes(134.5, "math")))
