# ProjetIOT

Objet connecté qui mesure la température, l'humidité et l'accélération, puis les envoie jusqu'à un site web.

```
Carte STM32 + capteurs  ──BLE──▶  Raspberry Pi (Node-RED)  ──MQTT──▶  Site web + base de données
```

## Structure du repo

| Dossier | Contenu | Machine |
|---|---|---|
| [`firmware/`](firmware/) | Programme de la carte NUCLEO-L053R8 (STM32CubeIDE) | PC firmware |
| [`node-red/`](node-red/) | Flux Node-RED exportés (lecture BLE, envoi MQTT) | Raspberry Pi |
| [`web/`](web/) | Site web et base de données | PC web |

## Données envoyées en Bluetooth

La carte expose le service standard **Environmental Sensing (`0x181A`)**. Les valeurs sont notifiées toutes les secondes, en little-endian.

| Mesure | UUID | Format | Unité |
|---|---|---|---|
| Température (HTS221) | `2a6e` | int16 | 0,01 °C |
| Humidité (HTS221) | `2a6f` | uint16 | 0,01 % |
| Accélération x, y, z (LSM6DSL) | `a10748d4-769f-430c-94c0-a16af88fea28` | 3 × int16 | mg |

Exemple : la température `B2 08` → `0x08B2` = 2226 → 22,26 °C.

## Travailler à plusieurs machines

Première fois, sur chaque machine :

```bash
git clone https://github.com/Quentin0l/ProjetIOT.git
```

Ensuite, à chaque séance :

```bash
git pull                     # récupérer le travail des autres
# ... travailler dans son dossier ...
git add <son-dossier>
git commit -m "Ce qui a changé"
git push
```
