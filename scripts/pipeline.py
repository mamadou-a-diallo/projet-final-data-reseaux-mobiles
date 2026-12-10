# Pipeline ETL - Phases 1 et 2 : préparation et intégration MySQL

# Import des bibliothèques standard, tierces et des modules locaux du pipeline

import argparse  # Analyse des arguments passés en ligne de commande
from datetime import date, time as heure  # Conversion des dates et heures au format SQL
from decimal import Decimal, ROUND_HALF_UP  # Calculs décimaux exacts et arrondis maîtrisés
import logging  # Suivi des étapes et journalisation des erreurs
from pathlib import Path  # Manipulation portable des chemins de fichiers et dossiers
import re  # Extraction des paramètres de types SQL (longueur, précision, échelle)
import time  # Mesure du temps d'exécution des étapes et du pipeline

import numpy as np  # Contrôle des valeurs numériques finies et des NaN/Inf
import pandas as pd  # Chargement, typage et validation des tables en DataFrame
from sqlalchemy import inspect, text  # Inspection du schéma MySQL et exécution SQL paramétrée

from anfr_preparation import preparer_anfr  # Préparation des données de sites ANFR
from collecte import collecter, fichier_disponible  # Récupération et contrôle des sources
from connexion_mysql import creer_moteur_mysql  # Instanciation du moteur SQLAlchemy MySQL
from geo_preparation import preparer_geo  # Préparation du référentiel communal
from harmonisation_intersources import harmoniser_intersources  # Harmonisation et export intermédiaire
from qos_preparation import preparer_qos  # Préparation des mesures QoS ARCEP


# 1. Configuration des chemins

racine_projet = Path(__file__).resolve().parents[1]
dossier_logs = racine_projet / "logs"
dossier_processed = racine_projet / "data" / "processed"
dossier_sql = racine_projet / "sql"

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
                mode="a",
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


# 4. Structure MySQL attendue selon le MPD

structure_attendue = {
    "geo_communes": {
        "code_insee": "char(5)",
        "nom_commune": "varchar(100)",
        "code_departement": "char(2)",
        "nom_departement": "varchar(50)",
        "code_region": "char(2)",
        "nom_region": "varchar(50)",
        "population": "int unsigned",
        "surface_km2": "decimal(10,4)"
    },
    "anfr_site": {
        "operateur": "varchar(32)",
        "id_support": "int unsigned",
        "techno_frequence": "varchar(20)",
        "date_mise_service": "date",
        "code_departement": "char(2)",
        "code_insee": "char(5)",
        "generation": "char(2)",
        "id_station_anfr": "char(10)",
        "code_postal": "char(5)",
        "statut_operationnel": "varchar(40)",
        "latitude": "double",
        "longitude": "double",
        "statut_coherence_spatiale": "varchar(40)"
    },
    "arcep_qos": {
        "debit_dl": "decimal(13,9)",
        "debit_ul": "decimal(13,9)",
        "date_mesure": "date",
        "heure_mesure": "time",
        "code_insee": "char(5)",
        "code_departement": "char(2)",
        "latitude": "decimal(8,6)",
        "longitude": "decimal(9,6)",
        "mcc": "char(3)",
        "mnc": "char(2)",
        "operateur": "varchar(32)",
        "protocole": "varchar(16)",
        "rsrp": "decimal(5,2)",
        "rsrq": "decimal(5,2)",
        "situation": "varchar(16)",
        "zone": "varchar(20)",
        "statut_coherence_spatiale": "varchar(40)"
    }
}


# Clés primaires attendues

pk_attendues = {
    "geo_communes": ["code_insee"],

    "anfr_site": [
        "id_support", "id_station_anfr", "techno_frequence"
    ],

    "arcep_qos": [
        "operateur", "protocole", "date_mesure",
        "heure_mesure", "latitude", "longitude"
    ]
}


# Colonnes acceptant NULL

null_attendus = {
    "geo_communes": set(),
    "anfr_site": set(),
    "arcep_qos": {
        "debit_dl", "debit_ul", "rsrp", "rsrq", "mcc", "mnc"
    }
}


# Index attendus

index_attendus = {
    "anfr_site": "idx_anfr_code_insee",
    "arcep_qos": "idx_arcep_code_insee"
}


# Contraintes CHECK attendues

