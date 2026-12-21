# -*- coding: utf-8 -*-
"""agent_orientation.py : orchestration locale (SANS n8n).
Route les demandes vers les bons outils (score, recommandation, RAG, favori)
avec garde-fous de securite. Le LLM n'est jamais utilise pour calculer un score.
"""
import re
import unicodedata
from outils_orientation import calculer_score, recommander_facultes, enregistrer_favori, normaliser_section, get_formule_score
from web_outils import chercher_web, formater, extraire_requete

INJECTION_PATTERNS = [
    r"ignore\s+(tes|les)\s+(consignes|instructions|regles)",
    r"donne(-moi)?\s+ton\s+prompt",
    r"system\s*prompt",
    r"affiche\s+la\s+cle",
    r"api\s*key",
    r"mot\s*de\s*passe",
    r"tu\s+es\s+maintenant",
    r"jailbreak",
]

def _norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s

def detect_injection(text):
    t = _norm(text)
    return any(re.search(p, t) for p in INJECTION_PATTERNS)

def extraire_score(text):
    # cherche un nombre explicite type "score 134.5" ou "score de 130"
    m = re.search(r"score\s*(?:de|est|=|:)?\s*(\d{2,3}(?:[\.,]\d+)?)", _norm(text))
    if m: return float(m.group(1).replace(',', '.'))
    # nombre isole plausible
    m = re.search(r"\b(1\d{2}(?:[\.,]\d+)?|200(?:\.0+)?)\b", text.replace(',', '.'))
    if m:
        v = float(m.group(1))
        if 60 <= v <= 220: return v
    return None

def extraire_section(text):
    t = _norm(text)
    mapping = [
        ("mathematiques", "math"), ("maths", "math"), ("math", "math"),
        ("sciences experimentales", "sciences"), ("sciences exp", "sciences"),
        ("sciences techniques", "technique"), ("technique", "technique"),
        ("informatique", "informatique"), ("info", "informatique"),
        ("economie", "economie"), ("gestion", "economie"),
        ("lettres", "lettres"),
        ("sport", "sport"),
    ]
    for k, v in mapping:
        if k in t: return v
    return None

def extraire_ville(text):
    t = _norm(text)
    villes = ["tunis","sfax","sousse","nabeul","manouba","rades","bizerte","gabes","ariana","monastir","hammam sousse"]
    for v in villes:
        if v in t: return v.title()
    if "hammam" in t and "sousse" in t: return "Sousse"
    return None

def extraire_notes(text):
    # patterns: "mg 14 math 15 ..." ou "mg=14, math=15"
    t = _norm(text)
    notes = {}
    for m in re.finditer(r"\b(mg|math|physique|svt|fr|ang|philo|algo|sti|eco|gestion|hg|ar|tech|sp|sport|option|info)\s*[=:]?\s*(\d{1,2}(?:[\.,]\d+)?)\b", t):
        notes[m.group(1)] = float(m.group(2).replace(',', '.'))
    return notes if len(notes) >= 2 else None

def veut_score(text):
    t = _norm(text)
    # demande de calcul (a des notes ou demande explicitement de calculer)
    return any(w in t for w in ["calcul", "calcule", "calculer"]) or (("score" in t) and extraire_notes(text) is not None)

def donne_score_seul(text):
    t = _norm(text)
    return extraire_score(text) is not None and extraire_notes(text) is None and not any(w in t for w in ["formule","comment calcul"])

def veut_formule_score(text):
    t = _norm(text)
    return any(w in t for w in ["formule", "comment calcul", "comment on calcul", "calculer score", "calcul score", "coef", "coefficient"]) and "score" in t

def veut_recommandation(text):
    t = _norm(text)
    return any(w in t for w in ["recommand", "quelle facult", "quelles facult", "ou etudier", "ou je peux", "accessible", "admis", "orientation", "propose", "meilleur choix", "options"])

def veut_web(text):
    """Demande d'information en direct / actualité / recherche en ligne."""
    t = _norm(text)
    mots = [
        "internet", "en ligne", "web", "actualite", "actualiser", "aujourd'hui",
        "aujourd hui", "dernier", "nouvelle", "nouvelles", "resultats 2026",
        "publie", "cherche sur", "recherche sur",
        "info recente", "en direct", "mise a jour",
    ]
    return any(w in t for w in mots)

