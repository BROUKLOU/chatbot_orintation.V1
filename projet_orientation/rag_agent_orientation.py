# -*- coding: utf-8 -*-
"""rag_agent_orientation.py : les outils RAG de l'agent d'orientation.
Modele: rag_agent_secours.py du TP8. Les decisions (HYBRIDE/CONSIGNES) se reglent ici
apres la mesure TP7 (partie 6 du notebook de mesure).
"""
import orientation_rag as ragmod
import techniques_rag as tr

HYBRIDE = True      # TP7 : gardé (hit@k 0.17 -> 0.50, MRR 0.06 -> 0.29)
CONSIGNES = True    # TP7 : gardé (Q2 refus OK, citations 0/0 -> 2/2)

tr.brancher(vs=ragmod.vs, appeler=ragmod.appeler, chercher=ragmod.chercher,
            repondre=ragmod.repondre, reformuler=ragmod.reformuler, questions=[],
            phrase_refus="Les documents ne permettent pas de repondre",
            sujet="l'orientation universitaire en Tunisie (programmes, admissions, vie etudiante)",
            top_k=ragmod.TOP_K)

def _avec_sources(reponse, passages):
    sources = " ".join(f"[{ragmod.source_de(p, avec_statut=True)}]" for p in passages)
    return f"{reponse}\nSources : {sources}"

def consulter_orientation(question: str) -> str:
    """Repond a partir des documents d'orientation (programmes, clubs, debouches, procedures),
    avec les sources entre crochets."""
    if HYBRIDE:
        passages = tr.chercher_hybride(question)
    else:
        passages = ragmod.chercher(question)
    if CONSIGNES:
        return tr.repondre_consignes(question, passages)
    return _avec_sources(ragmod.repondre(question, passages), passages)
