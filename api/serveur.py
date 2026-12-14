# Démarrage et arrêt du serveur FastAPI depuis le notebook

# Gestion du processus serveur et de son identifiant
import os

# Envoi du signal d'arrêt au processus serveur
import signal

# Vérification de la disponibilité du port réseau
import socket

# Lancement d'Uvicorn dans un processus indépendant
import subprocess

# Utilisation du même environnement Python que le notebook
import sys

# Gestion des délais d'attente et mesure du temps de démarrage
import time

# Manipulation des chemins et des fichiers
from pathlib import Path

# Vérification de la disponibilité de l'API par requête HTTP
import requests


# 1. Configuration des chemins et du serveur

# Identification du dossier contenant les fichiers de l'API
DOSSIER_API = Path(__file__).resolve().parent

# Fichier contenant l'identifiant du processus serveur (PID)
FICHIER_PID = DOSSIER_API / ".serveur.pid"

# Réutilisation du dossier de journalisation du projet
DOSSIER_LOGS = DOSSIER_API.parent / "logs"
DOSSIER_LOGS.mkdir(parents=True, exist_ok=True)

# Fichier de journalisation des événements du serveur
JOURNAL = DOSSIER_LOGS / "api.log"

# Configuration du port et de l'adresse locale de l'API
PORT = 8000
ADRESSE = f"http://127.0.0.1:{PORT}"

# Délai maximal de démarrage incluant le chargement du cache
TIMEOUT_DEMARRAGE = 240


# 2. Vérification de la disponibilité du port

def _port_occupe():
    """Vérifie si le port de l'API est déjà utilisé."""

    # Tentative de connexion au port local
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PORT)) == 0


# 3. Arrêt du serveur

def arreter(silencieux=False):
    """Arrête l'API lancée depuis ce dossier."""

    # Vérification de la présence du fichier PID
    if not FICHIER_PID.exists():

        if not silencieux:
            print("Aucune API lancée depuis ce dossier.")

        return

    # Arrêt du processus serveur à partir de son identifiant
    try:
        os.kill(
            int(FICHIER_PID.read_text()),
            signal.SIGTERM
        )

    except (OSError, ValueError):
        pass

    # Suppression du fichier PID
    FICHIER_PID.unlink(missing_ok=True)

    # Attente de la libération du port
    for _ in range(50):

        if not _port_occupe():
            break

        time.sleep(0.1)

    # Vérification de la libération effective du port
    if _port_occupe():
        raise RuntimeError(f"Le port {PORT} est toujours occupé.")

    if not silencieux:
        print("API arrêtée.")


# 4. Démarrage du serveur

def demarrer(module="main"):
    """Démarre Uvicorn et attend la disponibilité de l'API."""

    # Arrêt préalable de l'ancienne instance de l'API
    arreter(silencieux=True)

    # Vérification de la disponibilité du port
    if _port_occupe():
        raise RuntimeError(
            f"Le port {PORT} est déjà utilisé par un autre programme."
        )

    # Mesure du temps de démarrage
    debut = time.monotonic()

    # Lancement d'Uvicorn dans un processus indépendant du notebook
    # Redirection des messages du serveur vers le fichier de logs
    with open(JOURNAL, "w", encoding="utf-8") as journal:

        programme = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                f"{module}:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(PORT)
            ],
            cwd=DOSSIER_API,
            stdout=journal,
            stderr=subprocess.STDOUT
        )

    # Enregistrement de l'identifiant du processus serveur
    FICHIER_PID.write_text(str(programme.pid))

    # Attente de la disponibilité de l'API après chargement du cache
    while time.monotonic() - debut < TIMEOUT_DEMARRAGE:

        # Vérification que le processus serveur est toujours actif
        if programme.poll() is not None:
            break

        try:

            # Vérification de la disponibilité de la documentation OpenAPI
            reponse = requests.get(
                ADRESSE + "/openapi.json",
                timeout=0.5
            )

            # Confirmation du démarrage effectif de l'API
            if reponse.status_code == 200:

                duree = time.monotonic() - debut

                print(f"API démarrée : {ADRESSE}")
                print(f"Documentation : {ADRESSE}/docs")
                print(f"Temps de démarrage : {duree:.2f} s")

                return

        # Poursuite de l'attente tant que l'API n'est pas disponible
        except (requests.ConnectionError, requests.Timeout):
            pass

        time.sleep(0.2)

    # Arrêt du processus en cas d'échec du démarrage
    arreter(silencieux=True)

    # Récupération des dernières lignes du journal pour le diagnostic
    fin = JOURNAL.read_text(
        encoding="utf-8",
        errors="replace"
    ).splitlines()[-12:]

    raise RuntimeError(
        "L'API n'a pas démarré.\n"
        "Dernières lignes du journal api.log :\n"
        + "\n".join(fin)
    )