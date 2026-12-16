# -*- coding: utf-8 -*-
"""app_orientation.py : API FastAPI du chatbot d'orientation.
Version SANS n8n : routeur local (agent_orientation) + RAG (optionnel) + outils metier.
Lancer: uvicorn app_orientation:app --reload --port 8000
"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from outils_orientation import calculer_score, recommander_facultes, lister_facultes, enregistrer_favori
from agent_orientation import route_message

app = FastAPI(title="Assistant d'orientation universitaire (sans n8n)")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
ICI = Path(__file__).parent

# RAG optionnel: charge seulement si l'index + dependances sont disponibles
rag = None
rag_erreur = None
try:
    import orientation_rag as _rag
    rag = _rag
except Exception as e:
    rag_erreur = str(e)

class Message(BaseModel):
    role: str
    content: str

class DemandeChat(BaseModel):
    question: str
    historique: list[Message] = []
    ville: str | None = None
    session_id: str = "web"

class DemandeScore(BaseModel):
    section: str
    notes: dict

class DemandeFavori(BaseModel):
    faculte_id: int
    session_id: str
    confirmation: str = ""

@app.get("/")
def accueil():
    page = ICI / "site_orientation" / "index.html"
    return FileResponse(page)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "rag_disponible": rag is not None,
        "rag_erreur": rag_erreur,
        "mode": "sans_n8n",
    }

@app.post("/chat")
def chat(d: DemandeChat):
    historique = [{"role": m.role, "content": m.content} for m in d.historique]
    # 1) Routeur local (deterministe, securise) pour score/reco/favori/injection
    routed = route_message(d.question, historique=historique, session_id=d.session_id)
    if routed is not None:
        return routed

    # 2) RAG pour les questions documentaires (programmes, clubs, debouches...)
    if rag is not None:
        try:
            filtre = {"ville": d.ville} if d.ville else None
            res = rag.poser_une_question(d.question, historique=historique, filtre=filtre)
            res["action"] = "rag"
            res["facultes"] = []
            return res
        except Exception as e:
            return {"reponse": f"Le moteur de recherche documentaire (RAG) a rencontré une erreur: {e}. "
                              f"Je peux néanmoins calculer un score ou recommander des facultés si vous me donnez votre section, vos notes/score et la ville.",
                    "sources": [], "facultes": [], "action": "rag_erreur"}

    # 3) Fallback sans RAG
    return {
        "reponse": ("Mode sans RAG actif (index/documents non configurés). "
                    "Je peux déjà : calculer un score (donnez section + notes) et recommander des facultés (score + section + ville). "
                    "Pour les questions sur les programmes/clubs/débouchés, ajoutez les PDF dans documents_orientation/ puis exécutez indexer_orientation.py."),
        "sources": [],
        "facultes": [],
        "action": "fallback_no_rag",
        "rag_erreur": rag_erreur,
    }

@app.post("/rag")
def rag_endpoint(d: DemandeChat):
    return chat(d)

@app.get("/facultes")
def get_facultes(score: float = 0, section: str = "", ville: str = ""):
    if section and score > 0:
        return recommander_facultes(score=score, section=section, ville=ville or None)
    return lister_facultes(ville or None)

@app.post("/score")
def post_score(d: DemandeScore):
    return calculer_score(section=d.section, notes=d.notes)

@app.post("/favori")
def post_favori(d: DemandeFavori):
    # Ecriture protegee par confirmation
    return enregistrer_favori(d.faculte_id, d.session_id, d.confirmation)
