# -*- coding: utf-8 -*-
"""orientation_rag.py : le RAG du conseiller d'orientation, range en module.
Modele: bu_rag.py du TP6. Il recharge l'index chroma_orientation et repond aux questions.

Fonctions principales:
    consulter_orientation(question)              RAG sur les documents d'orientation
    poser_une_question(question, historique)     assistant conversationnel (avec suivi)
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
# Cherche le dossier de travail generative_ai; sinon utilise le dossier courant.
_candidats = [ICI, *ICI.parents]
_base = next((p for p in _candidats if (p / "documents_orientation").is_dir() or (p / "chroma_orientation").is_dir()), ICI)
DOSSIER_INDEX = str(_base / "chroma_orientation")
MODELE = os.getenv("MODELE", "ollama/llama3.2")
TOP_K = 4

def _charger_prompts():
    chemin = ICI / "prompts_orientation.json"
    if not chemin.exists():
        raise FileNotFoundError("prompts_orientation.json introuvable. Creez-le (voir exemple fourni).")
    textes = json.loads(chemin.read_text(encoding="utf-8"))
    attendu = {"v0": ("{extraits}", "{question}"), "cqr": ("{historique}", "{question}")}
    for nom, variables in attendu.items():
        if nom not in textes:
            raise ValueError(f"Prompt '{nom}' manquant dans prompts_orientation.json.")
        if "TROU" in textes[nom]:
            raise ValueError(f"Le prompt '{nom}' contient encore TROU.")
        for v in variables:
            if v not in textes[nom]:
                raise ValueError(f"Le prompt '{nom}' doit contenir {v}.")
    return {nom: ChatPromptTemplate.from_template(t) for nom, t in textes.items()}

PROMPTS = _charger_prompts()
vs = Chroma(collection_name="orientation", embedding_function=rag.embeddings_e5(),
            persist_directory=DOSSIER_INDEX, collection_metadata={"hnsw:space": "cosine"})
if vs._collection.count() == 0:
    raise RuntimeError(f"L'index Chroma est vide ({DOSSIER_INDEX}). Executez d'abord indexer_orientation.py.")
llm = rag.creer_llm(MODELE)

def appeler(prompt, **donnees):
    """Un appel au modele : prompt | llm | texte (relance si quota atteint)."""
    return rag.avec_reessai((prompt | llm | StrOutputParser()).invoke, donnees)

def chercher(question, k=TOP_K, filtre=None, types=None, statut=None):
    """Les k passages les plus proches. Compatible avec les techniques du TP7 :
    filtre=dict metadata, types=['guide_pdf', ...], statut='en_vigueur'|'historique'."""
    f = dict(filtre or {})
    if types:
        f["type"] = {"$in": types}
    if statut:
        f["statut"] = statut
    return rag.vers_chunks(vs.similarity_search_with_score(question, k=k, filter=f or None))

def source_de(p, avec_statut=False):
    m = p.metadata
    base = f"{m.get('file_name', m.get('source', '?'))} | page {m.get('page_label', m.get('page', '-'))}"
    fac = m.get('faculte')
    if fac:
        base = f"{fac} - {base}"
    if avec_statut and m.get('statut'):
        base += f" ({m['statut']})"
    return base

def contexte(passages):
    return "\n\n".join(f"[{source_de(p, avec_statut=True)}]\n{p.page_content}" for p in passages)

def repondre(question, passages):
    return appeler(PROMPTS["v0"], extraits=contexte(passages), question=question)

def reformuler(question, historique=None):
    """Reecrit une question de suivi pour qu'elle se comprenne seule. Sans historique : inchangee."""
    if not historique:
        return question
    texte = "\n".join(f"{m['role']} : {m['content']}" for m in historique[-6:])
    return appeler(PROMPTS["cqr"], historique=texte, question=question).strip()

def poser_une_question(question, historique=None, filtre=None):
    """Reformuler, chercher, repondre. L'historique vient de l'appelant."""
    q = reformuler(question, historique)
    passages = chercher(q, k=TOP_K, filtre=filtre)
    return {"question_reecrite": q, "reponse": repondre(q, passages),
            "sources": [source_de(p, avec_statut=True) for p in passages]}

def consulter_orientation(question: str) -> dict:
    """Cherche dans les documents d'orientation (programmes, clubs, debouches, procedures)."""
    passages = chercher(question)
    return {"reponse": repondre(question, passages), "sources": [source_de(p, avec_statut=True) for p in passages]}
