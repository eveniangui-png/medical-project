import os
import pandas as pd
from pymongo import MongoClient, IndexModel, ASCENDING


def get_mongo_uri(db_name: str) -> str:
    uri = os.getenv("MONGO_URI")
    if uri:
        return uri

    user = os.getenv("MONGO_MIGRATE_USER")
    password = os.getenv("MONGO_MIGRATE_PASSWORD")
    host = os.getenv("MONGO_HOST", "mongo")
    port = os.getenv("MONGO_PORT", "27017")
    auth_source = os.getenv("MONGO_AUTH_SOURCE", db_name)

    if not user or not password:
        raise ValueError(
            "Authentification requise : définis MONGO_URI ou MONGO_MIGRATE_USER et MONGO_MIGRATE_PASSWORD."
        )

    return f"mongodb://{user}:{password}@{host}:{port}/{db_name}?authSource={auth_source}"


def clean_and_prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoie et convertit les types des données du dataset médical."""
    print("🧹 Nettoyage et typage des données en cours...")

    df.columns = df.columns.str.strip()

    if "Age" in df.columns:
        df["Age"] = pd.to_numeric(df["Age"], errors="coerce")
    if "Billing Amount" in df.columns:
        df["Billing Amount"] = pd.to_numeric(df["Billing Amount"], errors="coerce")

    if "Date of Admission" in df.columns:
        df["Date of Admission"] = pd.to_datetime(df["Date of Admission"], errors="coerce")
    if "Discharge Date" in df.columns:
        df["Discharge Date"] = pd.to_datetime(df["Discharge Date"], errors="coerce")

    df = df.where(pd.notnull(df), None)
    return df


def run_migration() -> None:
    csv_path = os.getenv("CSV_PATH", "/app/data/healthcare_dataset.csv")
    db_name = os.getenv("MONGO_INITDB_DATABASE", "medical_db")
    collection_name = os.getenv("MONGO_COLLECTION", "patients")
    batch_size = int(os.getenv("BATCH_SIZE", "10000"))
    mongo_uri = get_mongo_uri(db_name)

    print("=" * 60)
    print("🚀 DÉBUT DE LA MIGRATION VERS MONGODB")
    print("=" * 60)

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Le fichier source '{csv_path}' est introuvable.")

    print(f"📖 Chargement du fichier CSV : {csv_path}...")
    df = pd.read_csv(csv_path)
    total_rows = len(df)
    print(f"-> {total_rows} lignes chargées depuis le CSV.")

    df = clean_and_prepare_data(df)

    print(f"🔌 Connexion authentifiée à MongoDB (base: '{db_name}', collection: '{collection_name}')...")
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)

    try:
        client.admin.command("ping")
        db = client[db_name]
        collection = db[collection_name]

        print("⚙️ Création des index (Medical Condition, Age)...")
        collection.create_indexes([
            IndexModel([("Medical Condition", ASCENDING)]),
            IndexModel([("Age", ASCENDING)]),
        ])

        print(f"📥 Insertion des données par lots de {batch_size} documents...")
        data_dicts = df.to_dict(orient="records")

        inserted_count = 0
        for i in range(0, len(data_dicts), batch_size):
            batch = data_dicts[i : i + batch_size]
            if batch:
                result = collection.insert_many(batch)
                inserted_count += len(result.inserted_ids)
                print(f"   -> {inserted_count} / {total_rows} documents insérés...")

        print("=" * 60)
        print("✅ MIGRATION TERMINÉE AVEC SUCCÈS !")
        print(f"📊 Total de documents dans MongoDB : {collection.count_documents({})}")
        print("=" * 60)
    finally:
        client.close()


if __name__ == "__main__":
    run_migration()