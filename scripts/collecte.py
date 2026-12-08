# Automatisation de la collecte des données ANFR, ARCEP QoS et API Géo

import json
import pandas as pd
import requests
import logging

from pathlib import Path


# 1. Configuration du journal et des chemins d'accès

journal = logging.getLogger(__name__)

racine_projet = Path(__file__).resolve().parents[1]

dossier_raw = racine_projet / "data" / "raw"
dossier_reference = racine_projet / "data" / "reference"


# 2. Vérification de la disponibilité des fichiers locaux

def fichier_disponible(chemin):

    return chemin.is_file() and chemin.stat().st_size > 0


# 3. Collecte des données ANFR

def collecter_anfr():

    chemin = dossier_raw / "fichier_site.csv"

    if fichier_disponible(chemin):
        journal.info("ANFR : fichier local déjà disponible.")
        return chemin

    journal.info("ANFR : début de la collecte.")

    # URL de téléchargement du fichier ANFR
    url_anfr = "https://www.data.gouv.fr/api/1/datasets/r/ed7d6285-7fa0-4c2c-bd34-be00ab5b2323"

    # Lecture directe du fichier CSV compressé en ZIP - un seul fichier
    # Conservation des identifiants au format texte pour préserver les zéros initiaux
    fichier_site = pd.read_csv(
        url_anfr,
        compression="zip",
        sep=";",
        dtype={
            "code_insee": str,
            "com_cd_insee": str,
            "sta_nm_dpt": str,
            "adr_nm_cp": str,
            "sta_nm_anfr": str
        }
    )

    # Affichage des dimensions avant filtrage
    journal.info("ANFR - Dimensions avant filtrage : %s", fichier_site.shape)

    # Standardisation des codes INSEE sur 5 caractères
    fichier_site["code_insee"] = fichier_site["code_insee"].str.zfill(5)

    # Filtrage du périmètre métropolitain : exclusion de l'outre-mer (97 et 98)
    # na=False permet de conserver les codes INSEE manquants pour le nettoyage ultérieur
    fichier_site = fichier_site[~fichier_site["code_insee"].str.startswith(("97", "98"), na=False)]

    # Affichage des dimensions après filtrage
    journal.info("ANFR - Dimensions après filtrage : %s", fichier_site.shape)

    # Sauvegarde des données collectées au format CSV dans le dossier raw, sans index
    fichier_site.to_csv(chemin, sep=";", index=False)

    journal.info("ANFR : collecte terminée.")

    return chemin


# 4. Collecte des données ARCEP QoS

def collecter_qos():

    chemin = dossier_raw / "arcep_qos.csv"

    if fichier_disponible(chemin):
        journal.info("ARCEP QoS : fichier local déjà disponible.")
        return chemin

    journal.info("ARCEP QoS : début de la collecte.")

    # URL de téléchargement des mesures QoS ARCEP 2026 en métropole
    url_arcep_qos = "https://data.arcep.fr/mobile/mesures_qualite_arcep/2026/Metropole/2026_QoS_Metropole_data_habitations.csv"

    # Lecture du fichier CSV avec le séparateur point-virgule
    # Conservation des codes INSEE commune et département au format texte afin de préserver les zéros initiaux
    arcep_qos = pd.read_csv(
        url_arcep_qos,
        sep=";",
        dtype={"insee_com": str, "insee_dep": str}
    )

    # Affichage des dimensions du DataFrame
    journal.info("ARCEP QoS - Dimensions : %s", arcep_qos.shape)

    # Sauvegarde des données collectées au format CSV dans le dossier raw, sans index
    arcep_qos.to_csv(chemin, sep=";", index=False)

    journal.info("ARCEP QoS : collecte terminée.")

    return chemin


# 5. Collecte des contours géographiques et de la population

