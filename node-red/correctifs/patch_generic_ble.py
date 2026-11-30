#!/usr/bin/env python3
"""Correctifs de robustesse pour node-red-contrib-generic-ble-arcom 3.1.21 (fichier dist/generic-ble.js, minifié).

Bugs corrigés :
  1. Lecture avant la fin de la découverte des caractéristiques ("Nothing to read" au premier essai).
  2. Abandon au bout de 5 s, alors qu'une connexion prend 2 à 5 s, plus environ 1,6 s de découverte : porté à 15 s.
  3. Plus aucun nouvel essai après un échec de connexion (état "error").
  4. Caractéristiques de l'ancienne connexion réutilisées après une reconnexion
     ("Cannot read property '0014…' of undefined").

Usage (sur la Raspberry Pi, Node-RED arrêté ou redémarré ensuite) :
    python3 patch_generic_ble.py ~/.node-red/node_modules/node-red-contrib-generic-ble-arcom/dist/generic-ble.js
Une copie de l'original est gardée à côté (generic-ble.js.orig).
"""
import shutil
import sys
from pathlib import Path

# Helper : lance la découverte des caractéristiques si le périphérique est connecté sans services connus
ENSURE = (
    'i._ensureDisc=function(){"connected"!==e.state||e.services||e._genDisc||'
    '(e._genDisc=!0,e.discoverAllServicesAndCharacteristics(function(c,s){e._genDisc=!1,'
    'c||(i.characteristics=s.reduce(function(a,b){return a.concat(b.characteristics)},[])'
    '.map(function(a){return t(a)}))}))};'
)

# (motif d'origine, remplacement, nombre d'occurrences attendu), appliqués dans cet ordre
CORRECTIFS = [
    # Bug 1 : n'annoncer "connecté" qu'une fois les caractéristiques découvertes
    ('return++n,"connected"===e.state?t(e.state)',
     'return++n,"connected"===e.state&&i.characteristics.length>0?t(e.state)', 1),
    # Bug 2 : attendre jusqu'à 30 x 500 ms = 15 s au lieu de 10 x 500 ms
    ('n<10?void setTimeout(r,500)', 'n<30?void setTimeout(r,500)', 1),
    # Bug 3 : après une connexion ratée (état "error"), reconnecter comme si l'appareil était déconnecté
    ('switch(e.state){case"disconnected":e._disconnectedHandlerSet',
     'switch(e.state){case"error":case"disconnected":e._disconnectedHandlerSet', 1),
    # Bug 4 : helper de découverte, défini au début de preparePeripheral
    ('preparePeripheral:function(){var e=_noble2.default._peripherals[i.uuid];',
     'preparePeripheral:function(){var e=_noble2.default._peripherals[i.uuid];' + ENSURE, 1),
    # Bug 4 : ne pas lancer la découverte quand la connexion a échoué (elle serait perdue)
    ('e.once("connect",function(){e._connectHandlerSet=!1,e.discoverAllServicesAndCharacteristics('
     'function(e,n){if(e)return void i.log("<discoverAllServicesAndCharacteristics> error:"+e.message);'
     'i.emit("connected"),i.characteristics=n.reduce(function(e,t){return e.concat(t.characteristics)},[])'
     '.map(function(e){return t(e)})})})',
     'e.once("connect",function(c){e._connectHandlerSet=!1,c||(e._genDisc=!0,e.discoverAllServicesAndCharacteristics('
     'function(x,n){if(e._genDisc=!1,x)return void i.log("<discoverAllServicesAndCharacteristics> error:"+x.message);'
     'i.emit("connected"),i.characteristics=n.reduce(function(a,b){return a.concat(b.characteristics)},[])'
     '.map(function(a){return t(a)})}))})', 1),
    # Bug 4 : déjà connecté mais sans services connus : lancer la découverte et attendre
    ('case"connected":e.services&&(i.characteristics=',
     'case"connected":e.services||(i._ensureDisc(),n=!0),e.services&&(i.characteristics=', 1),
    # Bug 4 : pendant l'attente, relancer la découverte si besoin
    ('return++n,"connected"===e.state&&i.characteristics.length>0?t(e.state)',
     'return++n,i._ensureDisc(),"connected"===e.state&&i.characteristics.length>0?t(e.state)', 1),
    # Bug 4 : à chaque déconnexion ou connexion ratée, oublier les services de l'ancienne connexion
    ('if(!e)return i.emit("disconnected"),o.operations.shutdown(),Promise.resolve();var n="connecting"===e.state;',
     'if(!e)return i.emit("disconnected"),o.operations.shutdown(),Promise.resolve();'
     'e._genSvcReset||(e._genSvcReset=!0,e.on("disconnect",function(){e.services=null,e._genDisc=!1}),'
     'e.on("connect",function(c){c&&(e.services=null)}));var n="connecting"===e.state;', 1),
    # Bug 4 : avant de (re)connecter, vider la liste de caractéristiques de l'ancienne connexion
    ('case"error":case"disconnected":e._disconnectedHandlerSet',
     'case"error":case"disconnected":i.characteristics=[],e._disconnectedHandlerSet', 1),
    # Bug 4 : réinitialiser l'indicateur de découverte à la déconnexion
    ('o.operations.shutdown(),e._disconnectedHandlerSet=!1})',
     'o.operations.shutdown(),e._disconnectedHandlerSet=!1,e._genDisc=!1})', 2),
    # Filet de sécurité : si une lecture ou un abonnement échoue, forcer une nouvelle découverte au clic suivant
    ('n.catch(function(e){r.error("<"+r.uuid+"> read: (err:"+e+")")})',
     'n.catch(function(e){r.error("<"+r.uuid+"> read: (err:"+e+")");'
     'var p=_noble2.default._peripherals[r.genericBleNode.uuid];p&&(p.services=null),r.genericBleNode.characteristics=[]})', 1),
]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    chemin = Path(sys.argv[1])
    source = chemin.read_text(encoding="utf-8")
    if "i._ensureDisc=function" in source:
        sys.exit("Le fichier est déjà corrigé.")

    for ancien, nouveau, attendu in CORRECTIFS:
        trouve = source.count(ancien)
        if trouve != attendu:
            sys.exit(f"ÉCHEC, rien n'a été modifié : motif trouvé {trouve} fois au lieu de {attendu} :\n{ancien[:120]}")
        source = source.replace(ancien, nouveau)

    sauvegarde = chemin.with_name(chemin.name + ".orig")
    if not sauvegarde.exists():
        shutil.copy2(chemin, sauvegarde)
    chemin.write_text(source, encoding="utf-8")
    print(f"OK : {len(CORRECTIFS)} correctifs appliqués (original gardé dans {sauvegarde.name}).")
    print("Redémarre Node-RED : sudo systemctl restart nodered")


if __name__ == "__main__":
    main()
