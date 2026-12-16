"""bu_rag.py : le RAG de la bibliothèque, rangé en module.  FOURNI, sauf consulter_documents (trou 4).

Le notebook construit l'index (la partie HORS LIGNE). Ce module fait la partie EN LIGNE :
il recharge l'index, puis il répond aux questions.

Trois fonctions à retenir :
    consulter_livre(question)                  le RAG sur les fiches du catalogue
    consulter_documents(question)              le RAG sur le règlement et les guides
    poser_une_question(question, historique)   l'assistant conversationnel

Les deux fonctions « consulter » s'appellent depuis une fonction, un site ou un agent.
"""
import json
import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv
from langchain_chroma import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

import rag_outils as rag

load_dotenv(find_dotenv())
ICI = Path(__file__).parent
DOSSIER_INDEX = str(next(p for p in [ICI, *ICI.parents] if (p / "documents").is_dir()) / "chroma_bu")
MODELE = os.getenv("MODELE", "ollama/llama3.2")        # réglé dans .env, comme dans le notebook
TOP_K = 3


# ---- Démarrage : prompts, index, modèle (chargés une seule fois) -------------------------------
def _charger_prompts():
    """Lit les prompts que vous avez écrits dans le notebook (prompts_bu.json)."""
    chemin = ICI / "prompts_bu.json"
    if not chemin.exists():
        raise FileNotFoundError("prompts_bu.json est introuvable : exécutez l'étape 6.1 du notebook.")
    textes = json.loads(chemin.read_text(encoding="utf-8"))
    attendu = {"v0": ("{extraits}", "{question}"), "cqr": ("{historique}", "{question}")}
    for nom, variables in attendu.items():
        if "TROU" in textes[nom]:
            raise ValueError(f"Le prompt « {nom} » contient encore TROU : écrivez votre consigne dans le notebook.")
        for v in variables:
            if v not in textes[nom]:
                raise ValueError(f"Le prompt « {nom} » doit contenir {v}.")
    return {nom: ChatPromptTemplate.from_template(t) for nom, t in textes.items()}


PROMPTS = _charger_prompts()
vs = Chroma(collection_name="bibliotheque", embedding_function=rag.embeddings_e5(),
            persist_directory=DOSSIER_INDEX, collection_metadata={"hnsw:space": "cosine"})
if vs._collection.count() == 0:
    raise RuntimeError("L'index est vide : exécutez l'étape 2.4 du notebook.")
llm = rag.creer_llm(MODELE)


# ---- Les étapes en ligne -----------------------------------------------------------------------
def appeler(prompt, **donnees):
    """Un appel au modèle : prompt | llm | texte (relancé si le quota est atteint)."""
    return rag.avec_reessai((prompt | llm | StrOutputParser()).invoke, donnees)


def chercher(question, k=TOP_K, types=None):
    """Les k passages les plus proches. types=["fiche"] : on ne regarde que les fiches."""
    filtre = {"type": {"$in": types}} if types else None
    return rag.vers_chunks(vs.similarity_search_with_score(question, k=k, filter=filtre))


def source_de(p, avec_statut=False):
    """Source d'un passage : « fichier · page N » ou « Fiche · titre (cote) »."""
    m = p.metadata
    texte = f"Fiche · {m['titre']} (cote {m['cote']})" if m["type"] == "fiche" else f"{m['file_name']} · page {m['page_label']}"
    return texte + (" · ancien" if avec_statut and m["statut"] == "ancien" else "")


def contexte(passages):
    """Le texte envoyé au modèle : chaque passage précédé de sa source."""
    return "\n\n".join(f"[{source_de(p)}]\n{p.page_content}" for p in passages)


def repondre(question, passages):
    return appeler(PROMPTS["v0"], extraits=contexte(passages), question=question)


def reformuler(question, historique=None):
    """Réécrit une question de suivi pour qu'elle se comprenne seule. Sans historique : question inchangée."""
    if not historique:
        return question
    texte = "\n".join(f"{m['role']} : {m['content']}" for m in historique[-6:])
    return appeler(PROMPTS["cqr"], historique=texte, question=question).strip()


# ---- L'assistant conversationnel ---------------------------------------------------------------
def poser_une_question(question, historique=None):
    """Reformuler, chercher, répondre. L'historique vient de l'appelant."""
    q = reformuler(question, historique)
    passages = chercher(q, k=TOP_K)
    return {"question_reecrite": q, "reponse": repondre(q, passages),
            "sources": [source_de(p, avec_statut=True) for p in passages]}


# ---- Les deux fonctions à réutiliser -----------------------------------------------------------
def consulter_livre(question: str) -> dict:
    """Cherche dans les fiches du catalogue : auteur, cote, rayon et conditions de prêt d'un livre."""
    passages = chercher(question, types=["fiche"])
    return {"reponse": repondre(question, passages), "sources": [source_de(p) for p in passages]}


def consulter_documents(question: str) -> dict:
    """Cherche dans le règlement et les guides de la bibliothèque : prêt, prolongation, services."""
    # TROU 4 : imitez consulter_livre (étape 6.3 du notebook), puis supprimez la ligne suivante.
    raise NotImplementedError("Écrivez consulter_documents (trou 4), puis enregistrez bu_rag.py.")
