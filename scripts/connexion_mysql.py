# Module centralisé de connexion à MySQL

# Accès aux variables d'environnement
import os

# Identification du chemin du fichier .env
from pathlib import Path

# Chargement des variables du fichier .env
from dotenv import load_dotenv

# Création du moteur SQLAlchemy, construction de l'URL de connexion
# et exécution des requêtes SQL
from sqlalchemy import create_engine, URL, text


def creer_moteur_mysql(profil="etl"):
    """Crée le moteur SQLAlchemy selon le profil MySQL sélectionné."""

    # Chargement du fichier .env situé à la racine du projet
    chemin_env = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(chemin_env, interpolate=False, override=True)

    # Sélection des variables d'authentification selon le profil
    if profil == "etl":

        # Compte dédié au pipeline ETL et à l'analyse exploratoire
        variable_utilisateur = "MYSQL_UTILISATEUR"
        variable_mot_de_passe = "MYSQL_MOT_DE_PASSE"

    elif profil == "api":

        # Compte dédié à FastAPI disposant uniquement de droits de lecture
        variable_utilisateur = "MYSQL_API_UTILISATEUR"
        variable_mot_de_passe = "MYSQL_API_MOT_DE_PASSE"

    else:

        # Rejet de tout profil non autorisé
        raise ValueError(f"Profil MySQL inconnu : {profil}")

    # Vérification des variables obligatoires selon le profil sélectionné
    variables = [
        "MYSQL_BASE_DE_DONNEES",
        "MYSQL_HOTE",
        "MYSQL_PORT",
        variable_utilisateur,
        variable_mot_de_passe
    ]

    for variable in variables:

        if not os.getenv(variable):
            raise ValueError(f"Variable manquante : {variable}")

    # Configuration de la connexion MySQL
    # Les paramètres serveur sont communs aux deux profils
    url = URL.create(
        "mysql+pymysql",
        username=os.getenv(variable_utilisateur),
        password=os.getenv(variable_mot_de_passe),
        host=os.getenv("MYSQL_HOTE"),
        port=int(os.getenv("MYSQL_PORT")),
        database=os.getenv("MYSQL_BASE_DE_DONNEES")
    )

    # Création du moteur SQLAlchemy
    # Vérification des connexions avant leur réutilisation
    moteur = create_engine(url, pool_pre_ping=True)

    return moteur


# Test de connexion lors de l'exécution directe du script
if __name__ == "__main__":

    # Utilisation du profil ETL par défaut
    moteur = creer_moteur_mysql()

    try:

        # Ouverture d'une connexion MySQL
        with moteur.connect() as connexion:

            # Vérification de la base de données utilisée
            print("Base connectée :", connexion.execute(
                text("SELECT DATABASE()")
            ).scalar())

            # Vérification du compte MySQL utilisé
            print("Utilisateur :", connexion.execute(
                text("SELECT CURRENT_USER()")
            ).scalar())

        print("Connexion MySQL réussie.")

    finally:

        # Libération des connexions du moteur SQLAlchemy
        moteur.dispose()