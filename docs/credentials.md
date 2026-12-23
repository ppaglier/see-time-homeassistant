# Récupérer les identifiants de contrôle

Page en français : elle s'adresse aux utilisateurs qui veulent **allumer et éteindre** leur prise depuis Home Assistant.

La lecture de l'état (allumé/éteint, puissance) ne demande **aucun identifiant** : la prise diffuse tout sur le réseau.
En revanche, pour la **commander**, la prise exige deux valeurs qu'elle ne diffuse jamais :

- **Identifiant utilisateur** (`user_id`), un nombre hexadécimal, par exemple `1a2b3c4d` ;
- **Mot de passe de l'appareil** (`password`).

Ces deux valeurs se renseignent à l'ajout de la prise, ou dans **Reconfigurer** (voir le [README](../README.fr.md#allumer-et-éteindre-la-prise-optionnel)).
Cette page explique comment les obtenir. Le format des trames correspondant est décrit dans
[protocol.md](protocol.md#control).

## Le mot de passe

C'est le mot de passe choisi **lors de l'appairage** de la prise avec son application mobile. Si c'est vous qui avez
installé la prise, vous l'avez probablement défini vous-même : commencez par là.

Si vous ne le connaissez pas (prise pré-configurée, mot de passe par défaut, oubli), il faut l'observer dans le trafic
de l'application au moment de la configuration, ou le réinitialiser en ré-appairant la prise depuis l'application —
ce qui vous laisse en choisir un nouveau.

> Ne réinitialisez pas la prise « à l'aveugle » : un ré-appairage peut changer l'identifiant utilisateur, et certains
> appareils reviennent à des réglages d'usine.

## L'identifiant utilisateur

L'identifiant utilisateur apparaît **en clair** dans les trames que l'application envoie à la prise lorsqu'elle s'y
connecte (port TCP 10000). Pour le lire, capturez ce trafic pendant que vous utilisez l'application.

### Méthode (capture réseau)

Il vous faut un moyen d'observer le trafic entre le téléphone (ou tablette) qui fait tourner l'application et la prise,
sur votre réseau local. Au choix :

- un ordinateur sur le même réseau avec [Wireshark](https://www.wireshark.org/) ou `tcpdump`, en filtrant sur l'adresse
  IP de la prise et le port 10000 ;
- un proxy/MITM sur le téléphone (plus complexe, nécessite souvent d'installer un certificat).

Procédure :

1. Repérez l'adresse IP de la prise (dans votre routeur, ou via la découverte de l'intégration).
2. Lancez la capture, filtrée sur cette IP et le **port TCP 10000**.
3. Dans l'application, allumez puis éteignez la prise une ou deux fois, pour générer des connexions de contrôle.
4. Arrêtez la capture et repérez la trame de **login** (code métier `a1` / `0x00a1`). L'identifiant utilisateur y est
   présent sur 4 octets en **petit-boutiste**, juste après le champ `resetVersion` — voir
   [protocol.md](protocol.md#login-payload-a1) pour les offsets exacts.
5. Reconstituez sa valeur hexadécimale (par exemple des octets `4d 3c 2b 1a` donnent `1a2b3c4d`).

Une fois que la prise est ajoutée dans Home Assistant, vous pouvez aussi vérifier l'identifiant sans tout décoder :
saisissez un candidat dans **Reconfigurer** avec le mot de passe ; l'intégration tente une connexion et vous dit s'il est
accepté.

## Confidentialité

Une capture réseau du trafic de la prise **contient vos identifiants** (et, si vous capturez plus large, bien d'autres
choses). Traitez ces fichiers comme des secrets :

- Gardez-les sur **votre machine**. Ne les publiez pas, ne les joignez pas à une issue, ne les committez **jamais** dans
  ce dépôt (il est public).
- Supprimez-les une fois les identifiants récupérés.
- Les identifiants renseignés dans Home Assistant sont stockés dans son **stockage de configuration chiffré** et ne sont
  jamais écrits dans les journaux.
