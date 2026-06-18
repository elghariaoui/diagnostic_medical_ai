# Diagnostic Medical AI

Projet de simulation d'orientation clinique préliminaire basé sur LangGraph, FastAPI, MCP et Streamlit.

## 📋 Structure du projet

```
.
├── backend/                          # Backend FastAPI + LangGraph
│   ├── app/
│   │   ├── __init__.py
│   │   ├── api.py                   # API FastAPI
│   │   ├── graph.py                 # Graphe LangGraph compilé
│   │   ├── state.py                 # État partagé MedicalState
│   │   ├── nodes/                   # Nœuds du graphe
│   │   │   ├── supervisor.py
│   │   │   ├── diagnostic_agent.py
│   │   │   ├── ask_patient.py
│   │   │   ├── physician_review.py
│   │   │   └── report_agent.py
│   │   └── tools/                   # Outils (LLM, MCP, etc.)
│   │       ├── llm_tools.py
│   │       ├── patient_tools.py
│   │       ├── care_tools.py
│   │       └── mcp_client.py
│   ├── langgraph.json               # Configuration LangGraph
│   └── requirements.txt
├── mcp_server/                       # Serveur MCP
│   ├── server.py
│   └── data/
│       └── clinical_knowledge.json
├── frontend/                         # Frontend Streamlit
│   └── app.py
├── pyproject.toml                    # Configuration du projet
├── main.py                           # Point d'entrée principal
├── .env                              # Variables d'environnement
└── README.md
```

## 📋 Prérequis

- Python 3.13+
- OpenAI API Key (pour accès à `gpt-4o` et `gpt-4o-mini`)
- Un gestionnaire de packages Python (`uv` recommandé ou `pip`)

## ⚙️ Configuration

### 1. Créer le fichier `.env`

À la racine du projet, créer un fichier `.env` avec :

```env
OPENAI_API_KEY=sk-votre_clé_openai_ici
MCP_SERVER_URL=http://localhost:8001
BACKEND_URL=http://localhost:8000
```

### 2. Installer les dépendances

#### Option A : Avec `uv` (Recommandé)

```powershell
# Installer uv si nécessaire (voir https://docs.astral.sh/uv/getting-started/)
uv sync
```

#### Option B : Avec `pip`

```powershell
python -m pip install -r backend/requirements.txt
```

## 🚀 Lancement de l'application

### Lancer les 3 services (ouvrir 3 terminaux distincts)

**Terminal 1 : MCP Server (port 8001)**
```powershell
uv run uvicorn mcp_server.server:app --reload --port 8001
```

**Terminal 2 : Backend FastAPI (port 8000)**
```powershell
uv run uvicorn backend.app.api:app --reload --port 8000
```

**Terminal 3 : Frontend Streamlit (port 8501)**
```powershell
uv run streamlit run frontend/app.py
```

### Alternative avec `pip` (sans `uv`)

```powershell
# Terminal 1
python -m uvicorn mcp_server.server:app --reload --port 8001

# Terminal 2
python -m uvicorn backend.app.api:app --reload --port 8000

# Terminal 3
streamlit run frontend/app.py
```

## 🌐 Accéder à l'application

Une fois tous les services lancés :

- **Frontend Streamlit** : http://localhost:8501
- **Backend API (documentation Swagger)** : http://localhost:8000/docs
- **MCP Server (documentation)** : http://localhost:8001/docs

## 📡 Endpoints API

### POST `/sessions/start`
Crée une nouvelle session vide.

```bash
curl -X POST "http://localhost:8000/sessions/start"
```

### POST `/consultation/start`
Démarre une consultation avec le cas patient initial.

```bash
curl -X POST "http://localhost:8000/consultation/start" \
  -H "Content-Type: application/json" \
  -d '{"initial_case": "Patient avec toux depuis 3 jours"}'
```

**Réponse :**
```json
{
  "thread_id": "abc123def456",
  "state": {
    "initial_case": "Patient avec toux depuis 3 jours",
    "question_count": 0,
    "messages": [],
    "next": "diagnostic_agent",
    "diagnostic_summary": "",
    "interim_care": "",
    "physician_treatment": "",
    "final_report": ""
  }
}
```

