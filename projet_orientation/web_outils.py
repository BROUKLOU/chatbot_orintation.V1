# -*- coding: utf-8 -*-
"""web_outils.py : branche Internet en lecture seule pour le chatbot.

Recherche via Bing HTML (sans clé API), repli Wikipedia. Ne résume PAS le contenu :
elle renvoie titre + extrait + URL, pour que le bot cite des sources vérifiables.
"""
import base64
import re
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (compatible; OrientationBot/1.0; +local)"}
TIMEOUT = 20

def _nettoyer(texte):
    return re.sub(r"\s+", " ", (texte or "")).strip()

def _url_direct(href):
    """Bing renvoie une URL de redirection : on decode le vrai lien (u=a1<base64>)."""
    m = re.search(r"[?&]u=a1([^&]+)", href or "")
    if m:
        try:
            return base64.urlsafe_b64decode(m.group(1) + "===").decode("utf-8")
        except Exception:
            pass
    return href

def chercher_bing(query, max_resultats=3):
    r = requests.get("https://www.bing.com/search", params={"q": query, "setlang": "fr-FR"},
                     headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    soupe = BeautifulSoup(r.text, "html.parser")
    resultats = []
    for li in soupe.select("li.b_algo")[:max_resultats]:
        a = li.select_one("h2 a")
        if not a or not a.get("href"):
            continue
        paragraphe = li.select_one(".b_caption p") or li.select_one("p")
        resultats.append({
            "titre": _nettoyer(a.get_text(" ", strip=True)),
            "url": _url_direct(a["href"]),
            "extrait": _nettoyer(paragraphe.get_text(" ", strip=True)) if paragraphe else "",
            "source": "Bing",
        })
    return resultats

def chercher_wikipedia(query, max_resultats=3):
    r = requests.get("https://fr.wikipedia.org/w/api.php", params={
        "action": "query", "list": "search", "srsearch": query, "format": "json", "srlimit": max_resultats,
    }, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    resultats = []
    for item in r.json().get("query", {}).get("search", []):
        titre = item.get("title", "")
        extrait = re.sub(r"<[^>]+>", "", item.get("snippet", ""))
        resultats.append({
            "titre": titre,
            "url": "https://fr.wikipedia.org/wiki/" + quote(titre.replace(" ", "_")),
            "extrait": _nettoyer(extrait),
            "source": "Wikipedia",
        })
    return resultats

def extraire_requete(texte):
    """Retire les mots de commande pour garder le vrai sujet de la recherche."""
    q = (texte or "").strip()
    if "site officiel" in q.lower():
        return "site officiel orientation universitaire Tunisie"
    m = re.search(r".*\b(?:sur|pour)\s+(.+)", q, re.IGNORECASE)
    if m and len(m.group(1).strip()) > 5:
        q = m.group(1).strip()
    # Retire les mots de commande qui restent avant le vrai sujet.
    for _ in range(3):
        avant = q
        q = re.sub(r"^(?:cherche|recherche|trouve|donne[- ]moi)?\s*(?:sur\s+)?internet\s+", "", q, flags=re.IGNORECASE)
        q = re.sub(r"^(?:les?\s+)?(?:derni[eè]res?\s+|nouvelles?\s+)?(?:informations?|actualit[eé]s?)\s+(?:sur\s+)?", "", q, flags=re.IGNORECASE)
        q = q.strip(" ,;:?.-")
        if q == avant:
            break
    return q or (texte or "").strip()

def chercher_web(query, max_resultats=3):
    """Renvoie une liste de dicts {titre, url, extrait, source}. Jamais vide si Internet répond."""
    query = (query or "").strip()
    # Bing est perturbé par un article élidé en début de requête ("l'orientation" -> "l").
    query = re.sub(r"^[ldqnj']'", "", query, flags=re.IGNORECASE)
    if not query:
        return []
    try:
        resultats = chercher_bing(query, max_resultats)
        if resultats:
            return resultats
    except Exception:
        pass
    try:
        return chercher_wikipedia(query, max_resultats)
    except Exception:
        return []

def formater(resultats, query=""):
    """Format lisible et sourcé, sans inventer de contenu."""
    if not resultats:
        return "Je n'ai pas réussi à joindre Internet pour le moment. Réessayez dans un instant."
    lignes = [f"J'ai cherché sur internet pour « {query} ». Voici ce que je trouve :" if query else "Voici ce que je trouve sur internet :"]
    for i, r in enumerate(resultats, 1):
        lignes.append(f"{i}. {r['titre']}" + (f" — {r['extrait']}" if r.get("extrait") else ""))
        lignes.append(f"   Lien : {r['url']}  [{r.get('source','web')}]")
    lignes.append("\nJe te montre les extraits bruts et leurs liens : je n'invente rien. Vérifie toujours sur la source officielle avant de décider.")
    return "\n".join(lignes)

if __name__ == "__main__":
    print(formater(chercher_web("orientation universitaire 2026 Tunisie"), "orientation universitaire 2026 Tunisie"))
