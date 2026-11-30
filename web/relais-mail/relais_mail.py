#!/usr/bin/env python3
"""Relais des alarmes du musée : MQTT -> mail au conservateur, via l'API d'envoi de Brevo.

La Raspberry Pi n'a pas accès à internet (portail de l'école), mais ce PC oui ; l'envoi
direct en SMTP est bloqué par le pare-feu de l'école, alors on passe par l'API HTTPS de Brevo.
Node-RED publie chaque alarme sur le broker Mosquitto de ce PC (topic Foltzer-Londos/Mail) ;
ce script la récupère et demande à Brevo d'envoyer le mail.

Configuration (à ne pas mettre dans le code) : ~/.config/mona-lisa/brevo.json
    {
      "cle_api": "xkeysib-...",
      "expediteur": "adresse vérifiée dans Brevo",
      "destinataire": "adresse du conservateur"
    }

Usage :
    python3 relais_mail.py               # relais réel
    python3 relais_mail.py --simulation  # affiche ce qui serait envoyé, sans appeler Brevo
"""
import html
import json
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BROKER = "localhost"
TOPIC = "Foltzer-Londos/Mail"
ID_CLIENT = "relais-mail-mona-lisa"
CONFIG = Path.home() / ".config" / "mona-lisa" / "brevo.json"
URL_BREVO = "https://api.brevo.com/v3/smtp/email"
NOM_EXPEDITEUR = "Musée - Alarme"
ESSAIS = 3                # tentatives d'envoi avant d'abandonner une alerte
PAUSE_ESSAI_S = 10


def journal(texte):
    print(time.strftime("%d/%m/%Y %H:%M:%S"), texte, flush=True)


def charger_config():
    try:
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"Fichier de configuration absent : {CONFIG}")
    except json.JSONDecodeError as e:
        sys.exit(f"Configuration illisible ({CONFIG}) : {e}")
    manquants = [c for c in ("cle_api", "expediteur", "destinataire") if not config.get(c)]
    if manquants:
        sys.exit(f"Champs manquants dans {CONFIG} : {', '.join(manquants)}")
    return config


def envoyer_brevo(config, sujet, texte):
    """Envoie le mail par l'API transactionnelle de Brevo ; renvoie l'identifiant du message."""
    envoye_le = time.strftime("%d/%m/%Y %H:%M:%S")
    corps = {
        "sender": {"name": NOM_EXPEDITEUR, "email": config["expediteur"]},
        "to": [{"email": config["destinataire"], "name": "Conservateur"}],
        "subject": sujet,
        "textContent": f"{texte}\n\nEnvoyé le {envoye_le}",
        "htmlContent": f"<p><strong>{html.escape(texte)}</strong></p><p>Envoyé le {envoye_le}</p>",
    }
    requete = urllib.request.Request(
        URL_BREVO,
        data=json.dumps(corps).encode("utf-8"),
        headers={"api-key": config["cle_api"], "Content-Type": "application/json", "Accept": "application/json"},
    )
    with urllib.request.urlopen(requete, timeout=15) as reponse:
        return json.loads(reponse.read() or b"{}").get("messageId", "?")


def traiter(ligne, config, simulation):
    try:
        alerte = json.loads(ligne)
        sujet, texte = alerte["sujet"], alerte["texte"]
    except (json.JSONDecodeError, KeyError, TypeError):
        journal(f"Message ignoré (format attendu : {{\"sujet\": ..., \"texte\": ...}}) : {ligne!r}")
        return

    if simulation:
        journal(f"[simulation] mail : « {sujet} » / {texte}")
        return

    for essai in range(1, ESSAIS + 1):
        try:
            identifiant = envoyer_brevo(config, sujet, texte)
            journal(f"Mail envoyé via Brevo ({identifiant}) : {sujet}")
            return
        except urllib.error.HTTPError as e:
            # Brevo explique le refus dans le corps de la réponse (clé invalide, expéditeur non vérifié...)
            detail = e.read().decode("utf-8", "replace")
            journal(f"Brevo refuse l'envoi (HTTP {e.code}) : {detail}")
            if 400 <= e.code < 500 and e.code != 429:
                break          # erreur de configuration : inutile de réessayer
        except (urllib.error.URLError, OSError) as e:
            journal(f"Échec de l'envoi (essai {essai}/{ESSAIS}) : {e}")
        if essai < ESSAIS:
            time.sleep(PAUSE_ESSAI_S)
    journal(f"Alerte NON envoyée : {sujet}")


def main():
    simulation = "--simulation" in sys.argv
    config = None if simulation else charger_config()

    # QoS 1 et session persistante (-c avec un identifiant fixe) : si ce script est arrêté,
    # le broker garde les alertes publiées entre-temps et les lui remet à son redémarrage.
    commande = ["mosquitto_sub", "-h", BROKER, "-t", TOPIC, "-q", "1", "-c", "-i", ID_CLIENT]
    journal(f"Relais démarré : écoute de {TOPIC} sur {BROKER}" + (" (simulation)" if simulation else ""))
    while True:
        abonnement = subprocess.Popen(commande, stdout=subprocess.PIPE, text=True)
        try:
            for ligne in abonnement.stdout:
                ligne = ligne.strip()
                if ligne:
                    traiter(ligne, config, simulation)
        finally:
            # Sans ça, mosquitto_sub resterait connecté après l'arrêt du script
            # et « avalerait » les alertes à sa place.
            abonnement.terminate()
            abonnement.wait()
        journal("Connexion au broker perdue, nouvel essai dans 5 s")
        time.sleep(5)


def arret_demande(signum, frame):
    raise KeyboardInterrupt   # SIGTERM (arrêt par systemd) traité comme un Ctrl+C


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, arret_demande)
    try:
        main()
    except KeyboardInterrupt:
        journal("Relais arrêté")