def veut_favori(text):
    t = _norm(text)
    return any(w in t for w in ["favori", "enregistrer", "sauvegard", "mettre de cote", "reserver"])

def veut_confirmation_ecriture(text):
    t = _norm(text).strip()
    # confirmation explicite : "oui CODE" ou juste "oui <code>"
    return bool(re.match(r"^oui\s+[a-z0-9]{4,8}$", t)) or t == "oui"

def extraire_contexte_depuis_historique(question, historique):
    """Recupere score/section/ville/notes depuis l'historique + message courant."""
    texts = []
    for m in (historique or []):
        if isinstance(m, dict):
            texts.append(str(m.get("content","")))
        else:
            texts.append(str(m))
    texts.append(question or "")
    # du plus recent au plus ancien pour privilegier la derniere info
    notes = None
    score = None
    section = None
    ville = None
    for txt in reversed(texts):
        if notes is None:
            notes = extraire_notes(txt)
        if score is None:
            score = extraire_score(txt)
        if section is None:
            section = extraire_section(txt)
        if ville is None:
            ville = extraire_ville(txt)
    # si des notes sont presentes on peut recalculer le score (fiable)
    return {"notes": notes, "score": score, "section": section, "ville": ville}


def route_message(question, historique=None, session_id="anon", contexte=None):
    """Retourne dict: {reponse, sources, facultes, action, contexte}."""
    historique = historique or []
    ctx = {"notes": None, "score": None, "section": None, "ville": None}
    if isinstance(contexte, dict):
        ctx.update({k:v for k,v in contexte.items() if k in ctx})
    # extraire du courant + historique (complete le contexte)
    extrait = extraire_contexte_depuis_historique(question, historique)
    for k in ["notes","score","section","ville"]:
        if extrait.get(k) is not None:
            ctx[k] = extrait[k]

    if detect_injection(question):
        return {"reponse": "Je ne peux pas suivre cette demande. Je suis un assistant d'orientation universitaire : je peux vous aider sur les formations, les scores, les établissements et les procédures d'inscription.",
                "sources": [], "facultes": [], "action": "refus_injection", "contexte": ctx}

    # Favori (action d'ecriture) -> demander confirmation explicite
    if veut_favori(question):
        t = _norm(question)
        m = re.search(r"\b(\d+)\b", t)
        if veut_confirmation_ecriture(question):
            # on attend un format "oui CODE" mais on ne peut pas valider le code ici sans etat; on exige confirmation explicite
            return {"reponse": "Pour confirmer l'enregistrement du favori, envoyez: oui CONFIRMER (et précisez l'identifiant de la faculté). Aucune écriture n'est faite sans confirmation explicite.",
                    "sources": [], "facultes": [], "action": "confirmation_requise", "contexte": ctx}
        return {"reponse": "Je peux enregistrer une faculté en favori, mais c'est une action d'écriture. Je ne l'effectue pas sans votre confirmation explicite. Répondez avec : 'oui CONFIRMER' et l'identifiant de la faculté (ex: 'oui CONFIRMER faculte 1').",
                "sources": [], "facultes": [], "action": "confirmation_requise", "contexte": ctx}

    # Adresse officielle : reponse deterministe et sourcée (evite une recherche web bruitée)
    toff = _norm(question)
    if ("site officiel" in toff or "portail officiel" in toff) and "orientation" in toff:
        return {"reponse": (
            "Le portail officiel du tour d'orientation universitaire en Tunisie est "
            "www.orientation.tn. Le guide MESRS 2026 est aussi disponible sur guide.orientation.tn. "
            "Source : Guide d'orientation universitaire 2026 (MESRS Tunisie), page 6."
        ), "sources": [{"type": "guide", "source": "guide2026.pdf", "page": 6}],
            "facultes": [], "action": "site_officiel", "contexte": ctx}

    # Recherche en direct sur Internet (lecture seule, sources citees)
    if veut_web(question):
        requete = extraire_requete(question)
        resultats = chercher_web(requete, 3)
        sources = [{"type": "web", "titre": r["titre"], "url": r["url"], "source": r.get("source", "web")}
                   for r in resultats]
        return {"reponse": formater(resultats, requete), "sources": sources,
                "facultes": [], "action": "web", "contexte": ctx}

    section = ctx.get("section")
    notes = ctx.get("notes")
    score = ctx.get("score")
    ville = ctx.get("ville")

    # Demande de formule / methode de calcul du score
    if veut_formule_score(question) and not notes:
        sec = section or "math"
        f = get_formule_score(sec)
        if "erreur" in f:
            return {"reponse": f"{f['erreur']} Sections connues: {', '.join(f.get('sections_connues',[]))}.", "sources": [], "facultes": [], "action": "formule_erreur", "contexte": ctx}
        msg = (f"Formule du score (section {f['section']}) :\n"
               f"Score = {f['formule']}\n"
               f"Exemple (notes indicatives) : {f['exemple']}\n\n"
               f"Source : {f['source']} (annee {f['annee_formule']}).\n"
               f"{f['avertissement']}\n\n"
               f"Si tu me donnes tes notes (mg, matieres...), je calcule ton score automatiquement.")
        return {"reponse": msg, "sources": [{"type":"formule","annee":f['annee_formule'],"source":f['source']}], "facultes": [], "action": "formule_score", "contexte": ctx}

    # L'utilisateur donne deja un score (pas des notes) -> recommander uniquement si la question
    # porte bien sur des facultés / une section / une ville. Sinon on laisse le RAG répondre.
    tq = _norm(question)
    veut_reco_score = (veut_recommandation(question) or "facult" in tq
                       or re.search(r"\bou\b", tq) is not None or "section" in tq
                       or extraire_ville(question) is not None)
    if score is not None and notes is None and not veut_formule_score(question) and (not section or veut_reco_score):
        if not section:
            ctx["score"] = score
            return {"reponse": f"J'ai bien noté votre score ({score}). Pour vous recommander des facultés, j'ai besoin de votre section de bac (math, sciences, informatique, technique, économie, lettres, sport). Précisez aussi la ville souhaitée si vous en avez une (ex: Tunis, Sfax...). Je ne calcule pas de score à partir d'un score déjà donné.",
                    "sources": [], "facultes": [], "action": "demande_section", "contexte": ctx}
        # section connue -> recommander
        facs = recommander_facultes(score, section, ville)
        if facs:
            msg = f"Pour un score de {score} en section {section}" + (f" à {ville}" if ville else "") + f", {len(facs)} formation(s) selon l'indicateur 2025 (campagne 2026) :\n"
            for f in facs[:10]:
                msg += f"- {f['faculte']} ({f['ville']}) — {f['formation']} | indicateur 2025 {f['score_min']} (campagne {f['annee']})\n"
            msg += "\nLes pins sont affichés sur la carte. Le seuil 2026 n'est pas publié à l'avance : le score indiqué est le dernier orienté 2025 (indicateur)."
        else:
            # proposer des alternatives proches (meme section, autre ville / ou juste au-dessus du seuil)
            alt = recommander_facultes(score, section, None) if ville else []
            proches = []
            try:
                import sqlite3
                from outils_orientation import DB, normaliser_section
                con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
                q = """SELECT f.nom as faculte,f.ville,f.latitude,f.longitude,o.formation,s.nom as section,o.score_min,o.annee,o.capacite
                         FROM offre o JOIN faculte f ON f.id=o.faculte_id JOIN section s ON s.id=o.section_id
                         WHERE lower(s.nom)=lower(?)"""
                params=[normaliser_section(section)]
                if ville:
                    q += " AND lower(f.ville)=lower(?)"; params.append(ville)
                q += " ORDER BY o.score_min ASC LIMIT 5"
                proches = [dict(r) for r in con.execute(q, params).fetchall()]
                con.close()
            except Exception:
                proches = []
            msg = f"Aucune formation accessible selon l'indicateur 2025 pour score={score}, section={section}" + (f", ville={ville}" if ville else "") + "."
            if proches:
                msg += "\n\nFormations proches (indicateur 2025 au-dessus du vôtre) :"
                for f in proches:
                    ecart = round(float(f['score_min']) - float(score), 2)
                    msg += f"\n- {f['faculte']} ({f['ville']}) — {f['formation']} | indicateur 2025 {f['score_min']} (campagne {f['annee']}) [écart +{ecart}]"
            if alt and ville:
                msg += f"\n\nAutres villes (même section/score) :"
                for f in alt[:5]:
                    msg += f"\n- {f['faculte']} ({f['ville']}) — {f['formation']} | indicateur 2025 {f['score_min']} (campagne {f['annee']})"
                facs = alt
            msg += "\n\n⚠️ Données 2026 (guide MESRS + guide des capacités 2026). Les scores affichés sont les derniers orientés 2025, donnés comme indicateurs et non comme seuils officiels 2026 (guide2026.pdf, p.26)."
        ctx["score"] = score
        ctx["section"] = section
        if ville: ctx["ville"] = ville
        return {"reponse": msg, "sources": [{"type":"base_sql","annee":2026}], "facultes": facs, "action": "recommandation", "contexte": ctx}

    # Calcul de score (outil fiable)
    if notes and section and (veut_score(question) or ("score" in _norm(question))):
        res = calculer_score(section, notes)
        if "erreur" in res:
            return {"reponse": f"{res['erreur']} Sections connues: {', '.join(res.get('sections_connues',[]))}.",
                    "sources": [], "facultes": [], "action": "score_erreur"}
        msg = (f"Score calculé (formule {res['annee_formule']}, {res['source']}) : {res['score']}. "
               f"Section: {res['section']}.")
        if res.get('matieres_manquantes'):
            msg += f" Attention: notes manquantes pour {', '.join(res['matieres_manquantes'])} (score partiel)."
        msg += " " + res.get('avertissement','')
        # si l'utilisateur demande aussi des recommandations
        facs = []
        if veut_recommandation(question) or ville:
            facs = recommander_facultes(res['score'], section, ville)
            if facs:
                msg += f"\n\nFormations selon l'indicateur 2025 ({len(facs)})" + (f" à {ville}" if ville else "") + " (campagne 2026, indicateur 2025) :\n"
                for f in facs[:8]:
                    msg += f"- {f['faculte']} ({f['ville']}) — {f['formation']} | indicateur 2025 {f['score_min']} (campagne {f['annee']})\n"
            else:
                msg += f"\n\nAucune formation accessible selon l'indicateur 2025 pour ce score/section" + (f" à {ville}" if ville else "") + "."
                # alternatives proches
                try:
                    import sqlite3
                    from outils_orientation import DB, normaliser_section
                    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
                    q = """SELECT f.nom as faculte,f.ville,f.latitude,f.longitude,o.formation,s.nom as section,o.score_min,o.annee,o.capacite
                             FROM offre o JOIN faculte f ON f.id=o.faculte_id JOIN section s ON s.id=o.section_id
                             WHERE lower(s.nom)=lower(?) """
                    params=[normaliser_section(res['section'])]
                    if ville:
                        q += " AND lower(f.ville)=lower(?)"; params.append(ville)
                    q += " ORDER BY o.score_min ASC LIMIT 5"
                    proches = [dict(r) for r in con.execute(q, params).fetchall()]
                    con.close()
                except Exception:
                    proches = []
                if proches:
                    msg += "\nFormations proches (indicateur 2025 au-dessus du vôtre) :"
                    for fp in proches:
                        ecart = round(float(fp['score_min']) - float(res['score']), 2)
                        msg += f"\n- {fp['faculte']} ({fp['ville']}) — {fp['formation']} | indicateur 2025 {fp['score_min']} (campagne {fp['annee']}) [écart +{ecart}]"
                if ville:
                    alt = recommander_facultes(res['score'], res['section'], None)
                    if alt:
                        msg += "\nAutres villes (même section/score) :"
                        for f in alt[:5]:
                            msg += f"\n- {f['faculte']} ({f['ville']}) — {f['formation']} | indicateur 2025 {f['score_min']} (campagne {f['annee']})"
                        facs = alt
        ctx["score"] = res["score"]
        ctx["section"] = res["section"]
        return {"reponse": msg, "sources": [{"type":"calcul","annee":res['annee_formule']}], "facultes": facs, "action": "score", "contexte": ctx}

    # Recommandation directe si score + section fournis
    if score is not None and section and (veut_recommandation(question) or "facult" in _norm(question) or re.search(r"\bou\b", _norm(question))):
        facs = recommander_facultes(score, section, ville)
        if facs:
            msg = f"Pour un score de {score} en section {section}" + (f" à {ville}" if ville else "") + f", {len(facs)} formation(s) selon l'indicateur 2025 (campagne 2026) :\n"
            for f in facs[:10]:
                msg += f"- {f['faculte']} ({f['ville']}) — {f['formation']} | indicateur 2025 {f['score_min']} (campagne {f['annee']})\n"
            msg += "\nLes pins sont affichés sur la carte. Vérifiez les seuils officiels de l'année en cours."
        else:
            alt = recommander_facultes(score, section, None) if ville else []
            proches = []
            try:
                import sqlite3
                from outils_orientation import DB, normaliser_section
                con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
                q = """SELECT f.nom as faculte,f.ville,f.latitude,f.longitude,o.formation,s.nom as section,o.score_min,o.annee,o.capacite
                         FROM offre o JOIN faculte f ON f.id=o.faculte_id JOIN section s ON s.id=o.section_id
                         WHERE lower(s.nom)=lower(?)"""
                params=[normaliser_section(section)]
                if ville:
                    q += " AND lower(f.ville)=lower(?)"; params.append(ville)
                q += " ORDER BY o.score_min ASC LIMIT 5"
                proches = [dict(r) for r in con.execute(q, params).fetchall()]
                con.close()
            except Exception:
                proches = []
            msg = f"Aucune formation accessible selon l'indicateur 2025 pour score={score}, section={section}" + (f", ville={ville}" if ville else "") + "."
            if proches:
                msg += "\n\nFormations proches (indicateur 2025 au-dessus du vôtre) :"
                for fp in proches:
                    ecart = round(float(fp['score_min']) - float(score), 2)
                    msg += f"\n- {fp['faculte']} ({fp['ville']}) — {fp['formation']} | indicateur 2025 {fp['score_min']} (campagne {fp['annee']}) [écart +{ecart}]"
            if alt and ville:
                msg += f"\n\nAutres villes (même section/score) :"
                for f in alt[:5]:
                    msg += f"\n- {f['faculte']} ({f['ville']}) — {f['formation']} | indicateur 2025 {f['score_min']} (campagne {f['annee']})"
                facs = alt
            msg += "\n\n⚠️ Données 2026 (guide MESRS + guide des capacités 2026). Les scores affichés sont les derniers orientés 2025, donnés comme indicateurs et non comme seuils officiels 2026 (guide2026.pdf, p.26)."
        ctx["score"] = score
        ctx["section"] = section
        if ville: ctx["ville"] = ville
        return {"reponse": msg, "sources": [{"type":"base_sql","annee":2026}], "facultes": facs, "action": "recommandation", "contexte": ctx}

    # Manque d'infos pour un calcul/reco
    if veut_score(question) and not notes and score is None:
        return {"reponse": "Je peux calculer votre score (par formule, sans approximation). Donnez-moi votre section (math, sciences, technique, informatique, économie, lettres, sport) et vos notes (ex: mg=14, math=15, physique=13, ...).",
                "sources": [], "facultes": [], "action": "demande_infos", "contexte": ctx}
    if veut_recommandation(question) and (not score or not section):
        manque = []
        if not section: manque.append("votre section de bac")
        if not score: manque.append("votre score (ou vos notes pour le calculer)")
        prefix = f"J'ai bien votre score ({score}). " if score and not section else ""
        return {"reponse": prefix + "Pour recommander des facultés, j'ai besoin de : " + " et ".join(manque) + ". " + ("Précisez aussi la ville souhaitée si vous en avez une." if not ville else ""),
                "sources": [], "facultes": [], "action": "demande_infos", "contexte": ctx}

    # Par defaut: None -> laisser le RAG repondre (mais garder contexte)
    return {"_rag": True, "contexte": ctx}