### POST `/consultation/resume`
Reprend la consultation avec une réponse patient ou un avis médecin.

```bash
# Avec réponse patient
curl -X POST "http://localhost:8000/consultation/resume" \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "abc123", "patient_answer": "Oui, j'"'"'ai de la fièvre depuis hier"}'

# Avec avis du médecin
curl -X POST "http://localhost:8000/consultation/resume" \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "abc123", "physician_treatment": "Prescrire Amoxicilline 500mg x3/jour"}'
```

### GET `/consultation/{thread_id}`
Récupère l'état courant de la consultation.

```bash
curl "http://localhost:8000/consultation/abc123"
```

## 🔄 Flux de travail

1. **Initialisation** : L'utilisateur décrit le cas patient dans l'interface Streamlit
2. **Questions** : Le Diagnostic Agent pose 5 questions successives au patient
3. **Synthèse clinique** : Génération d'une synthèse préliminaire basée sur les réponses
4. **Recommandation intermédiaire** : Génération des recommandations de soins provisoires
5. **Revue médicale** : Un médecin intervient manuellement (Human-in-the-Loop)
6. **Rapport final** : Génération du rapport final structuré

## 🐛 Débogage et tests

### Avec LangGraph Studio

Pour visualiser et déboguer le graphe LangGraph :

