# 🏥 Projet de Data Engineering : Migration de Données Médicales vers MongoDB (Docker & AWS)

## 📌 1. Contexte et Objectifs du Projet

Dans le cadre de la modernisation du système d'information de santé d'un client, ce projet vise à migrer un dataset volumineux de données patients (`healthcare_dataset.csv`, comprenant **55 500 enregistrements**) depuis un stockage plat (CSV) vers une base de données NoSQL distribuée (**MongoDB**).

### Objectifs principaux :

* **Flexibilité du schéma :** Modéliser les données médicales sous forme de documents JSON/BSON avec typage strict (dates ISO, montants numériques) pour faciliter l'évolution future des attributs de santé.

* **Sécurité et contrôle d'accès (RBAC) :** Mettre en place l'authentification SCRAM-SHA-256, des rôles applicatifs dédiés (`migrate_role`, `medecin`, `infirmiere`) via `init-roles.js`, un réseau isolé (`medical_net`), une liaison locale restreinte (`127.0.0.1:27017`) et un volume persistant (`mongodb_data`).

* **Conteneurisation complète :** Déployer un environnement reproductible et isolé via **Docker** (`Dockerfile` dédié pour l'application Python et `docker-compose.yml` pour orchestrer `mongo` et `migrate`).

* **Optimisation & Qualité :** Automatiser le pipeline ETL via un script Python (`migrate.py`) utilisant l'insertion par lots (*Bulk Insert* de 10 000 documents) et valider l'intégrité globale avec une suite de tests (`pytest`).

* **Préparation au Cloud (AWS) :** Concevoir l'architecture cible scalable sur **AWS** (Amazon S3, Amazon DocumentDB, AWS Fargate).

## 🗂️ 2. Structure Complète du Projet

```
medical-project/
│
├── .env                       # Variables d'environnement sensibles (ignoré par Git)
├── .env.example               # Modèle de variables d'environnement (identifiants, rôles, base)
├── .gitignore                 # Fichiers et dossiers ignorés par Git (venv/, __pycache__/, .env, .DS_Store)
├── Dockerfile                 # Image Docker légère (python:3.11-slim) pour le script de migration
├── docker-compose.yml         # Orchestration multi-conteneurs (medical_mongo_db + medical_migrate)
├── healthcare_dataset.csv     # Dataset source (55 500 lignes, 15 attributs)
├── init-roles.js              # Initialisation des rôles et comptes applicatifs (SCRAM-SHA-256)
├── migrate.py                 # Pipeline ETL principal : nettoyage, typage et insertion par lots (Pandas/PyMongo)
├── test_migration.py          # Suite de tests d'intégrité automatisée (Pytest)
├── requirements.txt           # Liste des dépendances Python (pandas, pymongo, pytest)
└── README.md                  # Documentation technique détaillée du projet

```

## 🛠️ 3. Technologies et Stack Technique

* **Langage de programmation :** Python 3.x

* **Traitement de données :** `pandas` (lecture CSV et conversion BSON)

* **Pilote MongoDB :** `pymongo`

* **Conteneurisation :** Docker Desktop, Docker Compose (Image officielle `mongo:7.0`)

* **Sécurité & Authentification :** SCRAM-SHA-256, contrôle d'accès basé sur les rôles (RBAC), réseau bridge dédié (`medical_net`), volume `mongodb_data`

* **Tests unitaires & Intégrité :** `pytest`

* **Base de données NoSQL :** MongoDB 7.0 (Local), Amazon DocumentDB (Cible Cloud AWS)

## 🚀 4. Guide d'Installation et d'Exécution Pas-à-Pas

### Prérequis Système

* **Docker Desktop** installé et démarré.

* Un fichier `.env` configuré à partir de `.env.example` (identifiants administrateur, comptes et mots de passe des rôles, nom de base et de collection).

### Étape 1 : Se placer dans le dossier du projet

```
cd ~/Desktop/medical-project

```

### Étape 2 : Construire l'image et lancer l'infrastructure complète (`mongo` + `migrate`) :

```
docker compose up -d --build && docker compose logs -f migrate

```

Docker démarre le conteneur `medical_mongo_db` (avec contrôle de santé `healthcheck` et exécution de `init-roles.js`), attend qu'il soit sain, puis lance `medical_migrate` sur le réseau `medical_net` pour charger les données vers MongoDB.

*Résultat attendu dans les logs de `migrate` :*

```
============================================================
🚀 DÉBUT DE LA MIGRATION VERS MONGODB
============================================================
📖 Chargement du fichier CSV : /app/data/healthcare_dataset.csv...
-> 55500 lignes chargées depuis le CSV.
🧹 Nettoyage et typage des données en cours...
🔌 Connexion authentifiée à MongoDB (base: 'medical_db', collection: 'patients')...
⚙️ Création des index (Medical Condition, Age)...
📥 Insertion des données par lots de 10000 documents...
   -> 10000 / 55500 documents insérés...
   -> 20000 / 55500 documents insérés...
   -> 30000 / 55500 documents insérés...
   -> 40000 / 55500 documents insérés...
   -> 50000 / 55500 documents insérés...
   -> 55500 / 55500 documents insérés...
============================================================
✅ MIGRATION TERMINÉE AVEC SUCCÈS !
📊 Total de documents dans MongoDB : 55500
============================================================

```

*Pour vérifier l'état des conteneurs :*

```
docker compose ps

```

### Étape 3 : Lancer la suite d'assurance qualité (`pytest`)

Exécutez les tests d'intégration et de validation des données directement sur le réseau interne Docker (`medical_net`) avec les variables d'environnement de `.env` :

```
set -a && source .env && set +a
docker compose run --rm migrate pytest test_migration.py

```

## 🔐 5. Sécurité, Authentification (SCRAM-SHA-256) et Contrôle d'Accès (RBAC)

### Mécanisme d'authentification : SCRAM-SHA-256

L'instance MongoDB (`mongo:7.0`) impose l'authentification et s'appuie sur **SCRAM-SHA-256** (*Salted Challenge Response Authentication Mechanism* avec SHA-256) pour l'authentification des comptes :

* **Pas de mot de passe en clair sur le réseau :** le client et le serveur échangent des preuves cryptographiques basées sur un sel (*salt*) et des itérations de hachage SHA-256 plutôt que de transmettre le mot de passe en clair.

* **Protection renforcée contre le rejeu et le craquage :** chaque authentification repose sur un *challenge* aléatoire et chaque utilisateur dispose d'un sel distinct, limitant l'efficacité des attaques par dictionnaire hors ligne ou par rejeu.

* **Cloisonnement réseau, exposition locale et persistance :** les services communiquent via le réseau privé `medical_net`, le port `27017` n'est lié qu'à `127.0.0.1` sur la machine hôte, le script d'initialisation `init-roles.js` est monté en lecture seule (`:ro`), et les données sont conservées dans le volume nommé `mongodb_data`.

### Rôles créés (`init-roles.js`) et justification

Les rôles et utilisateurs sont créés lors de l'initialisation de la base via `init-roles.js` à partir des variables définies dans `.env` :

| Rôle | Périmètre / Droits | Justification |
| :--- | :--- | :--- |
| `migrate_role` | Droits d'écriture/insertion et de gestion de collection nécessaires à la migration et à la mise à jour des données dans `medical_db` | Applique le principe du moindre privilège au service `medical_migrate` : il peut charger et maintenir les données patients sans disposer de droits administrateur globaux (`root`). |
| `medecin` | Accès adapté aux besoins cliniques sur les données de `medical_db` (lecture et opérations cliniques prévues dans `init-roles.js`) | Permet au corps médical de consulter et exploiter les informations nécessaires au suivi clinique tout en restant restreint à la base `medical_db`. |
| `infirmiere` | Accès restreint aux opérations utiles au suivi infirmier dans `medical_db` | Limite l'exposition des données sensibles selon la fonction et évite d'attribuer des privilèges larges ou administratifs non requis pour le rôle infirmier. |

### Vérification des rôles et privilèges dans MongoDB

Pour contrôler que les rôles (`migrate_role`, `medecin`, `infirmiere`) et leurs privilèges sont bien présents dans `medical_db` :

1. **Charger temporairement les variables d'environnement du fichier `.env` dans le shell :**
   * `set -a` active l'export automatique de toute variable définie ou sourcée dans le shell courant.
   * `source .env` charge les identifiants et variables de configuration définis dans `.env` (sans avoir à les saisir en clair sur la ligne de commande).
   * `set +a` désactive l'export automatique une fois le fichier chargé.

2. **Interroger les rôles et leurs privilèges via `mongosh` dans `medical_mongo_db` :**
   * `docker exec -i medical_mongo_db` exécute la commande dans le conteneur MongoDB avec l'entrée standard ouverte.
   * `mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin medical_db` authentifie le compte administrateur sur la base `admin` puis cible la base `medical_db`.
   * `--eval 'db.getRoles({ showPrivileges: true })'` affiche la liste des rôles de `medical_db` ainsi que le détail de leurs privilèges (`privileges` et `roles` hérités).

```
set -a && source .env && set +a
docker exec -i medical_mongo_db mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin medical_db --eval 'db.getRoles({ showPrivileges: true })'

```

## 🔍 6. Conception et Modélisation NoSQL

### Structure des Données (`medical_db` / `patients`)

Chaque ligne du CSV original est nettoyée, typée (conversion des dates et valeurs numériques, gestion des valeurs nulles `NaN` vers `None`) et convertie en un document JSON/BSON structuré au format suivant :

```
{
  "_id": ObjectId("654321abcdef1234567890ab"),
  "Name": "Bobby Jackson",
  "Age": 42,
  "Gender": "Male",
  "Blood Type": "B+",
  "Medical Condition": "Cancer",
  "Date of Admission": ISODate("2024-01-15T00:00:00Z"),
  "Doctor": "Matthew Smith",
  "Hospital": "Sons and Daughters Hospital",
  "Insurance Provider": "Blue Cross",
  "Billing Amount": 18856.27,
  "Room Number": 302,
  "Admission Type": "Emergency",
  "Discharge Date": ISODate("2024-02-02T00:00:00Z"),
  "Medication": "Paracetamol",
  "Test Results": "Normal"
}

```

### Stratégie d'Indexation et Performance

* **Optimisation mémoire :** Insertion par lots (*chunks*) de 10 000 documents (`BATCH_SIZE = 10000`) via `insert_many()`.

* **Indexation B-Tree :** Pour accélérer les requêtes analytiques et filtrages médicaux fréquents, des index ascendants ont été configurés sur les champs `Medical Condition` et `Age` :

```
collection.create_indexes([
    IndexModel([("Medical Condition", ASCENDING)]),
    IndexModel([("Age", ASCENDING)])
])

```

## 🧪 7. Plan d'Assurance Qualité & Tests d'Intégrité (`test_migration.py`)

La validation du pipeline repose sur 3 tests automatisés exécutés avec Pytest :

1. **`test_mongo_connection` :** Établit un ping d'administration pour confirmer la réactivité du service MongoDB.

2. **`test_document_count` :** Compare dynamiquement le nombre de lignes du fichier CSV source ($N = 55\ 500$) avec le nombre de documents comptabilisés dans la collection `patients`.

3. **`test_sample_document_integrity` :** Valide le schéma d'un document échantillon en vérifiant la présence et la conformité des champs critiques (`Name`, `Medical Condition`, `Billing Amount`).

## ☁️ 8. Architecture Cible & Stratégie Cloud (AWS)

Pour répondre aux enjeux de montée en charge, de haute disponibilité et de sécurité des données de santé (HDS / HIPAA), l'infrastructure est prête à être migrée sur le Cloud **AWS** :

```
[ Fichier CSV ] ──> [ Amazon S3 ] ──> [ AWS Fargate (ECS) ] ──> [ Amazon DocumentDB ]
 (Source Brute)     (Bucket Privé)     (Task Ingestion)        (Cluster NoSQL Multi-AZ)

```

| Composant Cible AWS | Rôle et Justification Technique |
| :--- | :--- |
| **Amazon S3** | Stockage sécurisé (KMS SSE-S3), durable (99,999999999%) et économique des fichiers CSV sources. |
| **Amazon DocumentDB** | Base NoSQL distribuée fully-managed compatible MongoDB. Gestion automatique des sauvegardes, réplication multi-AZ et scalabilité horizontale. |
| **AWS Fargate (ECS)** | Exécution conteneurisée et *serverless* du script `migrate.py` sans gestion ni maintenance des instances sous-jacentes. |
| **AWS KMS & IAM** | Gestion fine des accès (Moindre Privilège) et chiffrement systématique des données au repos et en transit (TLS/SSL). |

## 📝 9. Journal de Bord & Suivi de Projet

* \[x\] Initialisation du repository (`medical-project`), configuration de `.gitignore` et de l'environnement virtuel (`venv`).

* \[x\] Conteneurisation complète via `Dockerfile` et orchestration multi-services via `docker-compose.yml` (`medical_mongo_db` et `medical_migrate`).

* \[x\] Sécurisation de l'accès et de l'infrastructure : authentification SCRAM-SHA-256, rôles RBAC (`migrate_role`, `medecin`, `infirmiere`) via `init-roles.js`, réseau `medical_net`, liaison `127.0.0.1:27017` et volume `mongodb_data`.

* \[x\] Écriture et optimisation du script ETL `migrate.py` (nettoyage, typage, indexation et insertion par lots de 55 500 documents).

* \[x\] Développement de la suite de tests automatisée `test_migration.py` (`pytest`).

* \[x\] Validation des critères d'intégrité de données (55 500 documents migrés et vérifiés dans MongoDB).

* \[x\] Conception du dossier d'architecture pour le déploiement sur AWS.