# Intégration See-Time Light Plug pour Home Assistant

[![Stable][release-badge]][release-link]

**Langues** : [English](README.md) | [Français](README.fr.md)

[release-badge]: https://img.shields.io/github/v/release/ppaglier/see-time-light-plug-homeassistant?label=release&sort=semver&logo=github
[release-link]: https://github.com/ppaglier/see-time-light-plug-homeassistant/releases/latest
[hacs-badge]: https://my.home-assistant.io/badges/hacs_repository.svg
[hacs-link]: https://my.home-assistant.io/redirect/hacs_repository/?owner=ppaglier&repository=see-time-light-plug-homeassistant&category=integration

## À propos

Cette intégration affiche l'état d'une prise connectée See-Time dans Home Assistant. Elle est entièrement locale : la prise diffuse son état sur votre réseau toutes les 1,5 seconde environ, et l'intégration écoute. Rien n'est envoyé à la prise ni dans le cloud.

## Fonctionnalités

- **État** : prise allumée ou éteinte, mis à jour en quelques secondes
- **Puissance** : puissance consommée par l'appareil branché, en watts
- **Disponibilité** : les entités deviennent indisponibles quand la prise n'a rien envoyé depuis 30 secondes

**Pas encore pris en charge** : allumer ou éteindre la prise depuis Home Assistant.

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

L'intégration attend un message de la prise pendant 10 secondes au plus avant d'être ajoutée.

Si l'adresse IP de la prise change, ouvrez le menu **⋮** de l'intégration et choisissez **Reconfigurer**.

## Entités

| Entité | Type | Description |
|---|---|---|
| État | Capteur binaire | `Allumé` quand la prise est allumée, `Éteint` sinon |
| Puissance | Capteur (W) | Puissance consommée par l'appareil branché |

## Dépannage

**« Aucun message reçu de la prise »**

- Vérifiez l'adresse IP de la prise dans l'interface de votre box.
- Home Assistant doit être sur le même réseau que la prise : les diffusions ne traversent ni les routeurs ni les VLAN.
- Avec Docker, utilisez `network_mode: host`, ou publiez le port avec `20003:20003/udp`. Avec un port publié, une seule prise est utilisable.

**Plus de logs** : cliquez sur **Configurer** sur l'intégration et choisissez le niveau `debug`.

## Suppression

Allez dans **Paramètres** > **Appareils et services**, ouvrez l'intégration, puis choisissez **Supprimer** dans le menu **⋮**.

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md) et le [guide du développeur](DEV_GUIDE.md).

## Licence

[MIT](LICENSE)
