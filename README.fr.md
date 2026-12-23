<p align="center">
  <img src="custom_components/see_time/brand/logo.png" alt="See-Time" width="320">
</p>

# Intégration Home Assistant See-Time

[![Stable][release-badge]][release-link]
[![Qualité de l'intégration][quality-badge]][quality-link]
[![Installations actives][active-badge]][active-link]
[![Téléchargements totaux][all-downloads-badge]][all-downloads-link]
[![Téléchargements de la dernière version][latest-downloads-badge]][latest-downloads-link]

**Langues** : [English](README.md) | [Français](README.fr.md)

<!-- Dernière version -->
[release-badge]: https://img.shields.io/github/v/release/ppaglier/see-time-homeassistant?label=release&sort=semver&logo=github
[release-link]: https://github.com/ppaglier/see-time-homeassistant/releases/latest
<!-- Integration quality -->
[quality-badge]: https://img.shields.io/badge/quality-bronze-cd7f32
[quality-link]: https://developers.home-assistant.io/docs/core/integration-quality-scale/#-bronze
<!-- Installations actives -->
[active-badge]: https://img.shields.io/badge/dynamic/json?url=https://analytics.home-assistant.io/custom_integrations.json&query=%24.see_time.total&color=brightgreen&label=installations%20actives&logo=homeassistant
[active-link]: https://analytics.home-assistant.io/custom_integrations.json
<!-- Téléchargements totaux -->
[all-downloads-badge]: https://img.shields.io/github/downloads/ppaglier/see-time-homeassistant/total?&color=blue&logo=github
[all-downloads-link]: https://github.com/ppaglier/see-time-homeassistant/releases
<!-- Téléchargements de la dernière version -->
[latest-downloads-badge]: https://img.shields.io/github/downloads/ppaglier/see-time-homeassistant/latest/total?&color=blue&logo=homeassistantcommunitystore
[latest-downloads-link]: https://github.com/ppaglier/see-time-homeassistant/releases/latest
<!-- Bouton HACS -->
[hacs-badge]: https://my.home-assistant.io/badges/hacs_repository.svg
[hacs-link]: https://my.home-assistant.io/redirect/hacs_repository/?owner=ppaglier&repository=see-time-homeassistant&category=integration

## À propos de See-Time

**See-Time** est une prise connectée Wi-Fi : elle allume ou éteint un appareil et mesure la puissance qu'il consomme.
Ces prises utilisent le micrologiciel OGEMRAY et sont vendues sous plusieurs marques ; ce sont les mêmes appareils
« type 2 » que certaines prises Switcher.

Cette intégration ajoute cette prise à Home Assistant. Elle est **100 % locale** : la prise diffuse son état sur votre
réseau local environ toutes les 1,5 seconde, et les commandes sont envoyées directement à la prise sur votre réseau.
**Rien ne passe par le cloud**, et l'intégration continue de fonctionner sans connexion internet.

Elle surveille la prise dès l'installation, et — une fois les identifiants de contrôle ajoutés — peut aussi l'allumer
et l'éteindre.

## Fonctionnalités

- **État** : si la prise est allumée ou éteinte, mis à jour en quelques secondes après un changement.
- **Puissance** : la puissance consommée par l'appareil branché, en watts, en quasi temps réel.
- **Énergie** : l'énergie consommée par l'appareil branché, en kWh, prête pour le tableau de bord Énergie.
- **Puissance et énergie de la prise** : ce qu'elle utilise elle-même (en W et en Wh), estimé d'après son état.
- **Interrupteur** *(optionnel)* : allume ou éteint la prise. Nécessite les identifiants de contrôle (voir
  [Allumer et éteindre la prise](#allumer-et-éteindre-la-prise-optionnel)) ; sans eux, l'intégration reste en lecture
  seule.
- **Push local** : aucune interrogation périodique. La prise pousse son état et les entités le suivent ; l'appareil
  apparaît en `local_push` dans Home Assistant.
- **Disponibilité** : une prise débranchée ou injoignable cesse simplement d'émettre. Après 30 secondes sans trame, les
  entités passent en `indisponible` au lieu d'afficher une valeur périmée, et se rétablissent seules au retour de la
  prise.
- **Découverte réseau** : la prise est trouvée et ajoutée depuis une liste, sans adresse IP à saisir dans le cas
  courant.
- **Plusieurs prises** : chaque prise est son propre appareil et sa propre entrée (avec le réseau en mode host — voir
  [Dépannage](#dépannage)).

## Installation

### Prérequis

Avant d'installer l'intégration, il vous faut :

- Home Assistant **2026.12.3** ou plus récent.
- Une prise See-Time déjà configurée avec son application mobile, allumée et sur le **même réseau** que Home Assistant.
- Une **adresse IP fixe** pour la prise : réservez-en une dans les réglages DHCP de votre routeur. L'intégration tolère
  un changement d'IP (voir [Reconfiguration](#reconfiguration)), mais une adresse fixe est plus simple.

### Installation via HACS (recommandée)

[![Ouvrez votre instance Home Assistant et ouvrez un dépôt dans le Home Assistant Community Store.][hacs-badge]][hacs-link]

<details>
  <summary>Cliquez pour afficher les instructions d'installation</summary>

  1. Assurez-vous que [HACS](https://hacs.xyz/) est installé dans votre instance Home Assistant.
  2. Dans Home Assistant, allez dans **HACS**.
  3. Cliquez sur le menu **⋮** en haut à droite et choisissez **Dépôts personnalisés**.
  4. Ajoutez l'URL de ce dépôt : `https://github.com/ppaglier/see-time-homeassistant`.
  5. Choisissez la catégorie **Integration** et cliquez sur **Ajouter**.
  6. Recherchez « See-Time » dans HACS et cliquez sur **Télécharger**.
  7. Redémarrez Home Assistant.
</details>

### Installation manuelle

<details>
  <summary>Cliquez pour afficher les instructions d'installation manuelle</summary>

  1. Téléchargez la dernière version depuis la [page des releases](https://github.com/ppaglier/see-time-homeassistant/releases).
  2. Extrayez le dossier `custom_components/see_time` de l'archive.
  3. Copiez le dossier `see_time` dans le répertoire `custom_components` de Home Assistant :
     - Si le répertoire `custom_components` n'existe pas, créez-le dans le répertoire de configuration de Home Assistant
       (là où se trouve `configuration.yaml`).
     - Le chemin final doit être : `<config_dir>/custom_components/see_time/`.
  4. Redémarrez Home Assistant.
</details>

## Configuration

### Ajouter l'intégration

<details>
  <summary>Cliquez pour afficher les étapes d'ajout d'une prise</summary>

  1. Dans Home Assistant, allez dans **Paramètres** > **Appareils et services**.
  2. Cliquez sur le bouton **+ Ajouter une intégration**.
  3. Recherchez « See-Time » et sélectionnez-la.
  4. L'intégration scanne le réseau pendant quelques secondes et liste les prises trouvées. **Sélectionnez la vôtre** et
     validez.
  5. La prise est ajoutée comme **appareil en lecture seule** (état et puissance). Pour l'allumer et l'éteindre, ajoutez
     ensuite les identifiants de contrôle — voir
     [Allumer et éteindre la prise](#allumer-et-éteindre-la-prise-optionnel).

  Si votre prise **n'apparaît pas** (certains réseaux bloquent les diffusions, ou la prise démarrait encore), cochez
  **Ma prise n'est pas dans la liste** et saisissez son adresse IPv4 à la main. La vérification de l'adresse prend
  jusqu'à 10 secondes.
</details>

La prise est identifiée par son **adresse MAC**, elle ne peut donc être ajoutée qu'une fois, et son adresse IP peut
changer plus tard sans casser les entités.

### Reconfiguration

<details>
  <summary>Cliquez pour voir comment mettre à jour l'adresse IP de la prise</summary>

  Si l'adresse IP de la prise change et que vous n'en avez pas réservé une fixe, mettez-la à jour :

  1. Allez dans **Paramètres** > **Appareils et services**.
  2. Trouvez l'intégration **See-Time**.
  3. Cliquez sur le menu **⋮** et choisissez **Reconfigurer**.
  4. Saisissez la nouvelle adresse IP et validez. L'intégration vérifie que l'adresse appartient toujours à la même
     prise (même adresse MAC) avant d'enregistrer, et conserve les identifiants de contrôle.
</details>

### Allumer et éteindre la prise (optionnel)

<details>
  <summary>Cliquez pour voir comment activer le contrôle marche/arrêt</summary>

  Commander la prise nécessite deux valeurs que la prise ne **diffuse pas** sur le réseau :

  - **Identifiant utilisateur** : l'identifiant hexadécimal associé à la prise, par exemple `1a2b3c4d`.
  - **Mot de passe** : le mot de passe de l'appareil défini lors de l'appairage avec l'application mobile.

  Aucun des deux n'est affiché dans l'application mobile. On peut les récupérer depuis une capture du trafic de
  l'application — voir [docs/credentials.md](docs/credentials.md).

  Pour les ajouter :

  1. Allez dans **Paramètres** > **Appareils et services** > **See-Time** et cliquez sur **Configurer**.
  2. Saisissez l'**Identifiant utilisateur** et le **Mot de passe** (et, si vous le souhaitez, changez le **Niveau de
     journalisation**).
  3. Validez. Home Assistant se connecte à la prise pour **vérifier** les identifiants avant de les enregistrer — cela
     ne change pas l'état de la prise. S'ils sont corrects, l'**interrupteur** remplace le capteur **État** :
     adaptez vos tableaux de bord et automatisations s'ils l'utilisent.

  Pour revenir en lecture seule, rouvrez **Configurer** et videz les deux champs. Pour changer un autre réglage, laissez
  le **Mot de passe** vide : celui enregistré est conservé.
</details>

> Les identifiants sont stockés dans le stockage de configuration chiffré de Home Assistant, jamais dans les journaux,
> et ne sont envoyés qu'à la prise, sur votre réseau local. Voir [Confidentialité des données](#confidentialité-des-données).

### Puissance propre de la prise

La prise n'indique pas ce qu'elle consomme elle-même. L'intégration utilise donc deux valeurs : 0,5 W éteinte (en
veille) et 0,9 W allumée. Si vous en avez mesuré d'autres, indiquez-les (de 0 à 10 W) dans **Paramètres** > **Appareils
et services** > **See-Time** > **Configurer**. Elles s'appliquent à partir de ce moment : l'énergie déjà comptée ne
change pas.

## Entités

L'intégration crée un appareil par prise, nommé d'après la prise, avec les entités ci-dessous.
La principale, qui porte le nom de la prise, est soit l'**interrupteur**, soit l'**état**, selon que les identifiants de
contrôle sont renseignés ou non : une seule des deux existe à la fois.

<details>
  <summary>État (capteur binaire, entité principale sans identifiants)</summary>

  - **Entity ID** : `binary_sensor.<nom_prise>` (ex. `binary_sensor.prise_connecte`)
  - **Type** : capteur binaire
  - **Classe d'appareil** : Power (affiché `Activé` / `Désactivé`)
  - **Description** : si la prise est actuellement allumée.
  - **Disponibilité** : créé **uniquement** sans identifiants de contrôle, car l'interrupteur montre le même état ;
    `indisponible` jusqu'à la première trame, et après 30 secondes de silence.
  - **Mises à jour** : poussées, en quelques secondes après un changement de la prise.
</details>

<details>
  <summary>Puissance (capteur)</summary>

  - **Entity ID** : `sensor.<nom_prise>_power` (ex. `sensor.prise_connecte_power`)
  - **Type** : capteur de puissance
  - **Unité** : W (watts)
  - **Classe d'appareil** : Power
  - **Classe d'état** : Measurement
  - **Description** : la puissance consommée par l'appareil branché sur la prise, en quasi temps réel. Elle vaut `0`
    quand rien n'est branché ou que la prise est éteinte.
  - **Disponibilité** : `indisponible` jusqu'à la première trame, et après 30 secondes de silence.
  - **Mises à jour** : poussées, environ toutes les 1,5 seconde.
</details>

<details>
  <summary>Énergie (capteur)</summary>

  - **Entity ID** : `sensor.<nom_prise>_energy` (ex. `sensor.prise_connecte_energy`)
  - **Unité** : kWh
  - **Classe d'appareil** : Energy
  - **Classe d'état** : Total
  - **Description** : l'énergie consommée par l'appareil branché, cumulée à partir de **Puissance**. Le total est conservé au
    redémarrage de Home Assistant. Rien n'est compté quand Home Assistant est arrêté ou la prise indisponible.
  - **Disponibilité** : `indisponible` jusqu'à la première trame, et après 30 secondes de silence.
</details>

<details>
  <summary>Puissance de la prise (capteur)</summary>

  - **Entity ID** : `sensor.<nom_prise>_device_power` (ex. `sensor.prise_connecte_device_power`)
  - **Unité** : W (watts)
  - **Classe d'appareil** : Power
  - **Classe d'état** : Measurement
  - **Description** : la puissance consommée par la prise elle-même : 0,5 W éteinte, 0,9 W allumée par défaut. Elle
    n'est pas mesurée, ni incluse dans **Puissance**. Voir
    [Puissance propre de la prise](#puissance-propre-de-la-prise).
  - **Disponibilité** : `indisponible` jusqu'à la première trame, et après 30 secondes de silence.
</details>

<details>
  <summary>Énergie de la prise (capteur)</summary>

  - **Entity ID** : `sensor.<nom_prise>_device_energy` (ex. `sensor.prise_connecte_device_energy`)
  - **Unité** : Wh
  - **Classe d'appareil** : Energy
  - **Classe d'état** : Total
  - **Description** : l'énergie consommée par la prise elle-même, cumulée à partir de **Puissance de la prise**, comme
    **Énergie**.
  - **Disponibilité** : `indisponible` jusqu'à la première trame, et après 30 secondes de silence.
</details>

<details>
  <summary>Interrupteur (entité principale avec identifiants)</summary>

  - **Entity ID** : `switch.<nom_prise>` (ex. `switch.prise_connecte`)
  - **Type** : interrupteur
  - **Classe d'appareil** : Outlet (prise)
  - **Nom** : celui de la prise, car c'est l'entité principale de l'appareil.
  - **Description** : allume ou éteint la prise. Il affiche l'état demandé tout de suite (de façon optimiste), puis la
    diffusion suivante de la prise confirme ou corrige.
  - **Disponibilité** : créé **uniquement** quand les identifiants de contrôle sont renseignés (voir
    [Allumer et éteindre la prise](#allumer-et-éteindre-la-prise-optionnel)) ; `indisponible` jusqu'à la première trame.
</details>

## Tableau de bord Énergie

Le capteur **Énergie** s'ajoute directement au **tableau de bord Énergie** de Home Assistant :

1. Allez dans **Paramètres** > **Tableaux de bord** > **Énergie**.
2. Sous **Appareils individuels**, ajoutez le capteur **Énergie** de la prise.

Pour suivre aussi ce que consomme la prise elle-même, ajoutez **Énergie de la prise** de la même façon.

## Dépannage

### Aucun message reçu de la prise

- Vérifiez l'adresse IP de la prise dans votre routeur, et qu'elle est allumée.
- Home Assistant doit être sur le **même réseau** que la prise : ses diffusions ne traversent ni les routeurs ni les
  VLAN.
- Avec **Docker**, utilisez `network_mode: host`, ou publiez le port de diffusion avec `20003:20003/udp`. Avec un port
  publié (plutôt que le réseau host), une **seule** prise fonctionne, car la diffusion arrive en paquet unicast vers un
  seul socket.

### Pas d'interrupteur, ou il n'allume/éteint pas

- L'entité **interrupteur** n'apparaît que si l'identifiant utilisateur et le mot de passe sont renseignés. Ajoutez-les
  avec **Configurer** (voir [Allumer et éteindre la prise](#allumer-et-éteindre-la-prise-optionnel)).
- *« La prise a refusé l'identifiant utilisateur ou le mot de passe »* : les identifiants sont faux — revérifiez-les à
  partir d'une nouvelle capture ([docs/credentials.md](docs/credentials.md)).
- *« Impossible de joindre la prise sur son port de contrôle (TCP 10000) »* : la prise est joignable pour les diffusions
  mais pas pour le contrôle. Avec Docker, le port de contrôle est **TCP 10000**, en plus du port UDP ;
  `network_mode: host` couvre les deux.

### Consulter les journaux

Pour des journaux détaillés, soit réglez le **Niveau de journalisation** sur `debug` dans l'écran **Configurer** de
l'intégration, soit ajoutez ceci à votre `configuration.yaml` :

```yaml
logger:
  default: info
  logs:
    custom_components.see_time: debug
```

Puis allez dans **Paramètres** > **Système** > **Journaux** et filtrez sur `see_time`.

## Confidentialité des données

Cette intégration est **100 % locale**. Elle ne parle qu'à votre prise, sur votre réseau local :

- Elle écoute les diffusions UDP de la prise (lecture) et envoie des commandes en TCP (contrôle). **Aucune donnée n'est
  envoyée à un serveur**, ni à See-Time ni à personne, et aucune connexion internet n'est requise.
- L'**identifiant utilisateur** et le **mot de passe** de contrôle (optionnels) sont stockés dans le stockage de
  configuration chiffré de Home Assistant. Ils ne sont jamais écrits dans les journaux, et ne sont envoyés qu'à la prise
  elle-même.
- Les captures que vous réalisez pour récupérer les identifiants contiennent ces secrets — gardez-les sur votre propre
  machine. Voir [docs/credentials.md](docs/credentials.md).

## Appareils pris en charge

Les prises connectées Wi-Fi de marque See-Time utilisant le micrologiciel OGEMRAY (même protocole « type 2 » que
certaines prises Switcher) :

- **Prise See-Time** — diffuse son état sur le port UDP 20003 et accepte les commandes de contrôle sur le port TCP
  10000.
  - Fournit : l'état et les capteurs de puissance et d'énergie dès l'installation. Une fois les identifiants de contrôle
    renseignés, un interrupteur remplace le capteur d'état.

Le protocole est rétro-conçu à partir d'une prise ; les autres prises OGEMRAY au même format de trame devraient
fonctionner. Voir [docs/protocol.md](docs/protocol.md) pour ce qui est connu.

## Suppression

Pour retirer l'intégration :

1. Allez dans **Paramètres** > **Appareils et services**.
2. Trouvez l'intégration **See-Time**.
3. Cliquez sur le menu **⋮** et choisissez **Supprimer**, puis confirmez.

Toutes les entités et l'appareil sont retirés. Pour supprimer aussi les fichiers, effacez le dossier
`custom_components/see_time` du répertoire de configuration de Home Assistant et redémarrez.

## Inspirations

Ce projet s'inspire et s'appuie sur le travail de :

- [aioswitcher de TomerFi](https://github.com/TomerFi/aioswitcher) — la documentation du protocole Switcher sur laquelle repose le format des trames de la prise.
- [voltalis-homeassistant de ppaglier](https://github.com/ppaglier/voltalis-homeassistant) — la structure du projet, l'outillage et les conventions de documentation.

## Contribuer

Les contributions sont les bienvenues ! Merci de suivre les [règles de contribution](CONTRIBUTING.md) et le
[guide du développeur](DEV_GUIDE.md) pour ouvrir une issue ou proposer une pull request.

## Licence

Ce projet est sous [licence MIT](LICENSE).