check_attendus = {
    "geo_communes": {"chk_geo_surface"},

    "anfr_site": {
        "chk_anfr_" + colonne for colonne in [
            "operateur", "generation", "code_postal",
            "statut_operationnel", "latitude", "longitude",
            "coherence_spatiale"
        ]
    },

    "arcep_qos": {
        "chk_arcep_" + colonne for colonne in [
            "operateur", "protocole", "situation", "zone",
            "latitude", "longitude", "heure",
            "debit_dl", "debit_ul", "rsrp", "rsrq",
            "mcc", "mnc", "coherence_spatiale"
        ]
    }
}


# 5. Validation structurelle des tables MySQL

def verifier_structure_mysql(moteur):
    """Vérifie la conformité de la structure MySQL au MPD."""

    controles = {}

    with moteur.connect() as connexion:

        inspecteur = inspect(connexion)

        # 5.1. Vérification des tables

        tables = inspecteur.get_table_names()

        controles["Présence des trois tables"] = (
            set(tables) == set(structure_attendue)
        )

        if not controles["Présence des trois tables"]:
            raise ValueError(f"Tables non conformes : {tables}")

        for table in structure_attendue:

            journal.info("--- %s ---", table.upper())

            # 5.2. Attributs, types SQL, nullabilité et configuration

            colonnes = connexion.execute(text("""
                SELECT c.COLUMN_NAME, c.COLUMN_TYPE, c.IS_NULLABLE,
                       t.ENGINE, t.TABLE_COLLATION
                FROM INFORMATION_SCHEMA.COLUMNS c
                JOIN INFORMATION_SCHEMA.TABLES t
                    ON c.TABLE_SCHEMA = t.TABLE_SCHEMA
                    AND c.TABLE_NAME = t.TABLE_NAME
                WHERE c.TABLE_SCHEMA = DATABASE()
                AND c.TABLE_NAME = :table
            """), {"table": table}).all()

            types_obtenus = {
                ligne[0]: ligne[1].lower()
                for ligne in colonnes
            }

            null_obtenus = {
                ligne[0] for ligne in colonnes
                if ligne[2] == "YES"
            }

            controles[f"{table} - Attributs et types"] = (
                types_obtenus == structure_attendue[table]
            )

            controles[f"{table} - Nullabilité"] = (
                null_obtenus == null_attendus[table]
            )

            moteur_stockage = colonnes[0][3]
            collation = colonnes[0][4]

            controles[f"{table} - Configuration"] = (
                moteur_stockage == "InnoDB"
                and collation == "utf8mb4_0900_ai_ci"
            )

            journal.info("Nombre d'attributs : %s", len(colonnes))
            journal.info("Moteur de stockage : %s", moteur_stockage)
            journal.info("Collation : %s", collation)

            # 5.3. Clé primaire

            pk = inspecteur.get_pk_constraint(table)

            controles[f"{table} - PK"] = (
                pk["constrained_columns"] == pk_attendues[table]
            )

            # 5.4. Clés étrangères

            fk = inspecteur.get_foreign_keys(table)

            if table == "geo_communes":

                controles[f"{table} - FK"] = len(fk) == 0

            else:

                controles[f"{table} - FK"] = (
                    len(fk) == 1
                    and fk[0]["constrained_columns"] == ["code_insee"]
                    and fk[0]["referred_table"] == "geo_communes"
                    and fk[0]["referred_columns"] == ["code_insee"]
                    and fk[0]["referred_schema"] in (
                        None, moteur.url.database
                    )
                )

                # Règles d'intégrité référentielle

                regles = connexion.execute(text("""
                    SELECT DELETE_RULE, UPDATE_RULE
                    FROM INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS
                    WHERE CONSTRAINT_SCHEMA = DATABASE()
                    AND TABLE_NAME = :table
                """), {"table": table}).all()

                controles[f"{table} - Règles FK"] = (
                    regles == [("RESTRICT", "RESTRICT")]
                )

                # 5.5. Index de jointure

                index = {
                    i["name"]: i["column_names"]
                    for i in inspecteur.get_indexes(table)
                }

                controles[f"{table} - Index"] = (
                    index.get(index_attendus[table]) == ["code_insee"]
                )

            # 5.6. Présence et activation des contraintes CHECK

            contraintes = connexion.execute(text("""
                SELECT CONSTRAINT_NAME, ENFORCED
                FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
                WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = :table
                AND CONSTRAINT_TYPE = 'CHECK'
            """), {"table": table}).all()

            controles[f"{table} - CHECK"] = (
                {c[0] for c in contraintes} == check_attendus[table]
                and all(c[1] == "YES" for c in contraintes)
            )

            journal.info("Clé primaire : %s", pk["constrained_columns"])
            journal.info("Nombre de FK : %s", len(fk))
            journal.info("Nombre de CHECK : %s", len(contraintes))

    # 5.7. Synthèse des contrôles

    journal.info("--- SYNTHÈSE DES CONTRÔLES STRUCTURELS MYSQL ---")

    for controle, resultat in controles.items():

        if resultat:
            journal.info("Contrôle OK : %s", controle)
        else:
            journal.error("Contrôle NON CONFORME : %s", controle)

    journal.info(
        "Contrôles structurels MySQL validés : %s/%s",
        sum(controles.values()),
        len(controles)
    )

    if not all(controles.values()):
        raise ValueError("Structure MySQL non conforme au MPD.")

    journal.info("Validation structurelle MySQL réussie.")


