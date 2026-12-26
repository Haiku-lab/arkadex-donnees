# arkadex-donnees

Liste des sorties de cartes Pokémon lue par l'application Arkadex.

`sorties.json` : `v` = date de vérification, `l` = sorties.

- `d` : date de sortie (AAAA-MM-JJ)
- `n` : nom du produit, écrit pour Arkadex
- `r` : pays (FR, EN, JP, KR, CN, TW)
- `o` : 1 si la date est officielle, 0 sinon
- `u` : lien vers un article
- `t` : type (extension, coffret, deck, pokebox, autre), facultatif
- `x` : description écrite pour Arkadex, facultative
- `c` : contenu, facultatif
- `p` : numéro du produit chez TCGplayer, pour sa photo, facultatif

Aucun texte ni aucune image d'un autre site n'est copié ici. Projet indépendant, non affilié à Pokémon.

## Mises à jour

- `robot.py` : chaque jour, gratuitement, avec GitHub Actions. Il ajoute les nouvelles dates, marquées non officielles.
- Vérification complète chaque lundi, avec Claude.
- `verifie.py` contrôle le fichier avant chaque envoi.
