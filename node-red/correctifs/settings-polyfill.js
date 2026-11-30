// À ajouter au tout début de ~/.node-red/settings.js, avant « module.exports = { ».
// Node-RED 3.1 utilise Object.hasOwn (Node.js >= 16.9) pour lire les variables d'environnement
// des flows. Node.js 14 ne l'a pas : sans ces lignes, env.get() plante dans les functions.
if (!Object.hasOwn) {
    Object.hasOwn = function (obj, prop) { return Object.prototype.hasOwnProperty.call(obj, prop); };
}