# 6. Création et validation des tables MySQL

def creer_et_verifier_tables_mysql():
    """Crée les tables MySQL et vérifie leur conformité au MPD."""

    journal.info("Début de la création et de la validation des tables MySQL.")

    moteur = creer_moteur_mysql()

    try:

        # Lecture du script SQL

        script_sql = (
            dossier_sql / "creation_tables.sql"
        ).read_text(encoding="utf-8")

        # Création des tables

        with moteur.connect() as connexion:

            for instruction in script_sql.split(";"):

                if instruction.strip():
                    connexion.exec_driver_sql(instruction.strip())

        journal.info("Exécution du script de création des tables réussie.")

        # Validation structurelle

        verifier_structure_mysql(moteur)

    finally:

        moteur.dispose()


# 7. Chargement des données préparées

def charger_donnees_preparees():
    """Charge les trois CSV définitifs avant conversion SQL."""

    df_geo = pd.read_csv(
        dossier_processed / "geo_communes_clean.csv",
        sep=";",
        dtype=str,
        keep_default_na=False,
        na_values=[r"\N"],
        encoding="utf-8"
    )

    df_anfr = pd.read_csv(
        dossier_processed / "anfr_site_clean.csv",
        sep=";",
        dtype=str,
        keep_default_na=False,
        na_values=[r"\N"],
        encoding="utf-8"
    )

    df_arcep = pd.read_csv(
        dossier_processed / "arcep_qos_clean.csv",
        sep=";",
        dtype=str,
        keep_default_na=False,
        na_values=[r"\N"],
        encoding="utf-8"
    )

    journal.info(
        "GEO - Dimensions chargées : %s", df_geo.shape
    )

    journal.info(
        "ANFR - Dimensions chargées : %s", df_anfr.shape
    )

    journal.info(
        "ARCEP - Dimensions chargées : %s", df_arcep.shape
    )

    return df_geo, df_anfr, df_arcep


# 8. Conversion et contrôle qualité pré-injection

# a. Conversion des colonnes selon les types SQL

def convertir_colonne_sql(serie, type_sql):
    """Convertit une colonne conformément au type défini dans le MPD."""

    type_sql = type_sql.lower()
    valeurs = serie.dropna()

    # CHAR et VARCHAR

    if type_sql.startswith(("char(", "varchar(")):

        longueur = int(
            re.search(r"\((\d+)\)", type_sql).group(1)
        )

        valeurs = valeurs.astype(str)

        if type_sql.startswith("char("):

            if not valeurs.str.len().eq(longueur).all():
                raise ValueError("Longueur CHAR non conforme.")

        elif valeurs.str.len().gt(longueur).any():
            raise ValueError("Longueur VARCHAR dépassée.")

    # INT UNSIGNED

    elif type_sql == "int unsigned":

        valeurs = valeurs.astype(str)

        if not valeurs.str.fullmatch(r"0|[1-9][0-9]*").all():
            raise ValueError(
                "Entier non conforme ou zéro initial."
            )

        valeurs = pd.to_numeric(valeurs, errors="raise")

        if not valeurs.between(0, 4294967295).all():
            raise ValueError("Capacité INT UNSIGNED dépassée.")

        valeurs = valeurs.astype("int64")

    # DECIMAL

    elif type_sql.startswith("decimal("):

        precision, echelle = map(
            int, re.findall(r"\d+", type_sql)
        )

        def convertir_decimal(valeur):

            nombre = Decimal(str(valeur))

            if not nombre.is_finite():
                raise ValueError("Valeur décimale non finie.")

            nombre = nombre.quantize(
                Decimal(1).scaleb(-echelle),
                rounding=ROUND_HALF_UP
            )

            if abs(nombre) >= Decimal(10) ** (precision - echelle):
                raise ValueError("Capacité DECIMAL dépassée.")

            return nombre

        valeurs = valeurs.map(convertir_decimal)

    # DOUBLE

    elif type_sql == "double":

        valeurs = pd.to_numeric(valeurs, errors="raise")

        if not np.isfinite(valeurs).all():
            raise ValueError("Valeur DOUBLE non finie.")

        valeurs = valeurs.astype(float)

    # DATE

    elif type_sql == "date":

        valeurs = valeurs.astype(str)

        if not valeurs.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
            raise ValueError("Format DATE non conforme.")

        valeurs = valeurs.map(date.fromisoformat)

        if not valeurs.map(lambda valeur: valeur.year >= 1000).all():
            raise ValueError("Date hors du domaine MySQL.")

    # TIME

    elif type_sql == "time":

        valeurs = valeurs.astype(str)

        if not valeurs.str.fullmatch(r"\d{2}:\d{2}:\d{2}").all():
            raise ValueError("Format TIME non conforme.")

        valeurs = valeurs.map(heure.fromisoformat)

    else:
        raise ValueError(
            f"Type SQL non pris en charge : {type_sql}"
        )

    # Conservation des valeurs manquantes sous forme de None

    resultat = valeurs.astype(object).reindex(serie.index)

    return resultat.where(resultat.notna(), None)


