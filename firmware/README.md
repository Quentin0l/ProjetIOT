# Firmware de la carte STM32

Programme de la carte qui lit les capteurs et envoie les mesures en Bluetooth Low Energy. Il part de l'exemple ST `SensorDemo_BLESensor-App` (X-CUBE-BLE1), dont les valeurs aléatoires ont été remplacées par les vrais capteurs.

## Matériel

- **NUCLEO-L053R8** (STM32L053R8 : 64 Ko de flash, 8 Ko de RAM)
- **Shield Bluetooth BlueNRG-MS** : SPI1, IRQ sur PA0, CS sur PA1, reset sur PA8
- **X-NUCLEO-IKS01A2** : capteurs sur I2C1 (PB8 = SCL, PB9 = SDA)
  - HTS221 : température et humidité
  - LSM6DSL : accéléromètre

## Logiciels

- STM32CubeMX 6.18.1 et STM32CubeIDE 2.2.0
- X-CUBE-BLE1 **7.1.0**
- X-CUBE-MEMS1 **9.6.0**. C'est la dernière version qui contient l'IKS01A2 (il a été retiré en 10.0.0).

## Ouvrir et compiler

1. Dans STM32CubeIDE : **File → Import → General → Existing Projects into Workspace**.
2. Choisir le dossier `firmware/STM32CubeIDE`, puis **Finish**.
3. Compiler (marteau), puis flasher et lancer avec **Run**.

La configuration Debug est compilée en `-Og`. En `-O0`, le programme dépasse les 64 Ko de flash.

Le terminal série (ST-Link, **115200 bauds**) affiche l'adresse Bluetooth de la carte (`BDADDR = ...`), puis une ligne de mesures par seconde quand un appareil est connecté.

## Où est le code

Tout le code ajouté est dans les blocs `USER CODE` de [`BlueNRG_MS/App/app_bluenrg_ms.c`](BlueNRG_MS/App/app_bluenrg_ms.c). CubeMX les conserve quand il régénère le code.

- **Au démarrage** (`BlueNRG_MS_Init_PostTreatment`) :
  - initialisation des capteurs ;
  - suppression des services de la démo ST ;
  - création du service `0x181A` et de ses 3 caractéristiques.
- **Dans la boucle** (`BlueNRG_MS_Process_PreTreatment`) : advertising, traitement des événements BLE, puis lecture des capteurs et envoi chaque seconde. Le `return` final empêche l'exécution de `User_Process()` de la démo.

Le format des données envoyées est décrit dans le [README principal](../README.md#données-envoyées-en-bluetooth).

## Après une régénération CubeMX

Si CubeMX change de version de pack, il peut laisser dans `STM32CubeIDE/.project` des liens vers des fichiers qui n'existent plus. La compilation échoue alors avec « No rule to make target ». Il faut supprimer ces entrées `<link>` du fichier.
