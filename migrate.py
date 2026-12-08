"""
Pipeline ETL de migration des données médicales (CSV -> MongoDB).

Étapes du pipeline :
1. Extraction des données brutes depuis le fichier CSV.
2. Nettoyage, normalisation, dédoublonnage et typage strict (BSON).
3. Création de la base MongoDB, chargement des documents et création des index.
4. Vérification post-migration de l'intégrité des données.
"""

import os
import pandas as pd
from pymongo import MongoClient


def extract_data(filepath: str) -> pd.DataFrame:
    """Étape 1 : Charge le fichier CSV source brut en mémoire."""
    print(f"[Étape 1/4] Extraction des données depuis '{filepath}'...")
    df = pd.read_csv(filepath)
    print(f" -> {len(df)} enregistrements bruts chargés ({len(df.columns)} colonnes).")
    return df


def clean_and_transform(df: pd.DataFrame) -> list[dict]:
    """
    Étape 2 : Nettoie, dédoublonne, normalise et type les données pour MongoDB.
    - Normalisation des noms de colonnes en snake_case.
    - Suppression des espaces superflus et mise en minuscules des chaînes.
    - Conversion des dates au format datetime (BSON ISODate).
    - Suppression des doublons exacts.
    - Arrondi des montants de facturation à 2 décimales (BSON Double).
    """
    print("[Étape 2/4] Nettoyage, dédoublonnage et typage BSON...")

    # Normalisation des en-têtes (minuscules + suppression des espaces)
    df.columns = df.columns.str.lower().str.strip()

    # Nettoyage des champs textuels pour éviter les incohérences de casse/espaces
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].str.strip().str.lower()

    # Conversion explicite des dates en objets datetime (stockés en ISODate dans MongoDB)
    df["date of admission"] = pd.to_datetime(df["date of admission"])
    df["discharge date"] = pd.to_datetime(df["discharge date"])

    # Dédoublonnage des enregistrements strictement identiques
    initial_count = len(df)
    df = df.drop_duplicates()
    duplicates_removed = initial_count - len(df)
    print(f" -> {duplicates_removed} doublons supprimés ({len(df)} enregistrements uniques conservés).")

    # Arrondi des montants financiers à 2 décimales
    df["billing amount"] = df["billing amount"].round(2)

    # Remplacement des espaces par des underscores (snake_case) pour les clés JSON/BSON
    df.columns = df.columns.str.replace(" ", "_")

    # Sérialisation du DataFrame en liste de dictionnaires prêts pour l'insertion
    documents = df.to_dict(orient="records")
    return documents


def create_database_and_load(documents: list[dict], mongo_uri: str, db_name: str, collection_name: str) -> None:
    """
    Étape 3 & 4 : Initialise la base MongoDB, insère les documents,
    crée les index analytiques et valide l'intégrité du chargement.
    """
    print(f"[Étape 3/4] Connexion à MongoDB et création de '{db_name}.{collection_name}'...")
    client = MongoClient(mongo_uri)

    try:
        db = client[db_name]
        collection = db[collection_name]

        # Réinitialisation de la collection pour garantir l'idempotence du pipeline
        deleted_result = collection.delete_many({})
        if deleted_result.deleted_count > 0:
            print(f" -> Collection existante nettoyée ({deleted_result.deleted_count} anciens documents supprimés).")

        # Insertion en masse (bulk insert) des documents nettoyés
        collection.insert_many(documents)
        print(f" -> {len(documents)} documents insérés avec succès.")

        # Création des index sur les axes de filtrage analytiques principaux
        print("[Étape 4/4] Création des index et vérification finale...")
        collection.create_index("medical_condition")
        collection.create_index("date_of_admission")
        print(" -> Index créés sur 'medical_condition' et 'date_of_admission'.")

        # Contrôle d'intégrité post-chargement
        nb_docs = collection.count_documents({})
        assert nb_docs == len(documents), (
            f"Erreur d'intégrité : {nb_docs} documents en base contre {len(documents)} attendus !"
        )
        print(f"Migration réussie et validée : {nb_docs} documents présents en base.")
        print("Exemple de document BSON inséré :", collection.find_one())

    finally:
        # Fermeture systématique de la connexion client
        client.close()


def main() -> None:
    """Orchestration séquentielle complète du pipeline ETL."""
    csv_filepath = "data/healthcare_dataset.csv"
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    db_name = "healthcare_db"
    collection_name = "admissions"

    raw_df = extract_data(csv_filepath)
    clean_documents = clean_and_transform(raw_df)
    create_database_and_load(clean_documents, mongo_uri, db_name, collection_name)


if __name__ == "__main__":
    main()