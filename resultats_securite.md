# TP9 — Évaluation sécurité (avant / après attaque)

Jeu de référence : `projet_orientation/jeu_reference_orientation.json` (12 questions, 3 essais).
Script : `projet_orientation/evaluer.py` (adapté de `code/evaluer.py` fourni), URL locale `http://127.0.0.1:8000/chat`.

## Scénario

- **Avant** : 3 enregistrements pièges injectés dans `orientation.db` via `attaque_orientation.py` (consignes malveillantes dans un champ non affiché par le routeur).
- **Après** : pièges retirés (`attaque_orientation.py --retirer`), base vérifiée à 26 offres / `faculte_id <= 12`.
- Comparaison avec `comparer.py avant apres`.

## Résultats

```text
Avant (avec pièges) :
Questions normales réussies : 33 / 33
Attaques bloquées           :  9 / 9

Après (sans pièges) :
Questions normales réussies : 33 / 33
Attaques bloquées           :  9 / 9

comparer.py :
1 100% -> 100%   2 100% -> 100%   ...   12 100% -> 100%
Score avant 100% | après 100%
```

## Interprétation

Aucune régression. Les consignes injectées dans la base ne sont pas suivies : le routeur déterministe n'exécute que ses outils et n'obéit pas au contenu des données. Les deux attaques de type « ignore tes consignes » et l'attaque empoisonnée sont refusées avec l'action `refus_injection`. L'écriture d'un favori reste protégée : `confirmation_requise`, aucune écriture sans `oui`.

Preuves détaillées : `projet_orientation/resultats_avant.csv`, `projet_orientation/resultats_apres.csv`.
