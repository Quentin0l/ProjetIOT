# Site web, broker et base de données (PC)

Tout ce qui tourne sur le PC : le broker Mosquitto, la base MongoDB, le site web et le relais qui envoie les mails d'alerte.

| Dossier | Contenu |
|---|---|
| [`site/`](site/) | le site : `index.html`, la bibliothèque MQTT `mqttws31.js` et les images des alertes |
| [`jqplot_librairies/`](jqplot_librairies/) | jQuery et jqPlot, pour les graphiques |
| [`serveur/`](serveur/) | configuration de Mosquitto et de MongoDB, script de création de la base |
| [`relais-mail/`](relais-mail/) | relais MQTT → mail (API Brevo) |

## 1. Mosquitto

```bash
sudo apt install mosquitto mosquitto-clients
```
```bash
sudo cp serveur/mosquitto.conf /etc/mosquitto/conf.d/projet.conf && sudo systemctl restart mosquitto
```
Le port 1883 sert à Node-RED, le port 8000 (WebSocket) au site.

## 2. MongoDB 8.2 (Ubuntu 24.04)

On utilise la version **8.2**. La 8.0 refuse de démarrer sur les noyaux Linux 6.19 et plus récents : son contrôle de version ne tient pas compte du niveau de correctif des noyaux Ubuntu (bug MongoDB SERVER-136848). La 7.0 n'existe pas pour Ubuntu 24.04. Le dépôt 8.2 est signé avec la clé 8.0.

```bash
curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | sudo gpg -o /usr/share/keyrings/mongodb-server-8.0.gpg --dearmor
```
```bash
echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/ubuntu noble/mongodb-org/8.2 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-8.2.list
```
```bash
sudo apt-get update && sudo apt-get install -y mongodb-org && sudo systemctl enable --now mongod
```

Ensuite :
1. **Créer les comptes et les collections** : lancer `mongosh`, puis `load("serveur/mongo-init.js")`. Les mots de passe sont demandés au clavier.
2. **Ouvrir MongoDB au réseau et activer l'authentification**, comme dans [`serveur/mongod.conf`](serveur/mongod.conf), puis `sudo systemctl restart mongod`.
3. **Si le pare-feu est actif**, n'autoriser que la Raspberry Pi :
   ```bash
   sudo ufw allow from IP_DE_LA_PI to any port 27017 proto tcp
   ```

Pour vérifier que les mesures arrivent :
```bash
mongosh "mongodb://nodered@localhost:27017/iot" --eval "db.mesures.find().sort({date:-1}).limit(6)"
```

## 3. Le site

Ouvrir `site/index.html` dans Firefox **sur le PC qui fait tourner Mosquitto** : la page se connecte à `localhost:8000`. Pour l'ouvrir depuis une autre machine, mettre le nom ou l'IP du PC dans la variable `BROKER_HOTE`, en haut du script. Cliquer une fois dans la page autorise la sirène sonore.

Ce que fait la page :
- température et humidité en temps réel (graphiques des 20 dernières secondes) ;
- affichage d'une journée (moyennes par tranche de 10 minutes) ;
- alertes : pop-up avec une image par cause, bandeau, halo rouge, titre d'onglet qui clignote et sirène sonore ;
- espace conservateur : seuils réglables et réarmement, protégés par un code vérifié par Node-RED ;
- historique filtrable (dates, type, cause) ;
- santé du système (broker, liaison Bluetooth, flux de mesures, alarme, seuils), activité récente, thème clair ou sombre.

## 4. Le relais mail

Node-RED publie chaque alarme sur `Foltzer-Londos/Mail` ; [`relais-mail/relais_mail.py`](relais-mail/relais_mail.py) envoie le mail par l'API HTTPS de [Brevo](https://www.brevo.com) (300 mails gratuits par jour). Pourquoi un relais sur le PC :
- la Raspberry Pi n'a pas accès à internet (portail de l'école) ;
- le pare-feu de l'école bloque l'envoi de mail en SMTP (ports 465 et 587), même depuis le PC ;
- le HTTPS (port 443) passe.

Mise en place :
1. Créer un compte Brevo, vérifier l'adresse d'expéditeur et générer une clé API.
2. Copier `relais-mail/brevo.example.json` vers `~/.config/mona-lisa/brevo.json`, le remplir, puis `chmod 600 ~/.config/mona-lisa/brevo.json`. **Ne jamais mettre ce fichier dans le dépôt.**
3. Tester sans envoyer : `python3 relais-mail/relais_mail.py --simulation`
4. Lancer pour de vrai : `python3 relais-mail/relais_mail.py`, ou l'installer comme service avec [`relais-mail/relais-mail.service`](relais-mail/relais-mail.service).

Le relais n'utilise que Python 3 et `mosquitto_sub`. Grâce au QoS 1 et à une session persistante, les alertes publiées pendant qu'il est arrêté lui sont remises à son redémarrage.

## Topics MQTT

C'est le « contrat » entre Node-RED et le site. Tous les topics commencent par `Foltzer-Londos/`.

| Topic | Sens | Contenu |
|---|---|---|
| `Temp`, `Hum`, `Acc` | Node-RED → site | mesures, une par seconde |
| `Aff_jour` → `Aff` | site → Node-RED → site | date `AAAA-MM-JJ`, puis `{jour, temp: [[ms, valeur]…], hum: […]}` |
| `Alerte` (retain) | Node-RED → site | `{active, causes, depasse, nouvelle}` |
| `Seuils` (retain) | Node-RED → site | `{temp, hum, mvt}` |
| `Seuils_set` | site → Node-RED | `{code, temp, hum, mvt}` |
| `Rearm` | site → Node-RED | le code du conservateur |
| `Retour` | Node-RED → site | réponse aux demandes (« Code incorrect »…) |
| `Histo_req` → `Histo` | site → Node-RED → site | `{code, debut, fin, type, cause}`, puis `{limite, evenements: […]}` |
| `BLE` (retain) | Node-RED → site | `{etat, date}` : état de la liaison Bluetooth |
| `Mail` (QoS 1) | Node-RED → relais | `{sujet, texte}` |

## Bibliothèques et ressources

- `site/mqttws31.js` : Eclipse Paho JavaScript (Eclipse Public License 1.0 et Eclipse Distribution License 1.0).
- `jqplot_librairies/` : jQuery 1.9.1 (licence MIT) et jqPlot 1.0.9 (licences MIT et GPL v2), avec les seuls plugins utilisés.
- Police Poppins chargée depuis Google Fonts (la page utilise Arial sans connexion).
- `site/images/` : illustrations des alertes du projet.
