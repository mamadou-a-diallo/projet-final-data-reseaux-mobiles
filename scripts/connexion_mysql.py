import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL, text


def creer_moteur_mysql():
    """Charge la configuration et crée le moteur de connexion MySQL."""

    # Chargement du fichier .env situé à la racine du projet
    chemin_env = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(chemin_env, interpolate=False, override=True)

    # Vérification des variables obligatoires
    variables = [
        "MYSQL_BASE_DE_DONNEES",
        "MYSQL_HOTE",
        "MYSQL_PORT",
        "MYSQL_UTILISATEUR",
        "MYSQL_MOT_DE_PASSE"
    ]

    for variable in variables:
        if not os.getenv(variable):
            raise ValueError(f"Variable manquante : {variable}")

    # Configuration de la connexion MySQL
    url = URL.create(
        "mysql+pymysql",
        username=os.getenv("MYSQL_UTILISATEUR"),
        password=os.getenv("MYSQL_MOT_DE_PASSE"),
        host=os.getenv("MYSQL_HOTE"),
        port=int(os.getenv("MYSQL_PORT")),
        database=os.getenv("MYSQL_BASE_DE_DONNEES")
    )

    # Création du moteur SQLAlchemy
    moteur = create_engine(url, pool_pre_ping=True)

    return moteur


# Test de connexion lors de l'exécution directe du script
if __name__ == "__main__":

    moteur = creer_moteur_mysql()

    try:
        with moteur.connect() as connexion:
            print("Base connectée :", connexion.execute(
                text("SELECT DATABASE()")
            ).scalar())

            print("Utilisateur :", connexion.execute(
                text("SELECT CURRENT_USER()")
            ).scalar())

        print("Connexion MySQL réussie.")

    finally:
        moteur.dispose()