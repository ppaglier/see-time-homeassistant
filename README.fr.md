# Intégration See-Time Light Plug pour Home Assistant

[![Stable][release-badge]][release-link]

**Langues** : [English](README.md) | [Français](README.fr.md)

[release-badge]: https://img.shields.io/github/v/release/ppaglier/see-time-light-plug-homeassistant?label=release&sort=semver&logo=github
[release-link]: https://github.com/ppaglier/see-time-light-plug-homeassistant/releases/latest
[hacs-badge]: https://my.home-assistant.io/badges/hacs_repository.svg
[hacs-link]: https://my.home-assistant.io/redirect/hacs_repository/?owner=ppaglier&repository=see-time-light-plug-homeassistant&category=integration

## À propos

Cette intégration affiche l'état d'une prise connectée See-Time dans Home Assistant, et permet de l'allumer ou l'éteindre. Elle est entièrement locale : la prise diffuse son état sur votre réseau toutes les 1,5 seconde environ, et les commandes sont envoyées directement à la prise. Rien ne passe par le cloud.

## Fonctionnalités

- **État** : prise allumée ou éteinte, mis à jour en quelques secondes
- **Puissance** : puissance consommée par l'appareil branché, en watts
- **Interrupteur** : allumer ou éteindre la prise (facultatif, nécessite les identifiants ci-dessous)
- **Disponibilité** : les entités deviennent indisponibles quand la prise n'a rien envoyé depuis 30 secondes

La commande est **facultative** : laissez les identifiants vides et l'intégration reste en lecture seule (état et puissance uniquement).

## Installation

### Prérequis

- Home Assistant 2026.12.3 ou plus récent
- Une prise déjà configurée avec son application mobile, sur le même réseau que Home Assistant
- Une adresse IP fixe pour la prise : réservez-la dans les paramètres DHCP de votre box

### Installation via HACS (recommandée)

[![Ouvrir le dépôt dans HACS.][hacs-badge]][hacs-link]

1. Dans **HACS**, ouvrez le menu **⋮** et choisissez **Dépôts personnalisés**
2. Ajoutez `https://github.com/ppaglier/see-time-light-plug-homeassistant` avec la catégorie **Intégration**
3. Cherchez « See Time Light Plug » et cliquez sur **Télécharger**
4. Redémarrez Home Assistant

### Installation manuelle

1. Téléchargez la dernière version depuis la [page des versions](https://github.com/ppaglier/see-time-light-plug-homeassistant/releases)
2. Copiez son contenu dans `<config_dir>/custom_components/see_time_light_plug/`
3. Redémarrez Home Assistant

## Configuration

1. Allez dans **Paramètres** > **Appareils et services** > **+ Ajouter une intégration**
2. Cherchez « See Time Light Plug »
3. Saisissez l'**adresse IP** de la prise, et gardez le **port UDP** par défaut (20003)
4. Facultatif, pour commander la prise : renseignez le **mot de passe** et l'**identifiant utilisateur** (voir ci-dessous). Laissez les deux vides pour seulement lire l'état.

L'intégration attend un message de la prise pendant 10 secondes au plus avant d'être ajoutée.

Si l'adresse IP de la prise change, ouvrez le menu **⋮** de l'intégration et choisissez **Reconfigurer**. Vous pouvez aussi y ajouter ou modifier les identifiants.

### Identifiants de commande (facultatif)

Commander la prise nécessite deux valeurs que la prise ne diffuse pas :

- **Mot de passe** : le mot de passe de l'appareil, défini lors de l'appairage de la prise.
- **Identifiant utilisateur** : l'identifiant hexadécimal auquel la prise est appairée, par exemple `1a2b3c4d`.

Ils ne sont pas affichés dans l'application mobile ; ils peuvent être lus dans une capture du trafic de l'application (voir [docs/protocol.md](docs/protocol.md)). À la saisie, Home Assistant les vérifie auprès de la prise avant d'enregistrer.

## Entités

| Entité | Type | Description |
|---|---|---|
| État | Capteur binaire | `Allumé` quand la prise est allumée, `Éteint` sinon |
| Puissance | Capteur (W) | Puissance consommée par l'appareil branché |
| Prise | Interrupteur | Allume ou éteint la prise. Ajouté seulement si les identifiants sont renseignés |

## Dépannage

**« Aucun message reçu de la prise »**

- Vérifiez l'adresse IP de la prise dans l'interface de votre box.
- Home Assistant doit être sur le même réseau que la prise : les diffusions ne traversent ni les routeurs ni les VLAN.
- Avec Docker, utilisez `network_mode: host`, ou publiez le port avec `20003:20003/udp`. Avec un port publié, une seule prise est utilisable.

**Pas d'interrupteur, ou il n'allume/éteint pas**

- L'interrupteur n'apparaît que si le mot de passe et l'identifiant utilisateur sont renseignés. Ajoutez-les via **Reconfigurer**.
- « La prise a refusé le mot de passe ou l'identifiant utilisateur » : les identifiants sont incorrects ; vérifiez-les.
- Avec Docker, le port de commande est le TCP 10000, en plus du port UDP. `network_mode: host` couvre les deux.

**Plus de logs** : cliquez sur **Configurer** sur l'intégration et choisissez le niveau `debug`.

## Suppression

Allez dans **Paramètres** > **Appareils et services**, ouvrez l'intégration, puis choisissez **Supprimer** dans le menu **⋮**.

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md) et le [guide du développeur](DEV_GUIDE.md).

## Licence

[MIT](LICENSE)
