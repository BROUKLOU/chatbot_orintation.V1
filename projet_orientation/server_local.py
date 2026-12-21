# -*- coding: utf-8 -*-
"""server_local.py : serveur local SANS n8n, SANS FastAPI.
Utilise uniquement la stdlib Python + les modules du projet.
Lancer: py -3 server_local.py
Puis ouvrir: http://127.0.0.1:8000
"""
import json
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from outils_orientation import calculer_score, recommander_facultes, lister_facultes, enregistrer_favori
from agent_orientation import route_message
from web_outils import chercher_web, formater

ICI = Path(__file__).parent
INDEX = ICI / "site_orientation" / "index.html"

# RAG optionnel
rag = None
rag_erreur = None
try:
    import orientation_rag as _rag
    rag = _rag
except Exception as e:
    rag_erreur = str(e)

# Memoire de session simple (en memoire, sans n8n)
SESSIONS = {}

N8N_WEBHOOK = "http://127.0.0.1:5678/webhook/orientation-chat"
REFUS_RAG = [
    "je ne connais pas", "je ne sais pas", "pas disponible dans les extraits",
    "n'est pas dans les extraits", "pas trouvé d'information", "n'ai pas trouvé",
    "pas incluse dans le guide", "aucune information", "impossible de repondre",
]

def est_refus_rag(texte):
    t = (texte or "").lower().replace("’", "'")
    return any(m in t for m in REFUS_RAG)

def json_bytes(obj):
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(204, b"")

    def do_GET(self):
        p = urlparse(self.path)
        if p.path == "/":
            body = INDEX.read_bytes()
            return self._send(200, body, "text/html; charset=utf-8")
        if p.path == "/health":
            chunks = rag.vs._collection.count() if rag is not None else 0
            return self._send(200, json_bytes({
                "status": "ok", "mode": "sans_n8n_sans_fastapi",
                "rag_disponible": rag is not None, "rag_erreur": rag_erreur,
                "base_vectorielle": {"collection": "orientation", "chunks": chunks},
                "n8n_webhook": "http://127.0.0.1:5678/webhook/orientation-chat",
                "recherche_web": True,
            }))
        if p.path == "/web":
            qs = parse_qs(p.query)
            question = qs.get("q", [""])[0]
            resultats = chercher_web(question, 3)
            return self._send(200, json_bytes({
                "action": "web", "question": question, "resultats": resultats,
                "reponse": formater(resultats, question),
            }))
        if p.path == "/facultes":
            qs = parse_qs(p.query)
            score = float(qs.get("score", ["0"])[0] or 0)
            section = qs.get("section", [""])[0]
            ville = qs.get("ville", [""])[0]
            if section and score > 0:
                data = recommander_facultes(score=score, section=section, ville=ville or None)
            else:
                data = lister_facultes(ville or None)
            return self._send(200, json_bytes(data))
        return self._send(404, json_bytes({"erreur":"not found"}))

    def do_POST(self):
        p = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return self._send(400, json_bytes({"erreur":"JSON invalide"}))

        # Passe-relais : l'interface web parle a n8n sans probleme de CORS.
        if p.path == "/n8n-chat":
            try:
                req = urllib.request.Request(
                    N8N_WEBHOOK, data=raw,
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=180) as rep:
                    return self._send(200, rep.read())
            except Exception as e:
                return self._send(200, json_bytes({
                    "reponse": f"n8n indisponible ({e}). Reponse directe ci-dessous.",
                    "sources": [], "facultes": [], "action": "n8n_fallback",
                }))
        if p.path == "/web":
            question = str(data.get("question", ""))
            resultats = chercher_web(question, 3)
            return self._send(200, json_bytes({
                "action": "web", "question": question, "resultats": resultats,
                "reponse": formater(resultats, question),
            }))
        if p.path == "/score":
            return self._send(200, json_bytes(calculer_score(section=data.get("section",""), notes=data.get("notes",{}))))
        if p.path == "/favori":
            return self._send(200, json_bytes(enregistrer_favori(int(data.get("faculte_id",0)), str(data.get("session_id","")), str(data.get("confirmation","")))))
        if p.path in ("/chat", "/rag"):
            question = str(data.get("question",""))
            historique = data.get("historique", [])
            session_id = str(data.get("session_id","web"))
            contexte = data.get("contexte") or SESSIONS.get(session_id) or {}
            routed = route_message(question, historique=historique, session_id=session_id, contexte=contexte)
            if routed is not None and routed.get("_rag"):
                contexte = routed.get("contexte", contexte)
                SESSIONS[session_id] = contexte
                routed = None
            if routed is not None:
                SESSIONS[session_id] = routed.get("contexte", contexte)
                return self._send(200, json_bytes(routed))
            if rag is not None:
                try:
                    filtre = {"ville": data.get("ville")} if data.get("ville") else None
                    res = rag.poser_une_question(question, historique=historique, filtre=filtre)
                    res["action"] = "rag"
                    if est_refus_rag(res.get("reponse", "")):
                        resultats = chercher_web(question, 3)
                        res["reponse"] += "\n\n" + formater(resultats, question)
                        res["sources"] = list(res.get("sources", [])) + [
                            {"type": "web", "titre": r["titre"], "url": r["url"], "source": r.get("source", "web")}
                            for r in resultats
                        ]
                        res["action"] = "rag_web"
                    res["facultes"] = []
                    res["contexte"] = SESSIONS.get(session_id, contexte)
                    return self._send(200, json_bytes(res))
                except Exception as e:
                    return self._send(200, json_bytes({"reponse": f"Erreur RAG: {e}. Mais je peux calculer un score ou recommander des facultés.", "sources":[], "facultes":[], "action":"rag_erreur"}))
            return self._send(200, json_bytes({
                "reponse": ("Mode sans RAG (pas d'index/documents/LLM configuré). "
                            "Je peux déjà :\n- calculer votre score (ex: 'Calcule mon score section math mg=14 math=15 physique=13 svt=12 fr=11 ang=12')\n"
                            "- recommander des facultés (ex: 'Quelles facultés pour un score de 134.5 en math à Tunis ?')\n"
                            "- afficher les facultés sur la carte.\n\n"
                            "Pour les questions documentaires (programmes/clubs/débouchés), ajoutez des PDF dans documents_orientation/ puis lancez indexer_orientation.py et configurez .env."),
                "sources": [], "facultes": [], "action": "fallback_no_rag", "rag_erreur": rag_erreur
            }))
        return self._send(404, json_bytes({"erreur":"not found"}))

    def log_message(self, fmt, *args):
        print(fmt % args)

if __name__ == "__main__":
    port = 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Serveur local (sans n8n) sur http://127.0.0.1:{port}")
    print("Ctrl+C pour arreter.")
    server.serve_forever()