# b. Contrôle ciblé des domaines numériques

def verifier_domaines_sql(df, table):
    """Vérifie les domaines numériques après conversion SQL."""

    def verifier(colonne, condition):

        if not condition.all():
            raise ValueError(
                f"{table}.{colonne} : "
                f"{(~condition).sum()} valeur(s) non conforme(s)."
            )

    def verifier_intervalle(colonne, minimum, maximum):

        verifier(
            colonne,
            df[colonne].dropna().between(minimum, maximum)
        )

    # Table geo_communes

    if table == "geo_communes":

        verifier(
            "surface_km2",
            df["surface_km2"] > 0
        )

    # Coordonnées géographiques ANFR et ARCEP

    if table in ("anfr_site", "arcep_qos"):

        verifier_intervalle("latitude", 41, 52)
        verifier_intervalle("longitude", -6, 10)

    # Indicateurs QoS

    if table == "arcep_qos":

        verifier("debit_dl", df["debit_dl"].dropna() >= 0)
        verifier("debit_ul", df["debit_ul"].dropna() >= 0)

        verifier_intervalle("rsrp", -156, -31)
        verifier_intervalle("rsrq", -43, 20)


# c. Fonction principale de contrôle pré-injection

def controler_pre_injection(df_geo, df_anfr, df_arcep):
    """Convertit et valide les données avant leur injection dans MySQL."""

    donnees = {
        "geo_communes": df_geo,
        "anfr_site": df_anfr,
        "arcep_qos": df_arcep
    }

    donnees_validees = {}

    for table, df in donnees.items():

        # 1. Correspondance des colonnes

        if (
            not df.columns.is_unique
            or set(df.columns) != set(structure_attendue[table])
        ):
            raise ValueError(
                f"{table} : colonnes non conformes."
            )

        # Conversion du marqueur de valeurs manquantes

        df = df.replace({r"\N": None})

        # 2. Conversion et compatibilité des types SQL

        for colonne, type_sql in structure_attendue[table].items():

            try:

                null_avant = df[colonne].isna()

                df[colonne] = convertir_colonne_sql(
                    df[colonne], type_sql
                )

                if (df[colonne].isna() & ~null_avant).any():
                    raise ValueError(
                        "Valeurs NULL générées par la conversion."
                    )

            except Exception as erreur:

                raise ValueError(
                    f"{table}.{colonne} : {erreur}"
                ) from erreur

        # 3. Contrôle de la nullabilité

        for colonne in df.columns:

            if colonne not in null_attendus[table]:

                if df[colonne].isna().any():
                    raise ValueError(
                        f"{table}.{colonne} : valeurs NULL interdites."
                    )

        # 4. Unicité de la clé primaire après conversion

        cle = df[pk_attendues[table]].copy()

        for colonne in cle.columns:

            type_sql = structure_attendue[table][colonne].lower()

            if type_sql.startswith(("char(", "varchar(")):

                cle[colonne] = (
                    cle[colonne]
                    .str.normalize("NFKD")
                    .str.replace(
                        r"[\u0300-\u036f]", "", regex=True
                    )
                    .str.casefold()
                )

                if type_sql.startswith("char("):
                    cle[colonne] = cle[colonne].str.rstrip(" ")

        if cle.isna().any().any():
            raise ValueError(
                f"{table} : clé primaire contenant des NULL."
            )

        if cle.duplicated().any():
            raise ValueError(
                f"{table} : doublons de clé primaire après conversion."
            )

        donnees_validees[table] = df

    # 5. Contrôle de l'intégrité référentielle

    codes_communes = set(
        donnees_validees["geo_communes"]["code_insee"]
    )

    for table in ("anfr_site", "arcep_qos"):

        codes_absents = (
            set(donnees_validees[table]["code_insee"])
            - codes_communes
        )

        if codes_absents:
            raise ValueError(
                f"{table} : {len(codes_absents)} code(s) INSEE "
                "absent(s) du référentiel communal."
            )

    # 6. Contrôle ciblé des domaines de validité

    for table, df in donnees_validees.items():

        verifier_domaines_sql(df, table)

    # Journalisation des résultats

    journal.info("1. Correspondance des colonnes : Conforme")
    journal.info("2. Compatibilité des types SQL : Conforme")
    journal.info("3. Nullabilité : Conforme")
    journal.info("4. Unicité des clés primaires : Conforme")
    journal.info("5. Intégrité référentielle : Conforme")
    journal.info("6. Domaines numériques : Conforme")

    for table, df in donnees_validees.items():

        journal.info(
            "%s : %d lignes, %d colonnes",
            table,
            df.shape[0],
            df.shape[1]
        )

    journal.info(
        "Bilan pré-injection : 6/6 catégories de contrôles validées."
    )

    journal.info(
        "Nombre total de lignes validées : %d",
        sum(len(df) for df in donnees_validees.values())
    )

    return donnees_validees


