# Connexion et lecture des données MySQL par l'API REST

# Ajout du dossier scripts aux chemins de recherche des modules Python
import sys

# Manipulation des chemins des fichiers et dossiers
from pathlib import Path

# Préparation des requêtes SQL paramétrées
from sqlalchemy import text 


# 1. Configuration des chemins

# Identification de la racine du projet depuis l'emplacement de base.py
racine_projet = Path(__file__).resolve().parents[1]

# Construction du chemin vers le dossier scripts
dossier_scripts = racine_projet / "scripts"

# Ajout du dossier scripts aux chemins de recherche Python
sys.path.insert(0, str(dossier_scripts))


# 2. Réutilisation de la connexion MySQL existante

# Import de la fonction centralisée de connexion MySQL
from connexion_mysql import creer_moteur_mysql

# Création du moteur SQLAlchemy avec le compte API en lecture seule
moteur = creer_moteur_mysql(profil="api")


# 3. Lecture des données MySQL

def lire(requete, **parametres):
    """Exécute une requête de lecture SQL paramétrée."""

    # Récupération d'une connexion depuis le pool SQLAlchemy
    with moteur.connect() as connexion:

        # Exécution de la requête SQL avec ses éventuels paramètres
        resultat = connexion.execute(
            text(requete),
            parametres
        )

        # Conversion des résultats SQL en une liste de dictionnaires
        return [dict(ligne) for ligne in resultat.mappings()]