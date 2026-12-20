# Zébrotem, le jeu des totems zébrés

![Le jeu en cours de partie](images/zebrotem.png)

Un jeu de société à imprimer en 3D, pour 2 à 4 enfants de 5 à 9 ans. Une partie dure 10 à 15 minutes. **Rien à lire pour jouer** : c'est la forme des pièces qui dit ce qui a le droit d'aller où.

Deux couleurs de PLA, une seule couleur par plateau, aucun support, aucune vis, aucun aimant.

> **État : premier essai imprimé le 20/12/2026** (les 3 blocs noirs, en PLA, sur une Elegoo Centauri Carbon 2) : ils s'emboîtent parfaitement. Le bloc blanc et les grands plateaux restent à imprimer. Vos retours sont les bienvenus dans les « Issues ».

![Le premier essai : 3 blocs noirs empilés](images/zebrotem_essai_photo.jpg)

Sur cette photo, une ligne verticale traverse les visages : c'est la couture, l'endroit où chaque couche commence. Le logiciel de découpe avait tourné les blocs d'un demi-tour en les rangeant sur le plateau, et la couture « à l'arrière » s'est retrouvée sur les visages. Pour l'éviter : **ne laissez pas le logiciel tourner les pièces**, visages vers l'avant du plateau.

## Comment on joue

1. Chacun a des bonshommes devant lui. À ton tour, tu pioches pour en avoir 3.
2. Tu en poses un sur un totem : son trou doit avoir la forme du plot d'en dessous (rond, carré ou triangle).
3. Il faut changer de couleur à chaque étage : noir, blanc, noir, blanc.
4. Si aucun ne va, tu en rends un et tu enlèves le chapeau d'un totem.
5. Celui qui pose le 4e étage gagne un flocon et on démonte le totem. À 4 flocons, on a gagné.

- **La règle à imprimer sur papier** (2 pages A4, une feuille recto verso) : [regles/zebrotem_regles.pdf](regles/zebrotem_regles.pdf)
- **La règle en vidéo** (1 min 40) : [images/zebrotem_notice.mp4](images/zebrotem_notice.mp4)
- **Le jeu sur Printables** (téléchargement direct, commentaires) : <https://www.printables.com/model/1967195-zebrotem-totem-board-game-for-kids-jeu-de-societe>

![La règle en images](images/zebrotem_notice.png)

## Les pièces

| Pièce | Nombre | Couleur | Taille |
|---|---|---|---|
| Bonshommes (blocs) : les 9 mélanges de trou et de plot, dans chaque couleur | 18 | 9 noirs, 9 blancs | 31 à 35 mm de large, 20 mm de haut |
| Socle à 3 plots (rond, carré, triangle) | 1 | noir | Ø 124 × 9 mm |
| Flocons (les points) | 13 | blancs | 42 mm, 4 mm d'épaisseur |
| Boîte ronde | 1 | blanche | Ø 128 × 66 mm |

Chaque bonhomme a un trou dessous et un plot dessus. Son corps a la forme de son trou, ses yeux ont la forme de son plot : tout se voit sans retourner la pièce. Le socle sert de couvercle à la boîte, et la boîte ouverte sert de pioche.

![Trois blocs](images/zebrotem_blocs.png)
![Les mêmes, retournés](images/zebrotem_dessous.png)
![La boîte et son couvercle](images/zebrotem_boite.png)

Le noir et le blanc peuvent être remplacés par deux autres couleurs, pourvu qu'elles se distinguent bien.

## Imprimer

Réglages : buse de 0,4 mm, couches de 0,2 mm, 3 parois, remplissage 15 %, **sans supports, sans bordure**, couture à l'arrière (le visage est devant). Toutes les pièces se posent à plat, telles quelles, **sans les tourner** : si le logiciel range le plateau tout seul, coupez la rotation automatique.

### Plateau de 256 mm : 5 impressions

| Ordre | Fichier | Contenu | Couleur | PLA | Durée |
|---|---|---|---|---|---|
| 1 | `stl/zebrotem_essai_x3.stl` | essai : 3 vrais blocs | noir | 20 g | 49 min |
| 2 | `stl/zebrotem_essai_blanc.stl` | essai : 1 vrai bloc | blanc | 7 g | 19 min |
| 3 | `stl/zebrotem_plateau_noir.stl` | 6 blocs et le socle | noir | 72 g | 2 h 26 |
| 4 | `stl/zebrotem_plateau_blanc.stl` | 8 blocs et les 13 flocons | blanc | 88 g | 3 h 38 |
| 5 | `stl/zebrotem_boite.stl` | la boîte | blanc | 70 g | 1 h 46 |
| | **Total** | | noir 92 g, blanc 165 g | **257 g** | **8 h 59** |

