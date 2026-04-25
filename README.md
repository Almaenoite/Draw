# DRAW - Jeu de Cartes Horror Pixel Art

## Description
DRAW est un jeu de cartes atmosphérique pour 2 joueurs, inspiré par l'esthétique pixel art et les ambiances d'horreur gothique. Le but est d'accumuler le plus de points possible sans jamais piocher de doublon.

## Installation et Lancement
Vous pouvez lancer le jeu de deux manières :
1. Utiliser l'exécutable : Lancez le fichier 'dist/draw_game.exe'.
2. Utiliser Python : Exécutez la commande 'python draw_game.py' (nécessite pygame-ce).

## Règles du Jeu
Le jeu se joue en plusieurs manches. Le gagnant est le joueur qui possède le score total le plus élevé.

### Le Deck
Le paquet de cartes est composé de la manière suivante :
- 1 carte de valeur 1
- 2 cartes de valeur 2
- ... et ainsi de suite jusqu'à 10 cartes de valeur 10.
Plus une carte a une valeur élevée, plus elle rapporte de points, mais plus elle est commune et donc risquée à piocher.

### Actions de Jeu
À chaque tour, vous avez trois options :
- **Piocher 1** : Vous tirez une seule carte. Si cette carte est déjà présente dans votre main, votre tour s'arrête immédiatement et vous perdez toutes les cartes piochées durant ce tour.
- **Piocher 3** : Vous tirez trois cartes d'un coup. Le jeu tolère un seul doublon (la carte est simplement défaussée). Cependant, si vous tirez deux doublons ou plus, vous subissez un BUST (votre score pour ce tour retombe à zéro).
- **Valider** : Vous arrêtez de piocher et ajoutez les points de votre main actuelle à votre score total.

## Contrôles
- Souris : Navigation dans les menus et interaction avec les boutons.
- F11 : Basculer en mode plein écran (avec bandes noires pour respecter le ratio).

## Détails Techniques
Le jeu propose plusieurs résolutions (720p, 900p, 1080p) avec une mise à l'échelle dynamique de l'interface. La musique d'ambiance est générée de manière procédurale par le moteur sonore pour garantir une expérience unique à chaque lancement.
