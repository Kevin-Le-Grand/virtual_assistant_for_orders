# Virtual Assistant for Orders

Assistant conversationnel permettant à un client de consulter ses commandes en langage naturel. Ce projet a pour objectif d'expérimenter et de valider la communication entre un LLM et une base de données à travers l'utilisation de Tools (outils). Il vise notamment à permettre à un utilisateur d'interroger ses commandes en langage naturel, tout en garantissant un cloisonnement des données afin que chaque utilisateur puisse uniquement accéder à ses propres commandes. Il s'agit d'un projet expérimental qui constitue une première base fonctionnelle et qui reste largement perfectible, tant sur l'architecture que sur les performances, la sécurité et les fonctionnalités de l'assistant.

## 1. Architecture du projet

### 1.1 Vue d'ensemble

Le projet est organisé autour de trois composants principaux :

- **Frontend — Streamlit** : interface de connexion et interface de conversation avec l'assistant.
- **Backend — Flask** : API REST qui gère l'authentification, l'accès aux commandes et les échanges avec l'assistant.
- **Intelligence artificielle — LangChain et Ollama** : orchestration de l'agent conversationnel et exécution des outils permettant de consulter les commandes.

Le modèle utilisé est `qwen2.5:3b`, exécuté localement avec Ollama. La persistance des données métier est assurée par SQLite via Flask-SQLAlchemy.

### 1.2 Schéma d'architecture

Le dépôt contient un schéma d'architecture au format SVG :

![Architecture du projet](architecture_llm_flask_style_aws.svg)

### 1.3 Organisation des dossiers

```text
virtual_assistant_for_orders/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── main.py
│   ├── models/
│   │   ├── order.py
│   │   └── user.py
│   ├── routes/
│   │   ├── assistant.py
│   │   ├── auth.py
│   │   ├── orders.py
│   │   └── users.py
│   ├── services/
│   │   ├── assistant_service.py
│   │   └── memory.py
│   └── tools/
│       └── order_tools.py
│
├── datas/
│   ├── database.db
│   ├── orders.csv
│   ├── corrected_orders.csv
│   ├── users.csv
│   └── contenu_csv.ipynb
│
├── frontend/
│   ├── chatbot.py
│   └── pages/
│       └── 1_Accueil.py
│
├── memory/
├── pytest/
├── architecture_llm_flask_style_aws.svg
└── test_ollama.py
```

**Rôle des principaux éléments :**

| Élément | Rôle |
|---|---|
| `app/__init__.py` | Initialise Flask, SQLAlchemy et JWT, enregistre les routes et expose le endpoint de santé. |
| `app/config.py` | Configure la base SQLite et récupère la clé secrète JWT depuis le fichier `.env`. |
| `app/main.py` | Point d'entrée du serveur Flask. |
| `app/models/` | Définit les modèles SQLAlchemy `User` et `Order`. |
| `app/routes/auth.py` | Vérifie l'identité d'un utilisateur et délivre un token JWT. |
| `app/routes/orders.py` | Expose la consultation des commandes de l'utilisateur authentifié. |
| `app/routes/assistant.py` | Reçoit les questions, vérifie le JWT et transmet la demande au service de l'assistant. |
| `app/services/assistant_service.py` | Configure les modèles Ollama, construit l'agent LangChain, détecte les messages exprimant de la frustration et gère le dialogue. |
| `app/services/memory.py` | Enregistre les derniers échanges dans un fichier Markdown propre à chaque utilisateur. |
| `app/tools/order_tools.py` | Fournit à l'agent les outils de consultation et de comptage des commandes. |
| `frontend/chatbot.py` | Affiche le formulaire de connexion et conserve le token JWT dans la session Streamlit. |
| `frontend/pages/1_Accueil.py` | Affiche l'interface de chat, l'historique de la conversation et les actions de nouvelle conversation et de déconnexion. |
| `datas/` | Contient la base SQLite, les fichiers CSV de données et le notebook associé. |
| `memory/` | Stocke les fichiers de mémoire conversationnelle par utilisateur. |
| `pytest/` | Contient les tests automatisés de l'API. |

### 1.4 Fonctionnement d'une conversation

