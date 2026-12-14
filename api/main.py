# API REST d'exploitation des données territoriales radiomobiles

# Accès à la clé API chargée depuis le fichier .env
import os

# Comparaison sécurisée des clés API
import secrets

# Gestion de l'initialisation et de l'arrêt de l'API
from contextlib import asynccontextmanager

# Restriction des valeurs autorisées pour les filtres
from typing import Literal

# Création des routes, validation des paramètres et gestion des erreurs HTTP
from fastapi import Depends, FastAPI, HTTPException, Query, Path, Security

# Authentification par clé API dans l'en-tête HTTP
from fastapi.security import APIKeyHeader

# Compression des réponses HTTP volumineuses
from fastapi.middleware.gzip import GZipMiddleware

# Réutilisation du moteur SQLAlchemy validé
from base import moteur

# Réutilisation des fonctions de chargement et de filtrage du cache
from cache import charger_cache, filtrer_kpi, cache_kpi


# 1. Authentification par clé API

# Définition de l'en-tête HTTP utilisé pour transmettre la clé API
# auto_error=False permet de personnaliser la réponse en cas de clé absente
cle_api = APIKeyHeader(name="X-API-Key", auto_error=False)


def verifier_cle(cle: str | None = Security(cle_api)):
    """Refuse les requêtes dont la clé API est absente ou incorrecte."""

    # Récupération de la clé API attendue depuis les variables d'environnement
    attendue = os.getenv("API_CLE", "")

    # Comparaison sécurisée des clés après conversion en octets
    if not cle or not attendue or not secrets.compare_digest(
        cle.encode("utf-8"), attendue.encode("utf-8")
    ):
        raise HTTPException(
            status_code=401,
            detail="Clé API absente ou incorrecte."
        )


# 2. Gestion du cycle de vie de l'API

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Charge le cache au démarrage et libère les ressources à l'arrêt."""

    try:

        # Vérification de la disponibilité de la clé API
        if not os.getenv("API_CLE"):
            raise RuntimeError("La variable API_CLE est absente ou vide.")

        # Chargement unique des trois vues SQL en mémoire RAM
        charger_cache()

        # Mise à disposition de l'API après le chargement du cache
        yield

    finally:

        # Libération du cache mémoire à l'arrêt de l'API
        cache_kpi.clear()

        # Fermeture des connexions du pool SQLAlchemy
        moteur.dispose()


# 3. Configuration de l'application FastAPI

# Initialisation de l'API avec authentification et gestion du cycle de vie
app = FastAPI(
    title="API - Réseaux mobiles France métropolitaine",
    description=(
        "Consultation sécurisée des KPI territoriaux, "
        "de leurs catégories, des indicateurs de contextualisation radio "
        "et de la localisation des supports radiomobiles."
    ),
    version="1.0",
    dependencies=[Depends(verifier_cle)],
    lifespan=lifespan
)

# Compression des réponses HTTP lorsque le client accepte GZip
app.add_middleware(
    GZipMiddleware,
    minimum_size=1000,  # Seuil minimal de compression en octets
    compresslevel=5     # Compromis entre compression et temps de traitement
)


# 4. Définition des valeurs autorisées pour les filtres

# Catégories des KPI de contexte validées lors de l'EDA
CategorieContexte = Literal[
    "Faible",
    "Modéré",
    "Élevé",
    "Très élevé",
    "Données indisponibles"
]

# Catégories des KPI QoS validées lors de l'EDA
CategorieQoS = Literal[
    "Très faible",
    "Faible",
    "Modéré",
    "Élevé",
    "Données indisponibles",
    "Effectif insuffisant"
]

# Statuts des indicateurs de contextualisation radio
StatutRadio = Literal[
    "Données indisponibles",
    "Effectif insuffisant",
    "Effectif suffisant"
]


# 5. Définition des filtres communs aux KPI territoriaux

def filtres_territoriaux(

    # Filtre départemental facultatif avec validation du format
    code_departement: str | None = Query(
        None,
        pattern=r"^([0-9]{2}|2[AB])$",
        description="Code du département"
    ),

    # Filtres facultatifs sur les catégories des KPI de contexte
    categorie_densite_population: CategorieContexte | None = None,
    categorie_habitants_par_site: CategorieContexte | None = None,

    # Filtres facultatifs sur les catégories des débits DL et UL
    categorie_debit_dl_median: CategorieQoS | None = None,
    categorie_debit_ul_median: CategorieQoS | None = None,

    # Filtres facultatifs sur les statuts des indicateurs radio spécifiques
    statut_rsrp_dl: StatutRadio | None = None,
    statut_rsrq_dl: StatutRadio | None = None,
    statut_rsrp_ul: StatutRadio | None = None,
    statut_rsrq_ul: StatutRadio | None = None
):
    """Regroupe les filtres facultatifs utilisés par les routes territoriales."""

    # Correspondance entre les paramètres HTTP et les colonnes des vues SQL
    return {
        "code_departement": code_departement,
        "categorie_densite_population": categorie_densite_population,
        "categorie_habitants_par_site": categorie_habitants_par_site,
        "categorie_debit_dl_median": categorie_debit_dl_median,
        "categorie_debit_ul_median": categorie_debit_ul_median,
        "statut_rsrp_dl": statut_rsrp_dl,
        "statut_rsrq_dl": statut_rsrq_dl,
        "statut_rsrp_ul": statut_rsrp_ul,
        "statut_rsrq_ul": statut_rsrq_ul
    }


