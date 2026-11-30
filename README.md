# ProjetIOT

Objet connecté qui surveille un tableau dans un musée (projet « Mona Lisa »). Il mesure la température, l'humidité et l'accélération, et déclenche une alarme si un seuil est dépassé ou si le tableau bouge : sirène, alerte sur le site web et mail au conservateur.

```
Carte STM32 + capteurs ──BLE──▶ Raspberry Pi (Node-RED) ──MQTT──▶ PC : Mosquitto ──WebSocket──▶ site web
                                   │      └─ LED sirène              │
                                   └────────── MongoDB (PC) ◀─────────┘
                                                                     └─▶ relais mail ──HTTPS──▶ Brevo ──▶ mail
```

## Fonctionnalités

- Mesures en temps réel et affichage d'une journée (base MongoDB, moyennes par 10 minutes).
- Alarme température, humidité et vol (déplacement du tableau), avec des seuils réglables depuis le site.
- Trois alertes : sirène (LED sur la Raspberry Pi), pop-up sur le site, mail.
- Réarmement et historique filtrable, réservés au conservateur (code vérifié par Node-RED).
- Reprise automatique après une coupure Bluetooth.

## Structure du repo

| Dossier | Contenu | Machine |
|---|---|---|
| [`firmware/`](firmware/) | Programme de la carte NUCLEO-L053R8 (STM32CubeIDE) | PC firmware |
| [`node-red/`](node-red/) | Flow Node-RED (lecture BLE, MQTT, MongoDB, alarme) et correctifs pour la Pi | Raspberry Pi |
| [`web/`](web/) | Site web, configuration de Mosquitto et MongoDB, relais mail | PC web |

## Mise en route

1. **Carte** : flasher le firmware depuis STM32CubeIDE ([`firmware/`](firmware/)).
2. **PC** : installer Mosquitto et MongoDB, créer la base, lancer le relais mail ([`web/README.md`](web/README.md)).
3. **Raspberry Pi** : appliquer les correctifs et importer le flow ([`node-red/README.md`](node-red/README.md)).
4. **Site** : ouvrir `web/site/index.html` dans Firefox, sur le PC.

## Données envoyées en Bluetooth

La carte expose le service standard **Environmental Sensing (`0x181A`)**. Les valeurs sont notifiées toutes les secondes, en little-endian.

| Mesure | UUID | Format | Unité |
|---|---|---|---|
| Température (HTS221) | `2a6e` | int16 | 0,01 °C |
| Humidité (HTS221) | `2a6f` | uint16 | 0,01 % |
| Accélération x, y, z (LSM6DSL) | `a10748d4-769f-430c-94c0-a16af88fea28` | 3 × int16 | mg |

Exemple : la température `B2 08` → `0x08B2` = 2226 → 22,26 °C.