Poids et durées donnés par ElegooSlicer pour une Elegoo Centauri Carbon 2, avec des vitesses douces. Ils changent selon la machine.

![Les deux grands plateaux](images/zebrotem_plateaux.png)

### Plateau plus petit : pièce par pièce

Le dossier `stl/pieces/` contient chaque pièce seule :

- les 9 blocs `bloc_trou_..._plot_...stl` : chacun **une fois dans chaque couleur** ;
- `socle.stl` : 1 fois ;
- `flocon.stl` : 13 fois ;
- `boite.stl` : 1 fois (il faut 129 mm de large).

### Commencer par les essais

Les blocs d'essai font partie du jeu : rien n'est jeté s'ils sont bons. Bloc en main, vérifiez que :

1. chaque bloc descend tout seul sur le bon plot et se pose à plat, sans forcer, sans fente visible ;
2. il se retire avec deux doigts, sans coincer ;
3. un mauvais bloc refuse d'entrer et reste perché ;
4. le bloc blanc va sur un bloc noir, et un bloc noir va sur lui (deux filaments différents).

Trop serré ou trop lâche : changez `JEU` en haut de `modeles/zebrotem.py` et relancez le script.

## Modifier le jeu

Les pièces sont dessinées en code, avec [CadQuery](https://github.com/CadQuery/cadquery). Toutes les cotes sont en haut du fichier.

```
pip install cadquery numpy
python modeles/zebrotem.py --verifier     # contrôle des emboîtements par le calcul
python modeles/zebrotem.py                # refait les 5 plateaux dans stl/
python outils/simuler_zebrotem.py         # joue 20 000 parties par ligne pour tester la règle
```

Ce que dit la simulation : 9 à 11 minutes à 2 joueurs, 10 à 13 à 3, 12 à 16 à 4 (estimation à 15 à 20 secondes par tour), aucun blocage et aucune partie sans fin, et commencer n'avantage pas. Elle ne dit pas si le jeu est amusant : ça, ce sont les enfants qui le diront.

## Sécurité

- À partir de 5 ans. **Pas pour un enfant qui met encore tout à la bouche.** Aucune pièce n'entre dans le gabarit « petites pièces » des normes de jouets (Ø 31,7 mm) : il faut un trou rond de 34 mm pour faire passer un bloc, et de 37 mm pour un flocon. Mais c'est un objet fait maison, pas un jouet certifié.
- Un bloc fendu ou ébréché va à la poubelle : le PLA cassé peut couper.
- Lavage à l'eau tiède et au savon. Pas de lave-vaisselle, pas de radiateur, pas de voiture au soleil.

## D'où vient l'idée

Les blocs qui s'emboîtent par leur forme existent depuis longtemps dans les jouets d'éveil. Ce qui est propre à Zébrotem, à ma connaissance, c'est la règle : la forme du plot décide de ce qu'on a le droit de poser, les couleurs alternent, chacun a des blocs en main et on fait la course au 4e étage. Si vous connaissez un jeu qui fait déjà ça, dites-le-moi.

## Licence

- **Le jeu** (fichiers STL, règle, images, vidéo, PDF) : [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Vous pouvez l'imprimer, le modifier et le partager, même pour vendre, en citant l'auteur : « Zébrotem, par SnowDiablo ».
- **Les programmes** (`modeles/`, `outils/`) : [MIT](LICENSES/MIT.txt).

Un jeu de SnowDiablo, dessiné avec Claude.

## In English

Zébrotem is a 3D-printable board game for 2 to 4 children aged 5 to 9, with no reading needed. Each block has a hole underneath and a stud on top (circle, square or triangle). A block only fits on a stud that matches its hole, and colours must alternate floor by floor. On your turn you draw up to 3 blocks and place one; whoever places the 4th floor of a totem wins a snowflake token, and the first player with 4 tokens wins. Two PLA colours, one colour per plate, no supports. First test print done (3 black blocks): they stack perfectly. Keep the faces toward the front of the plate and do not let the slicer rotate the parts, or the seam lands on the faces. No piece fits the 31.7 mm small-parts gauge: a block needs a 34 mm round hole to pass, a snowflake 37 mm. Game files are CC BY 4.0, scripts are MIT.
