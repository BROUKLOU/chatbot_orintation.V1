# Workflows n8n optionnels — Chatbot Orientation

Ces workflows sont **optionnels**. Le fonctionnement principal du projet reste le mode **sans n8n** :

```powershell
cd projet_orientation
py -3 server_local.py     # http://127.0.0.1:8000
```

Les fichiers `.json` sont importables dans n8n via **Workflows → Import from File**. Ils ont été validés comme JSON et leur structure de nœuds a été vérifiée. n8n est désormais disponible sur `http://127.0.0.1:5678` : importer `workflow_orientation_simple.json` puis l'activer pour servir le chatbot via le webhook n8n.

## 1. `workflow_orientation_simple.json` — pont fiable

Aucune credential n8n requise.

```text
Webhook POST /webhook/orientation-chat
  → Normaliser la question
  → HTTP Request POST http://127.0.0.1:8000/chat
  → IF action = confirmation_requise
      ├─ oui → réponse "confirmation attendue"
      └─ non → réponse JSON complète (action, reponse, sources, facultes, contexte)
```

Test rapide après activation du workflow :

```powershell
$body = @{ question = "donne la formule 2026 du bac info"; session_id = "n8n-test" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://localhost:5678/webhook/orientation-chat" -ContentType "application/json" -Body $body
```

Intérêt : visualisation du flux, webhook prêt pour Telegram/WhatsApp, embranchement de sécurité sur les favoris, sans toucher au calcul.

## 2. `workflow_orientation_agent.json` — agent TP8/TP9

Nécessite quelques réglages dans n8n :

1. Démarrer le serveur local (`server_local.py`, port 8000).
2. Démarrer le serveur MCP (`py -3 mcp_orientation.py`, port 8001) pour la branche TP8/TP9.
3. Dans n8n, créer une credential **Ollama** avec `Base URL = http://localhost:11434` (ou `http://host.docker.internal:11434` si n8n est dans Docker).
4. Dans le nœud **Ollama llama3.2**, sélectionner le modèle `llama3.2` (ou `qwen2.5:7b-instruct`).
5. Vérifier que le nœud **Outils MCP Orientation** pointe vers `http://127.0.0.1:8001/mcp`.
6. Activer le workflow.

Chaîne :

```text
Webhook → Set → AI Agent
              ├─ Ollama Chat Model (ai_languageModel)
              ├─ Memory Buffer Window (ai_memory, clé = session_id)
              ├─ Outil HTTP /chat (ai_tool)
              └─ Outils MCP Orientation (ai_tool)
               └─ Outil Recherche Web /web (ai_tool)
        → IF confirmation → réponses
```

## État dans n8n (21/12/2026)

- Workflow **simple** importé et publié : ID `ba1b10a8-b84f-410f-89a2-a8321f25bba2`. Webhook actif : `POST http://127.0.0.1:5678/webhook/orientation-chat`. Testé en direct : `formule_score` et `web` renvoient 200.
- Workflow **agent** importé : ID `3b4846e5-e2da-40c1-992e-a3ee243a64bc`. À activer après avoir créé la credential Ollama (Base URL `http://localhost:11434`) et démarré le serveur MCP sur :8001. Il contient aussi l'outil de recherche web `/web`.

## Règles de sécurité conservées

- Le LLM ne calcule jamais le score et n'invente jamais de seuil : il appelle les outils.
- `enregistrer_favori(...)` refuse toute écriture sans `confirmation == "oui"` (défense en profondeur dans le code).
- Le nœud `IF` de n8n ajoute une **confirmation visible** avant un favori (TP9).
- La consigne système du nœud AI Agent interdit l'injection et exige source + année.

## Correspondance TP

| TP | Élément n8n |
|---|---|
| TP6 | HTTP `/rag` et corpus indexé (via `server_local.py` / `orientation_rag.py`) |
| TP7 | Mesure RAG possible via les scripts `mesure.py` / `comparer.py` |
| TP8 | AI Agent + mémoire + MCP Client + outils |
| TP9 | IF de confirmation, garde-fou code, source/année affichées |

## Choix recommandé

Garder `server_local.py` comme socle (mode sans n8n demandé) et utiliser ces workflows uniquement comme **couche d'orchestration optionnelle** pour la démonstration TP8/TP9.
