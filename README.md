# Migration de données médicales vers MongoDB (Docker & Python)

Pipeline ETL conteneurisé permettant d'auditer, nettoyer, typifier et migrer un jeu de données hospitalières (`healthcare_dataset.csv`) vers **MongoDB**, avec gestion des accès par rôles (RBAC) et suite de tests automatisés.

## Architecture du projet

- **`explore.py`** : Script d'audit exploratoire initial analysant la volumétrie brute (55 500 lignes, 15 colonnes), les types et les anomalies (534 doublons exacts).
- **`migrate.py`** : Script ETL Python modulaire (`pandas`, `pymongo`) structuré en 4 étapes : extraction, nettoyage/normalisation (`snake_case`, minuscules, typage BSON `ISODate` et `Double`, dédoublonnage de 534 lignes), chargement des 54 966 documents uniques dans `healthcare_db.admissions`, et création de 2 index (`medical_condition` et `date_of_admission`).
- **`Dockerfile`, `.dockerignore` & `docker-compose.yml`** : Orchestration de deux services isolés sur le réseau bridge `healthcare_net` :
  - `healthcare-mongodb` (`mongo:latest`) avec volume persistant (`mongo_data`) et `healthcheck` authentifié.
  - `healthcare-migration` (`python:3.12-slim`) exécutant automatiquement la migration dès que MongoDB est opérationnel.
- **`mongo-init.js`** : Script d'initialisation créant deux utilisateurs dédiés sur `healthcare_db` selon le principe du moindre privilège :
  - `etl_user` : rôle `readWrite` (utilisé par le pipeline ETL et les tests).
  - `analyst_user` : rôle `read` (accès analytique en lecture seule).
- **`test_migration.py`** : Suite de 5 tests automatisés avec `pytest` validant la volumétrie, le typage BSON, l'unicité, l'indexation et le cycle CRUD.
- **`.env.example`** : Modèle des variables d'environnement requises (les identifiants réels sont isolés dans `.env`, exclu de Git).
- **`docs/`** : Documentation complémentaire présentant l'architecture cible de déploiement cloud sur Microsoft Azure (Azure Cosmos DB, Container Instances, Key Vault).

## Modèle de données NoSQL (`healthcare_db.admissions`)

Chaque admission hospitalière est modélisée sous forme d'un document BSON autonome. Ce choix d'agrégat naturel évite les jointures multiples tout en garantissant des temps de réponse rapides sur les requêtes analytiques.

| Champ | Type BSON | Contrainte / Index | Description |
| :--- | :--- | :--- | :--- |
| `_id` | `ObjectId` | Clé primaire (`_id_`) | Identifiant unique généré automatiquement par MongoDB |
| `name` | `String` | Normalisé (minuscules) | Nom complet du patient |
| `age` | `Int32` | — | Âge du patient au moment de l'admission |
| `gender` | `String` | Normalisé (minuscules) | Genre du patient (`male`, `female`) |
| `blood_type` | `String` | Normalisé (minuscules) | Groupe sanguin (`a+`, `b-`, `o+`, etc.) |
| `medical_condition` | `String` | **Index simple (`{ medical_condition: 1 }`)** | Pathologie diagnostiquée (`cancer`, `diabetes`, etc.) |
| `date_of_admission` | `Date` (`ISODate`) | **Index simple (`{ date_of_admission: 1 }`)** | Date d'entrée à l'hôpital |
| `discharge_date` | `Date` (`ISODate`) | — | Date de sortie de l'hôpital |
| `admission_type` | `String` | Normalisé (minuscules) | Type d'admission (`urgent`, `emergency`, `elective`) |
| `room_number` | `Int32` | — | Numéro de chambre attribué |
| `doctor` | `String` | Normalisé (minuscules) | Médecin traitant |
| `hospital` | `String` | Normalisé (minuscules) | Établissement hospitalier |
| `insurance_provider` | `String` | Normalisé (minuscules) | Organisme d'assurance santé |
| `billing_amount` | `Double` | Arrondi à 2 décimales | Montant facturé pour le séjour |
| `medication` | `String` | Normalisé (minuscules) | Traitement médicamenteux prescrit |
| `test_results` | `String` | Normalisé (minuscules) | Résultat des examens (`normal`, `abnormal`, `inconclusive`) |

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
├── migrate.py            # Script ETL modulaire et création des index
├── mongo-init.js         # Création des utilisateurs RBAC MongoDB
├── README.md             # Documentation du projet
├── requirements.txt      # Dépendances Python
└── test_migration.py     # Tests d'intégrité et CRUD (pytest)
```

## Démarrage rapide (Exécution de la migration)

### 1. Prérequis
- **Docker** et **Docker Compose** installés sur votre machine.
- Le fichier source `healthcare_dataset.csv` placé manuellement dans un dossier `data/` à la racine du projet (`data/healthcare_dataset.csv`).

### 2. Configuration des variables d'environnement
Copiez le fichier modèle et renseignez vos identifiants locaux :

```bash
cp .env.example .env
```

### 3. Lancement de l'infrastructure et de la migration
Démarrez MongoDB en arrière-plan (`-d`), initialisez les rôles RBAC et exécutez automatiquement le script ETL :

```bash
docker compose up -d --build
```

Vous pouvez suivre le déroulement des 4 étapes de la migration via les logs :

```bash
docker logs healthcare-migration
```

Le conteneur `healthcare-migration` s'arrête automatiquement (`Exited (0)`) une fois les 54 966 documents insérés et indexés.

### 4. Exécution des tests automatisés (`pytest`)
Validez l'intégrité des données migrées, les index et le cycle CRUD directement dans le conteneur :

```bash
docker compose run --rm migration pytest
```