# 6. Routes d'accueil et de vérification de l'API

@app.get(
    "/",
    tags=["Accueil"],
    summary="Vérifier que l'API répond"
)
def accueil():
    """Présente l'API et indique l'accès à sa documentation."""

    return {
        "message": "API Réseaux mobiles France métropolitaine",
        "documentation": "/docs"
    }


@app.get(
    "/health",
    tags=["Santé"],
    summary="Vérifier l'état de l'API"
)
def health():
    """Vérifie la disponibilité de l'API et des données en cache."""

    # Vérification de la présence et de la non-vacuité des trois jeux de données
    # Aucune interrogation de MySQL n'est effectuée lors de ce contrôle
    if not all(
        cache_kpi.get(territoire)
        for territoire in ("communes", "departements", "sites")
    ):
        raise HTTPException(
            status_code=503,
            detail="Cache territorial indisponible ou incomplet."
        )

    # Retour de l'état de l'API et des volumes disponibles en mémoire
    return {
        "api": "OK",
        "cache": "OK",
        "nb_communes": len(cache_kpi["communes"]),
        "nb_departements": len(cache_kpi["departements"]),
        "nb_sites": len(cache_kpi["sites"])
    }


# 7. Routes départementales

@app.get(
    "/departements",
    tags=["Départements"],
    summary="Consulter les KPI départementaux"
)
def departements(filtres: dict = Depends(filtres_territoriaux)):
    """Retourne les KPI départementaux avec ou sans filtres."""

    # Application des filtres aux données déjà disponibles en mémoire
    return filtrer_kpi("departements", **filtres)


@app.get(
    "/departements/{code}",
    tags=["Départements"],
    summary="Consulter un département"
)
def un_departement(

    # Paramètre obligatoire de type chaîne pour conserver les zéros initiaux
    code: str = Path(
        ...,  # Indique que le paramètre est obligatoire

        # Validation du format : deux chiffres ou 2A/2B pour la Corse
        pattern=r"^([0-9]{2}|2[AB])$",

        # Description affichée dans la documentation Swagger
        description="Code du département"
    )
):
    """Retourne les KPI d'un département identifié par son code."""

    # Recherche du département dans le cache
    resultat = filtrer_kpi(
        "departements",
        code_departement=code
    )

    # Retour d'une erreur HTTP 404 si le département est inexistant
    if not resultat:
        raise HTTPException(
            status_code=404,
            detail=f"Département {code} inconnu."
        )

    # Retour de l'enregistrement unique du département
    return resultat[0]


# 8. Routes communales

@app.get(
    "/communes",
    tags=["Communes"],
    summary="Consulter les KPI communaux"
)
def communes(filtres: dict = Depends(filtres_territoriaux)):
    """Retourne les KPI communaux avec ou sans filtres."""

    # Application des filtres aux données déjà disponibles en mémoire
    return filtrer_kpi("communes", **filtres)


@app.get(
    "/communes/{code}",
    tags=["Communes"],
    summary="Consulter une commune"
)
def une_commune(

    # Paramètre obligatoire de type chaîne pour conserver les zéros initiaux
    code: str = Path(
        ...,  # Indique que le paramètre est obligatoire

        # Validation du format : cinq chiffres ou code INSEE corse
        # Exemple : 13055 pour Marseille ou 2A004 pour Ajaccio
        pattern=r"^([0-9]{5}|2[AB][0-9]{3})$",

        # Description affichée dans la documentation Swagger
        description="Code INSEE de la commune"
    )
):
    """Retourne les KPI d'une commune identifiée par son code INSEE."""

    # Recherche de la commune dans le cache
    resultat = filtrer_kpi(
        "communes",
        code_insee=code
    )

    # Retour d'une erreur HTTP 404 si la commune est inexistante
    if not resultat:
        raise HTTPException(
            status_code=404,
            detail=f"Commune {code} inconnue."
        )

    # Retour de l'enregistrement unique de la commune
    return resultat[0]


# 9. Route des supports radiomobiles

@app.get(
    "/sites",
    tags=["Supports radiomobiles"],
    summary="Consulter la localisation des supports radiomobiles"
)
def sites(

    # Filtre départemental facultatif avec validation du format
    code_departement: str | None = Query(
        None,
        pattern=r"^([0-9]{2}|2[AB])$",
        description="Code du département"
    ),

    # Filtre communal facultatif avec validation du format INSEE
    code_insee: str | None = Query(
        None,
        pattern=r"^([0-9]{5}|2[AB][0-9]{3})$",
        description="Code INSEE de la commune"
    )
):
    """Retourne les supports physiques distincts avec ou sans filtres."""

    # Réutilisation de la fonction de filtrage validée
    # Les deux filtres peuvent être utilisés séparément ou simultanément
    return filtrer_kpi(
        "sites",
        code_departement=code_departement,
        code_insee=code_insee
    )