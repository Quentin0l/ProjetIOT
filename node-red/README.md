# Node-RED (Raspberry Pi)

Le flow lit la carte en Bluetooth, décode les mesures et les envoie en MQTT. Il les enregistre aussi dans MongoDB, gère l'alarme (sirène sur la LED, alertes, mail) et répond aux demandes du site : journée, seuils, réarmement, historique.

- [`flows.json`](flows.json) : le flow complet, à importer dans Node-RED.
- [`correctifs/`](correctifs/) : les modifications à faire sur la Pi pour que le Bluetooth soit fiable (voir plus bas).

## Vue d'ensemble du flow

```
capteurs (BLE) ─┬─ Temp_extract ─┬─ mqtt out Foltzer-Londos/Temp
                ├─ Hum_extract  ─┼─ mqtt out Foltzer-Londos/Hum
                ├─ Acc_extract  ─┼─ mqtt out Foltzer-Londos/Acc
                │                ├─ *_doc → delay (1 msg / 10 s) → mongodb out « mesures »
                │                └─ function Alarme ─┬─ gpio-out 27 (sirène)
                │                                     ├─ mqtt out (Alerte, Seuils, Retour)
                │                                     ├─ mongodb out « evenements »
                │                                     └─ change « Vers mail » → Foltzer-Londos/Mail
                └─ Etat_BLE → Foltzer-Londos/BLE

inject (au démarrage) → change « Abonnement » ⇄ trigger « Surveillance » (relance après 30 s sans mesure)
mqtt in Aff_jour   → requete_jour  → mongodb in (aggregate) → Format_jour  → Foltzer-Londos/Aff
mqtt in Histo_req  → Requete_histo → mongodb in (find)      → Format_histo → Foltzer-Londos/Histo
mqtt in Seuils_set, Seuils, Rearm → function Alarme
```

## Importer le flow

1. **Installer les nodes nécessaires.** Dans Menu ☰ → Gérer la palette, ou avec `npm` dans `~/.node-red` :
   - `node-red-contrib-generic-ble-arcom` (3.1.21), à corriger ensuite avec le script de [`correctifs/`](correctifs/) ;
   - `node-red-node-mongodb` (0.2.5) ;
   - `node-red-contrib-iiot-rpi-gpio`.
2. **Importer** `flows.json` avec Menu ☰ → Importer.
3. **Adapter les valeurs personnelles**, qui ont été remplacées avant la publication :

| Où | Valeur dans le fichier | À mettre |
|---|---|---|
| config du broker MQTT | `NOM-DU-PC.local` | le nom (ou l'IP) du PC qui fait tourner Mosquitto |
| config MongoDB | `NOM-DU-PC.local` | idem, et saisir l'utilisateur `nodered` et son mot de passe : les identifiants ne sont pas exportés |
| variables d'environnement du flow (double-clic sur l'onglet) | `CODE_CONSERVATEUR = CHANGEZ-MOI` | le code du conservateur |
| config « Generic BLE » | `c4:18:ff:29:ce:98` | l'adresse MAC de votre carte |

Le mot de passe MongoDB ne doit contenir que des lettres et des chiffres : le node MongoDB 0.2.5 le place tel quel dans l'adresse de connexion.

## Préparer la Raspberry Pi (Raspbian Stretch, Node.js 14, Node-RED 3.1)

Ces réglages ont été nécessaires sur notre Pi :

1. **Corriger le node BLE.** Le node `generic-ble-arcom` a quatre bugs qui rendaient la connexion aléatoire. Ils sont détaillés en tête du script, qui garde une copie de l'original (`generic-ble.js.orig`) :
   ```bash
   python3 correctifs/patch_generic_ble.py ~/.node-red/node_modules/node-red-contrib-generic-ble-arcom/dist/generic-ble.js
   ```
2. **Remettre l'adaptateur Bluetooth à zéro au démarrage de Node-RED** avec [`correctifs/ble-reset.conf`](correctifs/ble-reset.conf) :
   ```bash
   sudo mkdir -p /etc/systemd/system/nodered.service.d && sudo cp correctifs/ble-reset.conf /etc/systemd/system/nodered.service.d/ && sudo systemctl daemon-reload
   ```
3. **Ajouter le correctif [`correctifs/settings-polyfill.js`](correctifs/settings-polyfill.js)** au début de `~/.node-red/settings.js`. Sans lui, `env.get()` plante avec Node.js 14.
4. **Autoriser le Bluetooth sans être root et désactiver le service `bluetooth`**, qui entre en conflit avec le node :
   ```bash
   sudo setcap cap_net_raw,cap_net_admin+eip $(readlink -f $(which node))
   ```
   ```bash
   sudo systemctl disable --now bluetooth
   ```
5. **Mettre la Pi à l'heure de Paris**, pour que l'affichage d'une journée commence à minuit :
   ```bash
   sudo timedatectl set-timezone Europe/Paris
   ```
6. **Faire démarrer Node-RED avec la Pi** : `sudo systemctl enable nodered`. Ne jamais lancer `sudo node-red start` : Node-RED tournerait alors en root, dans `/root/.node-red`, avec un fichier de flows nommé `start`.

## Mettre à jour le flow dans le repo

Depuis Node-RED : Menu ☰ → Exporter → Tous les flux → Télécharger. Remplacez ensuite les valeurs personnelles par celles du tableau ci-dessus avant de publier. Ne publiez jamais `flows_cred.json` (le `.gitignore` l'exclut).

Le `flows.json` de ce dépôt a été reconstitué à partir de la sauvegarde du 16/11/2026, complétée par la function `Etat_BLE` ajoutée ensuite. La Pi n'était plus accessible au moment de la publication.

## Décodage des mesures

Chaque mesure a son node *function* (`Temp_extract`, `Hum_extract`, `Acc_extract`), qui retrouve la bonne caractéristique par son UUID et ajoute `msg.topic` (`temp`, `hum`, `acc`) pour la function Alarme. Les formats sont décrits dans le [README principal](../README.md#données-envoyées-en-bluetooth).
