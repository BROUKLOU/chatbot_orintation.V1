"""app.py : le site de la bibliothèque.  À COMPLÉTER : écrivez les 2 routes (partie 2).

Le navigateur (index.html) appelle deux routes :
    POST /livre   -> la zone « Consulter un livre »   (bu_rag.consulter_livre)
    POST /chat    -> l'assistant conversationnel      (bu_rag.poser_une_question)

Lancer (depuis le dossier du projet, environnement genai activé) :
    uvicorn app:app
puis ouvrir http://127.0.0.1:8000   (la documentation automatique est sur /docs)
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

import bu_rag      # il charge l'index et le modèle au démarrage du serveur

app = FastAPI(title="Assistant de la bibliothèque")
ICI = Path(__file__).parent


# ---- Les formats des requêtes (fournis) --------------------------------------------------------
class Message(BaseModel):
    role: str                    # "user" ou "assistant"
    content: str


class DemandeChat(BaseModel):
    question: str
    historique: list[Message] = []    # le navigateur le renvoie à chaque appel


class DemandeLivre(BaseModel):
    question: str


# ---- La page (fournie) -------------------------------------------------------------------------
@app.get("/")
def accueil():
    return FileResponse(ICI / "index.html")


# ---- TROU 1 : la zone « Consulter un livre » ---------------------------------------------------
# @app.post("/livre")
# def livre(d: DemandeLivre):
#     return ...


# ---- TROU 2 : l'assistant conversationnel ------------------------------------------------------
# @app.post("/chat")
# def chat(d: DemandeChat):
#     historique = ...
#     return ...