1. L'utilisateur renseigne son adresse e-mail, son nom et son prénom dans l'interface Streamlit.
2. Streamlit transmet ces informations à `POST /api/auth/login`.
3. Flask vérifie qu'un utilisateur correspondant existe dans la base de données et renvoie un token JWT valable **15 minutes**.
4. Lorsqu'une question est envoyée, Streamlit appelle `POST /api/assistant/` en joignant le token dans l'en-tête `Authorization`.
5. Flask récupère l'identifiant utilisateur depuis le JWT vérifié. Cet identifiant est transmis au service de l'assistant.
6. Le service vérifie si le message exprime de la colère ou de la frustration. Dans ce cas, une réponse dédiée est renvoyée ; sinon, l'agent LangChain traite la question avec le modèle Ollama.
7. Si nécessaire, l'agent appelle les outils de `order_tools.py` pour récupérer les commandes ou les compter. Les requêtes sont filtrées par l'identifiant de l'utilisateur authentifié.
8. La question et la réponse sont ajoutées au fichier de mémoire de l'utilisateur. Cette mémoire conserve au maximum les cinq derniers échanges, avec une limite de 600 caractères par message.
9. La réponse est renvoyée à Streamlit et affichée dans l'interface.

**Outils mis à disposition de l'agent :**

- `get_orders(status=None, limit=10)` : retourne les commandes de l'utilisateur, avec un filtre facultatif sur le statut et une limite maximale de 20 résultats.
- `get_orders_count(status=None)` : retourne le nombre de commandes, éventuellement filtrées par statut.

L'assistant est conçu pour répondre aux questions de suivi des commandes. Son prompt système lui demande de ne pas créer ni modifier de commandes et de consulter les outils pour obtenir les informations issues de la base de données.

### 1.5 Routes de l'API

| Méthode | Route | Authentification | Description |
|---|---|---|---|
| `GET` | `/health` | Non | Vérifie que l'API répond. |
| `POST` | `/api/auth/login` | Non | Vérifie l'identité et retourne un JWT. |
| `POST` | `/api/assistant/` | JWT | Envoie une question à l'assistant. |
| `POST` | `/api/assistant/reset` | JWT | Réinitialise la mémoire conversationnelle de l'utilisateur. |
| `GET` | `/api/commandes/` | JWT | Retourne les commandes de l'utilisateur connecté. |

Pour les routes protégées, le token doit être transmis dans l'en-tête :

```http
Authorization: Bearer <TOKEN>
```

---

## 2. Installation et utilisation

### 2.1 Prérequis

Avant de lancer le projet, installez :

- **Python 3.10 ou supérieur** (le code utilise notamment les annotations de types `str | None`).
- **Ollama**, pour exécuter le modèle de langage localement.
- **Git**, pour cloner le dépôt.

### 2.2 Cloner le dépôt

```bash
git clone https://github.com/Kevin-Le-Grand/virtual_assistant_for_orders.git
cd virtual_assistant_for_orders
```

### 2.3 Créer un environnement virtuel

Sous Windows :

```bash
python -m venv .venv
.venv\Scripts\activate
```

Sous macOS / Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2.4 Installer les dépendances Python

Le projet dispose de deux fichiers de dépendances Python afin de distinguer les besoins globaux du dépôt de ceux nécessaires à l'exécution de l'application.

- **`requirements.txt`** : regroupe les dépendances nécessaires à l'ensemble du projet.
- **`requirements_app.txt`** : contient uniquement les dépendances nécessaires au fonctionnement de l'API Flask et de l'interface Streamlit.

Pour installer les dépendances nécessaires à l'utilisation de l'application, exécutez :

```bash
pip install -r requirements_app.txt
```

Pour installer l'ensemble des dépendances du projet, utilisez :

```bash
pip install -r requirements.txt
```

Il est recommandé de figer les versions une fois l'environnement validé :

```bash
pip freeze > requirements.txt
```

### 2.5 Installer et démarrer Ollama

Installez Ollama depuis le site officiel : https://ollama.com/

Téléchargez ensuite le modèle utilisé par le projet :

```bash
ollama pull qwen2.5:3b
```

Vérifiez que le modèle est disponible :

```bash
ollama list
```