# 9. Injection automatisée des données dans MySQL

def injecter_donnees_mysql(connexion, donnees_validees, taille_lot=5000):
    """Injecte les données validées dans les tables MySQL."""

    ordre_injection = [
        "geo_communes",
        "anfr_site",
        "arcep_qos"
    ]

    # Vérification avant suppression des anciennes données

    for table in ordre_injection:

        if donnees_validees[table].empty:
            raise ValueError(f"{table} : aucune donnée à injecter.")

    # Suppression des anciennes données : enfants avant parent

    journal.info("Suppression des anciennes données MySQL.")

    for table in reversed(ordre_injection):

        resultat = connexion.execute(
            text(f"DELETE FROM `{table}`")
        )

        journal.info(
            "%s : %d anciennes lignes supprimées.",
            table,
            resultat.rowcount
        )

    # Injection des nouvelles données : parent avant enfants

    for table in ordre_injection:

        df = donnees_validees[table]

        colonnes = list(structure_attendue[table])

        noms_colonnes = ", ".join(
            f"`{colonne}`" for colonne in colonnes
        )

        parametres = ", ".join(
            f":{colonne}" for colonne in colonnes
        )

        requete = text(
            f"INSERT INTO `{table}` ({noms_colonnes}) "
            f"VALUES ({parametres})"
        )

        journal.info(
            "%s - Début de l'injection : %d lignes.",
            table,
            len(df)
        )

        # Injection par lots

        for debut_lot in range(0, len(df), taille_lot):

            lot = df.iloc[
                debut_lot:debut_lot + taille_lot
            ][colonnes].to_dict(orient="records")

            connexion.execute(requete, lot)

        journal.info(
            "%s : %d lignes insérées dans la transaction.",
            table,
            len(df)
        )


# 10. Contrôle de conformité post-injection

