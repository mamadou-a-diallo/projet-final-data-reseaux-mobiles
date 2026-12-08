# Pipeline ETL - Phase 1 : collecte et préparation des données

import logging
import argparse
import time
from pathlib import Path

from collecte import collecter, fichier_disponible
from anfr_preparation import preparer_anfr
from qos_preparation import preparer_qos
from geo_preparation import preparer_geo
from harmonisation_intersources import harmoniser_intersources


# 1. Configuration des chemins

racine_projet = Path(__file__).resolve().parents[1]
dossier_logs = racine_projet / "logs"
dossier_processed = racine_projet / "data" / "processed"

journal = logging.getLogger(__name__)


# 2. Configuration centralisée de la journalisation

def configurer_journal():
    """Configure les logs dans le terminal et dans un fichier."""

    dossier_logs.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%d/%m/%Y %H:%M:%S",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                dossier_logs / "pipeline.log",
                encoding="utf-8"
            )
        ],
        force=True
    )


# 3. Vérification des fichiers locaux avant le test d'intégration

def verifier_sources_locales():
    """Garantit la disponibilité des sources avant le test local."""

    fichiers_attendus = [
        racine_projet / "data/raw/fichier_site.csv",
        racine_projet / "data/raw/arcep_qos.csv",
        racine_projet / "data/raw/communes_geo_population.geojson",
        racine_projet / "data/reference/correspondances_communes_api_geo.json"
    ]

    for fichier in fichiers_attendus:

        if not fichier_disponible(fichier):
            raise FileNotFoundError(f"Fichier absent ou vide : {fichier}")

        journal.info("Source locale disponible : %s", fichier.name)


# 4. Fonction principale du pipeline

def executer_pipeline(local_uniquement=False):
    """Orchestre la collecte, la préparation, l'harmonisation et la validation des exports."""

    # Initialisation du chronomètre
    debut = time.perf_counter()

    journal.info("=" * 60)
    journal.info("DÉBUT DU PIPELINE ETL - PHASE 1")
    journal.info("=" * 60)

    try:

        # Étape 1 : Collecte des données

        journal.info("ÉTAPE 1 - Collecte des données")

        if local_uniquement:
            verifier_sources_locales()

        fichiers = collecter()

        # Étape 2 : Préparation ANFR

        journal.info("ÉTAPE 2 - Préparation ANFR")

        df_anfr_site_clean = preparer_anfr(fichiers["ANFR"])

        # Étape 3 : Préparation ARCEP QoS

        journal.info("ÉTAPE 3 - Préparation ARCEP QoS")

        df_arcep_qos_clean = preparer_qos(fichiers["ARCEP QoS"])

        # Étape 4 : Préparation API Geo

        journal.info("ÉTAPE 4 - Préparation API Geo")

        gdf_contours_geo_clean = preparer_geo(fichiers["API Geo"])

        # Étape 5 : Harmonisation, contrôles qualité, exports et validation

        journal.info("ÉTAPE 5 - Harmonisation intersources")

        harmoniser_intersources(
            df_anfr_site_clean,
            df_arcep_qos_clean,
            gdf_contours_geo_clean,
            chemin_reference=fichiers["Reference Geo"],
            dossier_export=dossier_processed
        )

        journal.info("=" * 60)
        journal.info("PIPELINE ETL - PHASE 1 VALIDÉE")
        journal.info("Les quatre fichiers définitifs sont générés et validés.")

    except Exception:

        journal.exception("Échec du pipeline ETL.")
        raise

    finally:

        # Calcul et journalisation de la durée totale d'exécution

        duree = time.perf_counter() - debut
        minutes, secondes = divmod(duree, 60)

        journal.info(
            "Durée totale d'exécution du pipeline : %d min %.2f s",
            minutes, secondes
        )

        journal.info("=" * 60)


# 5. Exécution du pipeline

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Pipeline ETL des données radiomobiles"
    )

    parser.add_argument(
        "--local",
        action="store_true",
        help="Exécuter le pipeline uniquement avec les sources locales."
    )

    args = parser.parse_args()

    configurer_journal()

    executer_pipeline(local_uniquement=args.local)