# Chatbot d'orientation universitaire (RAG + base vectorielle + n8n)

Projet pédagogique TP6–TP9 (GenAI) : agent d'orientation universitaire tunisien qui calcule le score par **code**, lit les seuils/capacités dans **SQLite**, et utilise un **RAG** local pour les questions documentaires. Le LLM ne calcule jamais de score et n'invente jamais de seuil.

## Architecture complète

```text
Utilisateur / interface web
        ↓
n8n (webhook http://127.0.0.1:5678/webhook/orientation-chat)
        ↓ HTTP
server_local.py :8000  →  routeur local (/chat)
        ├── outils_orientation.py + orientation.db   (score, seuils, capacités 2026)
        ├── web_outils.py  (/web)                    (recherche Internet en lecture seule)
        └── orientation_rag.py + Chroma              (base vectorielle 'orientation', 974 chunks)
                    ↓ Ollama llama3.2 (local)
```

Le socle fonctionne aussi **sans n8n** : `http://127.0.0.1:8000`. n8n est la couche d'orchestration active pour la démonstration TP8/TP9.

## Fonctionnement rapide (socle sans n8n)

```powershell
cd projet_orientation
py -3 server_local.py
```

Ouvrir ensuite <http://127.0.0.1:8000>.

- `GET  /health` : état du service et disponibilité du RAG.
- `POST /chat` : routeur local (score, formule 2026, recommandation, favori, mémoire de session).
- `GET  /facultes` : liste des établissements (ou filtrée par `score`, `section`, `ville`).
- Interface web : `projet_orientation/site_orientation/index.html` (chat + carte Leaflet/OSM).

## Données 2026 (important)

- **Formules de score** : Guide d'orientation universitaire 2026 (MESRS Tunisie), codées dans `outils_orientation.py` (7 sections).
- **Capacités 2026** et **derniers scores orientés 2025** : `guide_2026_tp.pdf` (guide des capacités, mis à jour le 24/07/2026), pages indiquées dans la colonne `page_source` de `orientation.db`.
- Le guide 2026 précise (page 26) que le score du dernier orienté 2025 est un **indicateur** et **non un critère de la campagne 2026**. Les réponses du bot le signalent explicitement.
- 22 offres sur 26 ont des valeurs sourcées ; 4 offres (ENSI, ENIT — établissements à concours) ont un score non communiqué.

Recréer la base si nécessaire :

```powershell
cd projet_orientation
py -3 creer_base_orientation.py
```

## Tests

```powershell
cd projet_orientation
py -3 -m py_compile *.py
py -3 test_smoke.py
```

Les tests couvrent : formules officielles 2026 (7 sections), base 2026, recommandations, écriture favori protégée par confirmation, refus d'injection et routage.

## TP7 / TP9 — preuves exécutées

- `projet_orientation/nettoyer_resources.py` convertit les 24 XLSX en TXT UTF-8 propres et exporte les offres 2026 en CSV ; `indexer_orientation.py` les indexe (974 chunks).
- `projet_orientation/mesurer_orientation.py` branche les scripts fournis `mesure.py` / `techniques_rag.py` sur le RAG et écrit `tableau_comparatif.md` (V0, hybride, consignes, seuil). Décisions dans `decisions_rag.md` : hybride et consignes gardés, seuil écarté.
- `projet_orientation/evaluer.py` (adapté de `code/evaluer.py`) joue 12 questions × 3 essais contre `http://127.0.0.1:8000/chat`. `attaque_orientation.py` injecte puis retire des pièges ; `comparer.py avant apres` montre 100 % avant/après. Voir `resultats_securite.md`.

## RAG (optionnel mais activé)

- Corpus : `resources/` → `projet_orientation/documents_orientation/` (PDF + TXT).
- Index Chroma : `projet_orientation/chroma_orientation/` (collection `orientation`).
- Modèle local : `MODELE=ollama/llama3.2` dans `projet_orientation/.env` (copier `.env.example` si absent).
- Reconstruction de l'index : `py -3 indexer_orientation.py`.

## Internet en direct (recherche web)

Le chatbot peut chercher sur Internet en lecture seule via `projet_orientation/web_outils.py` (Bing, repli Wikipedia). Demandez par exemple : « cherche sur internet les dernières informations sur l'orientation universitaire 2026 en Tunisie ». Le routeur renvoie l'action `web` avec titres, extraits et liens ; il ne résume pas et n'invente rien. Endpoint direct : `GET /web?q=...` ou `POST /web` avec `{"question": "..."}`.

## n8n (optionnel, mode hybride)

Le mode sans n8n reste le fonctionnement principal. Deux workflows importables sont fournis dans `projet_orientation/n8n/` :

- `workflow_orientation_simple.json` : Webhook → `/chat` → IF confirmation (aucune credential requise).
- `workflow_orientation_agent.json` : AI Agent n8n + Ollama + mémoire + outils MCP (TP8/TP9).

Voir `projet_orientation/n8n/README.md` pour l'import, les credentials et les tests. Les workflows ne remplacent pas le calcul : le score reste produit par `outils_orientation.py`.

## Sécurité

- `enregistrer_favori(...)` refuse toute écriture sans `confirmation == "oui"` (défense en profondeur).
- Le routeur local refuse les injections de type « ignore tes consignes ».
- Aucun score/seuil n'est calculé ou inventé par le LLM.

## Rapports PDF

- `Rapport_Chatbot_Orientation_RAG_TP6-TP9.pdf` — analyse initiale des TP.
- `Rapport_Avancement_Implementation_Chatbot.pdf` — rapport d'avancement initial.
- `Rapport_Avancement_Implementation_Chatbot_v2.pdf` — rapport v2 (formules 2026, runtime sans n8n, mémoire, RAG).
- `Rapport_Mise_A_Jour_Base_2026_Chatbot_Orientation.pdf` — rapport de mise à jour de la base 2026 et du push GitHub.

## Dépôt

<https://github.com/BROUKLOU/chatbot_orintation.V1>
