# Décisions TP7 — Chatbot d'orientation

Mesures obtenues avec les scripts fournis (`mesure.py`, `techniques_rag.py`) branchés sur le RAG d'orientation. Voir `tableau_comparatif.md` pour le tableau complet (banc de 7 questions).

| Technique | Décision | Justification (règle du cours : une question + avant → après + coût) |
|---|---|---|
| hybride (sens + mots BM25, fusion RRF) | **Je garde** | Q3 : ABSENT → rang 4 ; Q4 : ABSENT → rang 2 ; Q5 : rang 3 → rang 1. hit@k 0.17 → 0.50, MRR 0.06 → 0.29. Coût : +0,02 s de recherche, 0 appel LLM supplémentaire. |
| consignes (refus si vide + citations) | **Je garde** | Q2 : ÉCHEC → refus OK ; Citations 0/0 → 2/2. Le bot refuse désormais une question hors corpus et cite ses sources. Coût : 0 appel LLM supplémentaire. |
| seuil de similarité | **J'écarte** | Aucune question améliorée (hit@k et MRR inchangés) ; temps de recherche 0,30 s → 0,55 s. Le seuil calculé (0,828) ne sépare pas les questions avec/sans réponse : risque de refus abusif. |

Conséquence : `rag_agent_orientation.py` utilise `HYBRIDE = True` et `CONSIGNES = True`. Le seuil reste désactivé.
