# Migration de données médicales vers MongoDB (Docker & Python)

Pipeline ETL conteneurisé permettant d'auditer, nettoyer, typifier et migrer un jeu de données hospitalières (`healthcare_dataset.csv`) vers **MongoDB**, avec gestion des accès par rôles (RBAC) et suite de tests automatisés.

## Architecture du projet

* **`explore.py`** : Script d'audit exploratoire initial analysant la volumétrie brute (55 500 lignes, 15 colonnes), les types et les anomalies (534 doublons exacts).
* **`migrate.py`** : Script ETL Python (`pandas`, `pymongo`) assurant la normalisation des colonnes (`snake_case`) et des chaînes de caractères, la conversion stricte des dates au format BSON `ISODate`, le dédoublonnage (54 966 enregistrements uniques conservés), l'insertion dans la collection `admissions` et la création de 2 index (`medical_condition` et `date_of_admission`).
* **`Dockerfile`, `.dockerignore` & `docker-compose.yml`** : Orchestration de deux services isolés sur le réseau bridge `healthcare_net` :
  * `healthcare-mongodb` (`mongo:latest`) avec volume persistant (`mongo_data`) et `healthcheck` authentifié.
  * `healthcare-migration` (`python:3.12-slim`) exécutant automatiquement la migration dès que MongoDB est opérationnel.
* **`mongo-init.js`** : Script d'initialisation créant deux utilisateurs dédiés sur `healthcare_db` selon le principe du moindre privilège :
  * `etl_user` : rôle `readWrite` (utilisé par le pipeline ETL et les tests).
  * `analyst_user` : rôle `read` (accès analytique en lecture seule).
* **`test_migration.py`** : Suite de 5 tests automatisés avec `pytest` validant la volumétrie, le typage BSON, l'unicité, l'indexation et le cycle CRUD.
* **`.env.example`** : Modèle des variables d'environnement requises (les identifiants réels sont isolés dans `.env`, exclu de Git).
* **`docs/`** : Documentation complémentaire présentant l'architecture cible de déploiement cloud sur Microsoft Azure (Azure Cosmos DB, Container Instances, Key Vault).

## Structure du dépôt

```text
├── data/                 # Dossier local pour le fichier CSV source (ignoré par Git)
├── docs/                 # Étude d'architecture cible sur Microsoft Azure
├── .dockerignore         # Exclusion des fichiers inutiles lors du build Docker
├── .env.example          # Modèle de configuration des identifiants
├── .gitignore            # Exclusion des secrets (.env), données (.csv) et caches
├── docker-compose.yml    # Orchestration des conteneurs, réseau et volume
├── Dockerfile            # Image du service de migration Python
├── explore.py            # Script d'audit exploratoire des données brutes
├── migrate.py            # Script ETL et création des index
├── mongo-init.js         # Création des utilisateurs RBAC MongoDB
├── README.md             # Documentation du projet
├── requirements.txt      # Dépendances Python
└── test_migration.py     # Tests d'intégrité et CRUD (pytest)

## Démarrage rapide (Exécution de la migration)

### 1. Prérequis
* **Docker** et **Docker Compose** installés sur votre machine.
* Le fichier source `healthcare_dataset.csv` placé manuellement dans un dossier `data/` à la racine du projet (`data/healthcare_dataset.csv`).

### 2. Configuration des variables d'environnement
Copiez le fichier modèle et renseignez vos identifiants :
Dans le terminal:
cp .env.example .env

### 3.Lancement de l'infrastructure et de la migration
Démarrez MongoDB, initialisez les rôles RBAC et exécutez automatiquement le script ETL :
Dans le terminal:
docker compose up --build

Le conteneur healthcare-migration s'arrête automatiquement (exited with code 0) une fois les 54 966 documents insérés et indexés.

4. Exécution des tests automatisés (c'est la dernière partie)
Validez l'intégrité des données migrées et le cycle CRUD avec pytest:
Egalement dans le terminal:
docker compose run --rm healthcare-migration pytest














