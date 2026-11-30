# Node-RED (Raspberry Pi)

Flux qui se connectent à la carte en Bluetooth, décodent les mesures et les envoient en MQTT.

## Mettre à jour les flux dans le repo

Sur la Pi, depuis Node-RED : **Menu ☰ → Exporter → Tous les flux → Télécharger**, puis enregistrer le fichier ici sous le nom `flows.json`.

Autre possibilité, en ligne de commande sur la Pi :

```bash
cp ~/.node-red/flows.json ~/ProjetIOT/node-red/flows.json
```

Ne pas publier `flows_cred.json` ni aucun mot de passe MQTT. Le `.gitignore` les exclut déjà.

## Décodage des mesures

Chaque mesure a son node *function* (`Temp_extract`, `Hum_extract`, `Acc_extract`), qui retrouve la bonne caractéristique par son UUID. Les formats sont décrits dans le [README principal](../README.md#données-envoyées-en-bluetooth).