def verifier_post_injection(connexion, donnees_validees):
    """Vérifie la conformité des données injectées avant le COMMIT."""

    total_controles = 0

    for table, df in donnees_validees.items():

        # 1. Contrôle du nombre de lignes

        expressions = {
            "nb_lignes": "COUNT(*)"
        }

        valeurs_attendues = {
            "nb_lignes": len(df)
        }

        # 2. Contrôle des valeurs NULL autorisées

        for colonne in sorted(null_attendus[table]):

            expressions[f"null_{colonne}"] = (
                f"COUNT(*) - COUNT(`{colonne}`)"
            )

            valeurs_attendues[f"null_{colonne}"] = (
                int(df[colonne].isna().sum())
            )

        # 3. Contrôle de fidélité des données

        if table == "geo_communes":

            expressions["population_totale"] = "SUM(population)"
            expressions["surface_totale"] = "SUM(surface_km2)"

            valeurs_attendues["population_totale"] = sum(
                df["population"]
            )

            valeurs_attendues["surface_totale"] = sum(
                df["surface_km2"], Decimal("0")
            )

        elif table == "anfr_site":

            expressions["nb_supports"] = (
                "COUNT(DISTINCT id_support)"
            )

            valeurs_attendues["nb_supports"] = (
                df["id_support"].nunique()
            )

        elif table == "arcep_qos":

            for colonne in ["debit_dl", "debit_ul", "rsrp", "rsrq"]:

                expressions[f"somme_{colonne}"] = (
                    f"COALESCE(SUM(`{colonne}`), 0)"
                )

                valeurs_attendues[f"somme_{colonne}"] = sum(
                    df[colonne].dropna(), Decimal("0")
                )

        # Une requête SQL par table

        selection = ", ".join(
            f"{expression} AS `{alias}`"
            for alias, expression in expressions.items()
        )

        resultat = connexion.execute(
            text(f"SELECT {selection} FROM `{table}`")
        ).mappings().one()

        # Comparaison des résultats Python et MySQL

        for controle, valeur_attendue in valeurs_attendues.items():

            valeur_obtenue = resultat[controle]

            if valeur_obtenue != valeur_attendue:

                raise ValueError(
                    f"{table} - {controle} : "
                    f"attendu={valeur_attendue}, "
                    f"obtenu={valeur_obtenue}"
                )

        total_controles += len(valeurs_attendues)

        journal.info(
            "%s : %d/%d contrôles post-injection conformes.",
            table,
            len(valeurs_attendues),
            len(valeurs_attendues)
        )

    journal.info(
        "Contrôles post-injection validés : %d/%d.",
        total_controles,
        total_controles
    )


# 11. Fonction principale du pipeline

def executer_pipeline(local_uniquement=False):
    """Orchestre la collecte, la préparation, les exports et l’intégration MySQL."""

    # Initialisation du chronomètre

    debut = time.perf_counter()

    journal.info("=" * 60)
    journal.info("DÉBUT DU PIPELINE ETL - PHASES 1 ET 2")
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

        journal.info("PIPELINE ETL - PHASE 1 VALIDÉE")
        journal.info("Les quatre fichiers définitifs sont générés et validés.")

        # Étape 6 : Création et validation des tables MySQL

        journal.info("ÉTAPE 6 - Création et validation des tables MySQL")

        creer_et_verifier_tables_mysql()

        # Étape 7 : Contrôle qualité pré-injection

        journal.info("ÉTAPE 7 - Contrôle qualité pré-injection MySQL")

        df_geo, df_anfr, df_arcep = charger_donnees_preparees()

        donnees_validees = controler_pre_injection(
            df_geo,
            df_anfr,
            df_arcep
        )

        journal.info("Les données sont prêtes pour l'injection MySQL.")

        # Étapes 8 et 9 : Injection et contrôles dans une transaction unique

        moteur = creer_moteur_mysql()

        try:

            with moteur.begin() as connexion:

                # Étape 8 : Injection automatisée des données

                journal.info("ÉTAPE 8 - Injection automatisée MySQL")

                injecter_donnees_mysql(
                    connexion,
                    donnees_validees
                )

                # Étape 9 : Contrôle de conformité post-injection

                journal.info("ÉTAPE 9 - Contrôle de conformité post-injection")

                verifier_post_injection(
                    connexion,
                    donnees_validees
                )

            # Le COMMIT intervient automatiquement si aucune exception ne survient

            journal.info("Transaction MySQL validée : COMMIT.")

        finally:

            moteur.dispose()

        journal.info("=" * 60)
        journal.info("PIPELINE ETL - ÉTAPES 1 À 9 VALIDÉES")
        journal.info("PIPELINE ETL - PHASE 2 VALIDÉE")

    except Exception:

        journal.exception("Échec du pipeline ETL.")
        raise

    finally:

        # Calcul et journalisation de la durée totale d'exécution

        duree = time.perf_counter() - debut
        minutes, secondes = divmod(duree, 60)

        journal.info(
            "Durée totale d'exécution du pipeline : %d min %.2f s",
            minutes,
            secondes
        )

        journal.info("=" * 60)


# 12. Exécution du pipeline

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