1. Installer [LangGraph CLI](https://github.com/langchain-ai/langgraph/releases)
2. Exécuter :
   ```powershell
   langgraph studio
   ```
3. Charger le fichier `backend/langgraph.json`

### Consulter les logs

Les logs s'affichent dans chaque terminal :
- **Terminal MCP Server** : appels aux outils MCP
- **Terminal Backend** : erreurs API et état du graphe
- **Terminal Streamlit** : erreurs frontend

## ❓ Dépannage courant

### ❌ "Connection refused" sur le MCP Server (port 8001)
**Solution** : Vérifier que le MCP Server est bien lancé dans Terminal 1

### ❌ "OPENAI_API_KEY not found"
**Solution** : 
1. Créer/vérifier le fichier `.env` à la racine du projet
2. Vérifier que la variable `OPENAI_API_KEY` y est bien présente
3. Relancer les services

### ❌ "Module not found" ou "No module named 'langgraph'"
**Solution** : 
- Avec `uv` : `uv sync`
- Avec `pip` : `pip install -r backend/requirements.txt`

### ❌ Port déjà utilisé (Address already in use)
**Solution** : Utiliser un autre port, ex :
```powershell
uv run uvicorn backend.app.api:app --reload --port 8002
```

### ❌ "st.rerun() is not defined" dans Streamlit
**Solution** : Streamlit version doit être 1.27+. Mettre à jour :
```powershell
uv pip install --upgrade streamlit
```

## 📚 Notes pédagogiques

- Le workflow s'appuie sur un **Supervisor** qui oriente le passage entre agents
- Le **ask_patient** est géré via un outil **MCP**
- Un médecin intervient manuellement dans l'étape **PhysicianReview** (Human-in-the-Loop)
- Le rapport final mentionne explicitement : _« Ce système ne remplace pas une consultation médicale »_
- Les décisions médicales finales reviennent toujours au médecin réel

## 🧪 Cas de test

### Cas 1 : Syndrome respiratoire simple
```
Description : Patiente de 35 ans se plaignant de toux depuis 3 jours, sans fièvre, 
sans antécédents particuliers
```

### Cas 2 : Cas avec red flags
```
Description : Patient de 60 ans présentant dyspnée aigüe, essoufflement, douleur 
thoracique et antécédents cardiaques
```

### Cas 3 : Cas bénin
```
Description : Enfant de 8 ans avec mal de gorge léger depuis 2 jours, pas de fièvre, 
état général bon
```

## 💬 Exemple de résultat complet

### Cas traité : Syndrome respiratoire simple

Voici un exemple complet du flux avec cas réel (Patiente 35 ans, toux sèche depuis 3 jours).

### Questions posées et réponses

1. **Q1** : "Avez-vous de la fièvre, des frissons ou des sueurs ?" → **R1** : "Non"
2. **Q2** : "Pouvez-vous décrire vos symptômes principaux ?" → **R2** : "Toux sèche"
3. **Q3** : "Depuis quand observez-vous ces symptômes ?" → **R3** : "Depuis 3 jours"
4. **Q4** : "Ressentez-vous des douleurs particulières ou des difficultés respiratoires ?" → **R4** : "Non"
5. **Q5** : "Y a-t-il des éléments de votre environnement ou de vos antécédents qui vous semblent importants ?" → **R5** : "Aucun"

### État final de la consultation

**Étape en cours** : `FINISH`

#### Synthèse clinique préliminaire

> Patiente de 35 ans présentant une toux sèche isolée depuis 3 jours. Aucun autre symptôme associé n'a été signalé, notamment pas de fièvre, d'essoufflement ni de douleur thoracique. L'absence de ces signes pourrait orienter vers une origine bénigne, telle qu'une irritation des voies respiratoires ou une infection virale légère. Cependant, la persistance de la toux mérite une surveillance, et d'autres éléments cliniques pourraient être nécessaires pour une évaluation plus complète. Il serait prudent de suivre l'évolution des symptômes et d'envisager une consultation si l'état ne s'améliore pas ou si d'autres signes apparaissent.

#### Recommandation intermédiaire

> Repos, hydratation et surveillance rapprochée. Si la toux ou l'essoufflement s'aggrave, consulter rapidement. Un cas bénin inclut des symptômes légers sans fièvre élevée, sans détresse respiratoire et sans douleur thoracique. La surveillance à domicile suffit souvent. Signes de gravité respiratoire : essoufflement aigu, douleur thoracique, hémoptysie, cyanose ou troubles de conscience. **Ce système ne remplace pas une consultation médicale.**

#### Avis du médecin (Human-in-the-Loop)

> Continuer le repos pour faciliter la récupération. Surveillance symptomatique de 48 à 72 heures. Consulter si aggravation ou apparition de nouveaux symptômes.

#### Rapport final

**1. Cas Initial :**

Patiente âgée de 35 ans consultée pour une toux sèche persistante apparue depuis 3 jours. Elle ne présente pas d'autres symptômes tels que fièvre, essoufflement, ou douleur thoracique.

**2. Réponses du Patient :**

- Fièvre, frissons, sueurs : Non
- Symptômes principaux : Toux sèche
- Durée : Depuis 3 jours
- Douleurs ou difficultés respiratoires : Non
- Éléments d'environnement/antécédents : Aucun

**3. Synthèse Clinique Préliminaire :**

Patiente présentant une toux sèche isolée depuis trois jours sans fièvre ni signe d'essoufflement ou douleur thoracique, ce qui exclut immédiatement certaines causes potentielles graves. L'absence de ces symptômes suggère une cause bénigne. Toutefois, la persistance de la toux nécessite une observation continue.

**4. Recommandation Intermédiaire :**

Maintenir le repos, assurer une bonne hydratation et surveiller étroitement l'évolution des symptômes. Recourir à une évaluation médicale immédiate si symptômes respiratoires sévères. Les signes d'alarme à surveiller incluent l'essoufflement aigu, la douleur thoracique, l'hémoptysie, la cyanose, ou toute altération de la conscience.

**5. Avis du Médecin :**

Le médecin recommande de continuer le repos pour faciliter la récupération, avec surveillance symptomatique de 48 à 72 heures et consultation si aggravation.

**Note importante** : Ce système ne remplace pas une consultation médicale. Il est fortement conseillé de consulter un professionnel de santé pour une évaluation complète et adaptée à la situation clinique.

## ✅ Bonus implémentés

✅ Stockage en mémoire des sessions  
✅ Gestion complète des erreurs  
✅ Interface Streamlit améliorée avec indicateurs visuels  
✅ Documentation API auto-générée (Swagger)  
✅ Support MCP pour les outils  
✅ Messages d'erreur informatifs  

## 📖 Ressources et support

- Documentation LangGraph : https://python.langchain.com/docs/langgraph
- Documentation FastAPI : https://fastapi.tiangolo.com
- Documentation Streamlit : https://docs.streamlit.io
- Cahier des charges du projet : `Cahier_des_charges_Projet_MultiAgents_Medical.pdf`