def collecter_geo():

    chemin = dossier_raw / "communes_geo_population.geojson"

    if fichier_disponible(chemin):
        journal.info("API Géo : fichier local déjà disponible.")
        return chemin

    journal.info("API Géo : début de la collecte.")

    # URL de téléchargement des contours géographiques des communes et population
    url_api_geo_population = "https://geo.api.gouv.fr/communes"

    # Sélection des attributs démographiques et géographiques
    params = {
        "fields": "code,nom,codeDepartement,departement,codeRegion,region,codeEpci,population,surface",
        "format": "geojson",
        "geometry": "contour",
        "type": "commune-actuelle"
    }

    # Interrogation de l'API REST
    reponse = requests.get(url_api_geo_population, params=params, timeout=180)

    # Affichage du code HTTP
    journal.info("API Géo - Code HTTP : %s", reponse.status_code)

    # Vérification du succès de la requête HTTP
    reponse.raise_for_status()

    # Récupération des données au format GeoJSON
    data = reponse.json()

    # Affichage du nombre de communes avant filtrage
    journal.info("API Géo - Nombre de communes avant filtrage : %s", len(data["features"]))

    # Filtrage du périmètre métropolitain
    data["features"] = [
        f for f in data["features"]
        if not str(f["properties"].get("codeDepartement", "")).startswith(("97", "98"))
    ]

    # Affichage du nombre de communes après filtrage
    journal.info("API Géo - Nombre de communes après filtrage : %s", len(data["features"]))

    # Sauvegarde des données collectées au format GeoJSON
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(data, fichier, ensure_ascii=False)

    journal.info("API Géo : collecte terminée.")

    return chemin


# 6. Collecte du référentiel auxiliaire API Géo

def collecter_reference_geo(chemin_geo):

    chemin_reference_geo = dossier_reference / "correspondances_communes_api_geo.json"

    if fichier_disponible(chemin_reference_geo):
        journal.info("Référentiel auxiliaire : fichier local déjà disponible.")
        return chemin_reference_geo

    journal.info("Référentiel auxiliaire : début de la collecte.")

    # Récupération des départements du référentiel GeoJSON
    with open(chemin_geo, "r", encoding="utf-8") as fichier:
        data = json.load(fichier)

    departements_geo = {
        f["properties"]["codeDepartement"]
        for f in data["features"]
    }

    # Collecte complémentaire API Géo
    url_api_geo = "https://geo.api.gouv.fr/communes"

    params = {
        "fields": "code,nom,codeDepartement,anciensCodes,deleguees,associees",
        "format": "json",
        "type": "commune-actuelle"
    }

    reponse = requests.get(
        url_api_geo,
        params=params,
        timeout=180
    )

    reponse.raise_for_status()

    donnees_reference = reponse.json()

    # Vérification de la structure de la réponse
    if not isinstance(donnees_reference, list) or not donnees_reference:
        raise ValueError("Réponse API Géo vide ou non conforme.")

    # Conversion en DataFrame
    df_reference_geo = pd.DataFrame(donnees_reference)

    journal.info("Référentiel auxiliaire - Dimensions avant filtrage : %s", df_reference_geo.shape)

    # Filtrage métropolitain avant stockage
    # Réutilisation des départements du référentiel GeoJSON
    df_reference_geo = df_reference_geo.loc[
        df_reference_geo["codeDepartement"].isin(departements_geo)
    ].reset_index(drop=True)

    journal.info("Référentiel auxiliaire - Dimensions après filtrage : %s", df_reference_geo.shape)

    # Sauvegarde du référentiel métropolitain
    df_reference_geo.to_json(
        chemin_reference_geo,
        orient="records",
        force_ascii=False,
        indent=2
    )

    journal.info("Référentiel auxiliaire : collecte terminée.")

    return chemin_reference_geo


# 7. Fonction principale de collecte

def collecter():

    # Création des dossiers s'ils n'existent pas
    dossier_raw.mkdir(parents=True, exist_ok=True)
    dossier_reference.mkdir(parents=True, exist_ok=True)

    journal.info("Début de la collecte des données.")

    try:

        chemin_anfr = collecter_anfr()
        chemin_qos = collecter_qos()
        chemin_geo = collecter_geo()
        chemin_reference_geo = collecter_reference_geo(chemin_geo)

        fichiers = {
            "ANFR": chemin_anfr,
            "ARCEP QoS": chemin_qos,
            "API Geo": chemin_geo,
            "Reference Geo": chemin_reference_geo
        }

        journal.info("Collecte terminée avec succès.")

        return fichiers

    except Exception:

        journal.exception("Échec de la collecte des données.")

        raise


# 8. Exécution autonome du script

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%d/%m/%Y %H:%M:%S",
        force=True
    )

    collecter()