// Préparation de la base « iot ». À lancer une seule fois, AVANT d'activer l'authentification dans mongod.conf :
//     mongosh
//     load("mongo-init.js")
// Les mots de passe sont demandés au clavier (passwordPrompt) : ils n'apparaissent ni ici ni dans l'historique.
// Mot de passe de « nodered » : lettres et chiffres uniquement (le node MongoDB de Node-RED ne l'encode pas).

// Administrateur
db = db.getSiblingDB("admin");
db.createUser({ user: "admin", pwd: passwordPrompt(), roles: ["root"] });

// Compte de Node-RED : lecture et écriture sur la seule base iot
db = db.getSiblingDB("iot");
db.createUser({ user: "nodered", pwd: passwordPrompt(), roles: [{ role: "readWrite", db: "iot" }] });

// Mesures : collection « time series », optimisée pour les valeurs horodatées
// documents : { capteur: "temperature" | "humidite" | "acceleration", valeur, date }
db.createCollection("mesures", { timeseries: { timeField: "date", metaField: "capteur", granularity: "seconds" } });

// Traçabilité : alarmes, réarmements, changements de seuils
// documents : { type: "alarme" | "rearmement" | "seuils", cause, causes, valeur, seuil, seuils, date }
db.createCollection("evenements");

print("Base iot prête : collections mesures (time series) et evenements.");