Ollama doit être démarré et accessible à l'adresse utilisée dans le code :

```text
http://localhost:11434
```

Le service de l'assistant utilise `qwen2.5:3b` pour les réponses conversationnelles et pour la détection de frustration.

### 2.6 Configurer les variables d'environnement

Le fichier `app/config.py` charge le fichier `.env` situé dans le dossier `app/`. Il faut donc créer le fichier suivant :

```text
app/.env
```

Ajoutez-y une clé secrète JWT :

```env
JWT_SECRET_KEY=remplacer_par_une_cle_longue_et_aleatoire
```

Générez une clé suffisamment longue et aléatoire pour votre environnement. Ne publiez jamais ce fichier sur GitHub : `.env` est déjà exclu par le `.gitignore`.

### 2.7 Vérifier les données

Le projet contient une base SQLite à cet emplacement :

```text
datas/database.db
```

La configuration SQLAlchemy pointe vers ce fichier. Les fichiers `users.csv`, `orders.csv` et `corrected_orders.csv` sont également présents dans `datas/`, mais le code applicatif consulté utilise la base SQLite ; il ne charge pas automatiquement les CSV au démarrage.

Pour vous connecter à l'interface, utilisez une identité déjà présente dans la table `users` de la base. Il n'y a pas de formulaire d'inscription dans l'application actuelle : la connexion vérifie la correspondance entre l'e-mail, le nom et le prénom.

### 2.8 Lancer l'application

L'application comporte deux processus à démarrer dans deux terminaux distincts, depuis la racine du dépôt.

**Terminal 1 — API Flask**

Activez l'environnement virtuel, puis lancez :

```bash
python -m app.main
```

L'API est alors accessible à l'adresse :

```text
http://localhost:5000
```

Vous pouvez vérifier son état avec :

```bash
curl http://localhost:5000/health
```

La réponse attendue est :

```json
{
  "status": "ok"
}
```

**Terminal 2 — Interface Streamlit**

Dans un second terminal, activez également l'environnement virtuel, puis lancez :

```bash
streamlit run frontend/chatbot.py
```

Streamlit affiche l'adresse locale de l'interface dans le terminal (généralement `http://localhost:8501`). Ouvrez cette adresse dans votre navigateur.

### 2.9 Utiliser l'assistant

1. Ouvrez l'interface Streamlit.
2. Connectez-vous avec l'e-mail, le nom et le prénom d'un utilisateur présent dans la base SQLite.
3. Posez une question concernant vos commandes, par exemple :
   - « Quelles sont mes dernières commandes ? »
   - « Combien de commandes ai-je passées ? »
   - « Ai-je des commandes expédiées ? »
   - « Quel est le statut de ma dernière commande ? »
4. L'assistant interroge les données à l'aide de ses outils et formule une réponse en français.
5. Utilisez **Nouvelle conversation** pour démarrer un nouvel échange : la mémoire serveur est réinitialisée lors de la prochaine question.
6. Utilisez **Déconnexion** pour quitter la session.

La durée de validité du JWT est de 15 minutes. Si le token expire, l'interface demande à l'utilisateur de se reconnecter.

### 2.10 Lancer les tests

Depuis la racine du projet, avec l'environnement virtuel activé :

```bash
pytest pytest/
```

Les tests couvrent notamment :

- le endpoint de santé `/health` ;
- la connexion et les cas d'identité invalide ;
- la consultation des commandes avec authentification ;
- l'isolation des commandes selon l'utilisateur connecté.

---

## Remarques

- Le projet est configuré pour un usage local : le frontend appelle l'API sur `localhost:5000` et le backend appelle Ollama sur `localhost:11434`.
- Le fichier `app/.env` doit être créé avant le lancement, car l'application refuse de démarrer si `JWT_SECRET_KEY` est absent.
- La route de réinitialisation de mémoire existe côté Flask. Dans le frontend actuel, `RESET_ON_LOGOUT` est réglé sur `False` : la mémoire n'est donc pas automatiquement effacée à la déconnexion.
- Le dépôt fourni ne contient pas de `requirements.txt` ni de procédure d'import des CSV dans SQLite. Ces étapes ne sont donc pas automatisées par les commandes ci-dessus.
