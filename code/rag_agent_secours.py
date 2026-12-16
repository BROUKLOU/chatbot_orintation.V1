"""rag_agent.py : les deux outils RAG de l'agent (vos décisions du TP « Mesurer »).
consulter_documents : le règlement et les guides.   consulter_livre : les fiches du catalogue."""
import bu_rag
import techniques_rag as tr

HYBRIDE = False     # True si vous avez écrit « Je garde » pour hybride
CONSIGNES = False   # True si vous avez écrit « Je garde » pour consignes

tr.brancher(vs=bu_rag.vs, appeler=bu_rag.appeler, chercher=bu_rag.chercher,
            repondre=bu_rag.repondre, reformuler=bu_rag.reformuler, questions=[],
            phrase_refus="Les documents ne permettent pas de répondre",
            sujet="la bibliothèque universitaire Ibn Rochd (règlement, guides, catalogue)",
            top_k=bu_rag.TOP_K)

# Tous les types de l'index sauf les fiches : le règlement et les guides.
TYPES_DOCUMENTS = sorted({m["type"] for m in bu_rag.vs.get(include=["metadatas"])["metadatas"]} - {"fiche"})
TYPES_LIVRES = ["fiche"]


def _avec_sources(reponse, passages):
    sources = " ".join(f"[{bu_rag.source_de(p, avec_statut=True)}]" for p in passages)
    return f"{reponse}\nSources : {sources}"


def consulter_documents(question: str) -> str:
    """Répond à partir du règlement et des guides de la bibliothèque, avec les sources entre crochets."""
    if HYBRIDE:
        passages = tr.chercher_hybride(question, types=TYPES_DOCUMENTS)
    else:
        passages = bu_rag.chercher(question, types=TYPES_DOCUMENTS)
    if CONSIGNES:
        return tr.repondre_consignes(question, passages)
    return _avec_sources(bu_rag.repondre(question, passages), passages)


def consulter_livre(question: str) -> str:
    """Répond à partir des fiches du catalogue (titre, auteur, exemplaires au total), avec les sources entre crochets."""
    passages = bu_rag.chercher(question, types=TYPES_LIVRES)
    return _avec_sources(bu_rag.repondre(question, passages), passages)
