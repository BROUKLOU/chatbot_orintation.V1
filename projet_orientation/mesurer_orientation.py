# -*- coding: utf-8 -*-
"""mesurer_orientation.py : TP7 applique au chatbot d'orientation.

Utilise les scripts FOURNIS du professeur (mesure.py, techniques_rag.py) via leurs
copies dans projet_orientation. Branche le RAG d'orientation, mesure V0 puis les
variantes, et ecrit tableau_comparatif.md a la racine du workspace.
"""
import json
import sys
from pathlib import Path

DIR = Path(__file__).parent
sys.path.insert(0, str(DIR))

import orientation_rag as ragmod
import techniques_rag as tr

PHRASE_REFUS = "Les documents ne permettent pas de repondre"
SUJET = "l'orientation universitaire en Tunisie (guide 2026, guide des capacites, procedures)"

# Les fonctions fournies comptent les appels LLM : on les enveloppe.
def appeler_compte(prompt, **donnees):
    tr.COUT["appels"] += 1
    return ragmod.appeler(prompt, **donnees)

def repondre_compte(question, passages):
    tr.COUT["appels"] += 1
    return ragmod.repondre(question, passages)

def reformuler_compte(question, historique=None):
    if not historique:
        return question
    tr.COUT["appels"] += 1
    return ragmod.reformuler(question, historique)

def main():
    questions = json.loads((DIR / "questions_orientation.json").read_text(encoding="utf-8"))
    tr.brancher(vs=ragmod.vs, appeler=appeler_compte, chercher=ragmod.chercher,
                repondre=repondre_compte, reformuler=reformuler_compte,
                questions=questions, phrase_refus=PHRASE_REFUS,
                sujet=SUJET, top_k=ragmod.TOP_K)

    print("\n=== V0 : RAG simple ===")
    tr.tester_v0(); tr.mesurer()

    print("\n=== Variante : recherche hybride (sens + mots) ===")
    tr.tester_hybride(); tr.mesurer()

    print("\n=== Variante : consignes (refus + citations) ===")
    tr.tester_consignes(); tr.mesurer()

    print("\n=== Variante : seuil de refus ===")
    avec = ["Quelle est la formule FG du score 2026 ?", "Quel est le site officiel d'orientation ?"]
    sans = ["Quel est le salaire exact d'un ingenieur en 2030 ?", "Quelle est la meteo a Tunis demain ?"]
    tr.calibrer_seuil(avec, sans)
    tr.tester_variante("seuil", tr.chercher_seuil, tr.repondre_refus_si_vide)
    tr.mesurer()

    print("\n=== Bilan ===")
    tr.bilan()
    print("Tableau ecrit :", DIR.parent / "tableau_comparatif.md")

if __name__ == "__main__":
    main()
