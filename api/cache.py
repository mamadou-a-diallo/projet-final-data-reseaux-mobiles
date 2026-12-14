# Chargement, mise en cache et filtrage des données territoriales

# Réutilisation de la fonction de lecture MySQL de l'API
from base import lire


# 1. Initialisation du cache mémoire

# Dictionnaire destiné à conserver les résultats des trois vues SQL
cache_kpi = {}


# 2. Chargement des vues SQL

def charger_cache():
    """Charge les trois vues SQL en mémoire."""

    # Lecture des vues territoriales validées lors de l'EDA
    communes = lire("SELECT * FROM vue_kpi_communes")
    departements = lire("SELECT * FROM vue_kpi_departements")

    # Lecture de la vue descriptive des supports radiomobiles
    sites = lire("SELECT * FROM vue_sites_radio")

    # Mise à jour du cache après le chargement réussi des trois vues
    cache_kpi.update({
        "communes": communes,
        "departements": departements,
        "sites": sites
    })


# 3. Consultation et filtrage des données

def filtrer_kpi(territoire, **filtres):
    """Retourne les données correspondant aux filtres renseignés."""

    # Récupération des données depuis le cache
    donnees = cache_kpi[territoire]

    # Conservation uniquement des filtres renseignés
    filtres_actifs = {
        colonne: valeur
        for colonne, valeur in filtres.items()
        if valeur is not None
    }

    # Sélection des lignes respectant simultanément tous les filtres
    return [
        ligne for ligne in donnees
        if all(
            ligne[colonne] == valeur
            for colonne, valeur in filtres_actifs.items()
        )
    ]