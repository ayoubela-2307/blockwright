# mcbuild — skill open source pour que Claude construise de beaux builds Minecraft

Date : 2026-12-09 · Statut : brouillon, en attente de validation

## Intention

Pouvoir demander à Claude n'importe quel build Minecraft, **très précis**
(« tour de 30 blocs en deepslate avec escalier en colimaçon ») ou **vague**
(« un petit village de pêcheurs »), et obtenir un résultat **beau**, comparable
au travail de bons builders, livré en fichiers prêts à coller dans le jeu.

Le tout est publié comme **skill open source pour la communauté Minecraft** :
n'importe qui doit pouvoir l'installer et l'utiliser avec Claude.

Point de départ : `mcbuild.py` existe déjà (pose de blocs `set/fill/walls/hollow`,
export `.schem` Sponge v2, `.litematic` v6, `.nbt` structure vanilla, validés par
des lecteurs indépendants). Aujourd'hui Claude construit **à l'aveugle** et
uniquement avec des pavés : c'est la cause principale des builds « boîtes ».

## Objectifs

1. **Voir pour corriger** : Claude rend son build en images, les regarde,
   critique selon une grille et corrige avant de livrer.
2. **Outils de builder** au-dessus de `set/fill` : formes, toits, éléments
   d'architecture, végétation, terrain, dégradés de textures, symétries.
3. **Savoir-faire écrit** : principes des bons builders, styles et palettes
   prêts à l'emploi, recettes par type de structure, aide-mémoire des états de blocs.
4. **Méthode de travail** dans le `SKILL.md` : de la demande (précise ou vague)
   au fichier, avec au moins une passe d'autocritique sur rendu.
5. **Distribution** : dépôt GitHub public, installable dans Claude Code et
   sur claude.ai, README en anglais avec images avant/après.

## Non-objectifs (v1)

- Minecraft Bedrock (`.mcstructure`) — Java uniquement.
- Contenu des blocs-entités (coffres remplis, texte des panneaux, bannières à motifs)
  et entités (cadres, armor stands).
- Construire en direct dans un monde (bot, RCON, mod).
- Un mod ou un plugin Minecraft.

## Anti-objectifs (échec même si « ça marche »)

- Le look « build d'IA » : murs plats d'une seule matière, boîtes, toits plats,
  pas de profondeur, proportions bancales.
- Une installation lourde (librairies, compilation) qui rebute la communauté.
- Distribuer des fichiers de Mojang (textures du jeu, jar).
- Des orientations ou connexions de blocs fausses (escaliers à l'envers,
  vitres non reliées) qui obligent l'utilisateur à corriger à la main.

## Contraintes

- **Python 3.8+, bibliothèque standard uniquement** pour tout le cœur, rendu
  compris (décodage et encodage PNG à la main via `zlib`). Pillow/numpy
  peuvent accélérer s'ils sont présents, jamais obligatoires.
- Doit tourner dans Claude Code (Windows, macOS, Linux) **et** dans le bac à
  sable de claude.ai, sans accès réseau supposé.
- Le rendu d'un build moyen (≈ 50×40×50) doit prendre au plus quelques
  dizaines de secondes en pur Python.
- Licences : code sous **MIT** ; textures par défaut sous leur propre licence,
  dans un dossier séparé avec attribution (voir ci-dessous).

## Approches envisagées pour le rendu

| | Approche | Pour | Contre |
|---|---|---|---|
| A | Couleur moyenne par bloc, pur Python | Zéro install, partout, légal | Peu fidèle au jeu |
| B | Vraies textures lues dans le jar du joueur | Fidèle | Il faut le jeu + librairies ; pas sur claude.ai |
| C | Visionneuse 3D HTML | Agréable pour l'humain | Claude la voit mal, autocorrection peu fiable |

**Choix de l'utilisateur : A + B.** Par défaut, rendu texturé avec un **pack
de ressources communautaire sous licence libre, embarqué** dans le dépôt.
Si l'utilisateur le veut, il indique **son propre dossier ou zip de pack**
(ou son jar Minecraft), qui remplace le pack par défaut, texture par texture.

Pack par défaut retenu : **Pixel Perfection CE** (continuation communautaire de
Pixel Perfection de XSSheep, mise à jour pour les versions récentes),
**CC BY-SA 4.0**. Le share-alike ne s'applique qu'aux textures : elles vivent
dans `textures/default/` avec leur LICENSE et une attribution ; le code reste MIT.
Pour un bloc absent du pack, on retombe sur une couleur de secours tirée d'une
table embarquée.

La visionneuse HTML (C) est une piste pour plus tard, pas dans la v1.

## Conception

### 1. Cœur (existant, à étendre)

- `Build` : grille clairsemée position → état de bloc (déjà là).
- Exports `.schem` / `.litematic` / `.nbt` (déjà là, validés).
- **Ajout : import** des trois formats, pour qu'un utilisateur puisse donner
  un build existant à retoucher ou à agrandir. *(Proposition de Claude.)*
- **Ajout : transformations** rotation 90°/180°/270°, miroir, copie, avec
  **mise à jour des états** (`facing`, `axis`, `shape`, `hinge`, etc.).

### 2. Boîte à outils du builder

- Formes : ligne/courbe de Bézier, cylindre, cône, sphère, ellipsoïde, dôme,
  arche, tore, polygone extrudé ; pleines ou creuses.
- **Matériaux à dégradé** : un « matériau » est une liste pondérée de blocs
  (ex. pierre taillée / pierre fissurée / andésite) appliquée avec du bruit et
  éventuellement un gradient vertical (plus sombre en bas, mousse au pied).
- Toits : pignon, croupe, mansarde, conique, en escaliers/dalles avec débord.
- Éléments : colonnes, poutres apparentes, fenêtres encastrées avec appui
  et volets, portes, balcons, cheminées, corniches.
- **États automatiques** : escaliers orientés et coins (`shape`), vitres,
  barrières, murets et barreaux reliés à leurs voisins, portes et lits en deux
  moitiés — calculés à la sauvegarde pour éviter les erreurs à la main.
- Nature : arbres organiques (tronc, branches, feuillage en blobs) de
  plusieurs essences, rochers, buissons, terrain par carte de hauteur
  (collines, berges, chemins), eau.
- Composition : placer des sous-builds, symétrie, répétition, alignement sur
  un chemin.

### 3. Rendu

- Entrée : un `Build`. Sortie : PNG.
- Vues : 3/4 isométrique depuis les 4 coins, face, côté, dessus, et **coupes**
  (tranche horizontale ou verticale) pour vérifier l'intérieur.
- Géométrie : cubes pleins texturés, plus des **modèles simplifiés** pour
  dalles, escaliers, barrières/murets/vitres, portes, trappes, lanternes,
  torches, plantes en croix. Ombrage par face (dessus clair, côtés plus
  sombres) et occlusion simple.
- Textures : table bloc → textures par face (dessus/côté/bas), avec des règles
  génériques (`*_stairs`/`*_slab` → matériau de base ; `*_log` → `_top`/côté)
  et des exceptions listées à la main pour les blocs de construction courants.
- Source des textures, par ordre de priorité : pack de l'utilisateur
  (dossier, zip ou jar), puis pack par défaut, puis couleur de secours.

### 4. Savoir-faire (fichiers de référence du skill)

- `principles.md` : profondeur et retraits, dégradés, proportions, silhouette
  et toits, détails à l'échelle, contraste, intégration au terrain.
- `styles/` : médiéval, fantasy, japonais, nordique, méditerranéen, moderne,
  steampunk… chacun avec palette, formes de toits, proportions, détails typiques.
- `recipes/` : maison, tour, château, pont, port, ferme, temple, village,
  arbre géant, statue/sculpture.
- `block-states.md` : aide-mémoire des propriétés et orientations utiles.
- `critique-checklist.md` : la grille que Claude applique à chaque rendu.

### 5. Méthode (SKILL.md)

1. Comprendre la demande. Si elle est vague, choisir style, échelle et
   palette soi-même et l'annoncer en une ligne ; si elle est précise, suivre
   les mesures à la lettre.
2. Écrire un script de build avec la boîte à outils.
3. Rendre, regarder, critiquer avec la grille, corriger. **Au moins une
   passe de correction** avant livraison.
4. Exporter les trois formats et montrer les rendus finaux à l'utilisateur
   avec les instructions d'import.

### 5 bis. Deux modes proposés à l'utilisateur *(décidé par l'utilisateur)*

Au début d'une demande, Claude propose les deux modes, recommande celui qui
convient à la taille du build, et **l'utilisateur choisit** :

- **Mode direct** : Claude fait tout seul dans la conversation (script →
  rendu → autocritique → correction). Plus rapide et moins coûteux ; idéal
  pour une structure unique (maison, tour, pont).
- **Mode sous-agents** : Claude découpe le build (ex. village : un
  sous-agent par bâtiment, un pour le terrain et les chemins), assemble les
  morceaux, puis un **sous-agent critique indépendant** juge les rendus avec
  la grille avant livraison. Plus rigoureux, meilleur pour les gros builds,
  plus long et plus coûteux.

Le mode sous-agents demande un environnement qui sait lancer des sous-agents
(Claude Code). Ailleurs (claude.ai), Claude le signale et passe en mode
direct. Pour que les morceaux s'assemblent, chaque sous-agent reçoit sa zone
(coordonnées, taille), le style et la palette communs, et rend un `Build`
que Claude colle avec `paste`.

### 6. Distribution

- Format standard des Agent Skills : dossier avec `SKILL.md`, `scripts/`,
  `references/`, `textures/default/`.
- Dépôt GitHub public, README en anglais (installation Claude Code et
  claude.ai, galerie avant/après, licences), CHANGELOG.
- Exemples livrés : quelques builds de démonstration avec leurs scripts et rendus.
- Tests automatiques : relecture des trois formats, transformations
  d'états, rendu d'une scène de référence.

## Critères de réussite

- Une série de demandes test, précises et vagues (maison, tour, château,
  village de pêcheurs, arbre géant, pont…), donne des rendus que
  l'utilisateur juge beaux, sans le look « boîtes ».
- Aucun bloc mal orienté ou mal relié dans ces exemples.
- Installation en quelques minutes, sans rien d'autre que Python.

## Laissé au builder

- Découpage exact en modules et API détaillée de la boîte à outils.
- Algorithme de rendu (peintre isométrique, z-buffer…) tant qu'il tient les
  temps ci-dessus.
- Liste précise des blocs avec modèle simplifié et des exceptions de textures.
- Ordre d'écriture des styles et recettes.

## Décisions prises après relecture (calls de Claude, à vérifier)

- **Langue** : tout en anglais (SKILL.md, références, code, commentaires,
  messages) puisque la cible est la communauté. `mcbuild.py` sera traduit.
- **Cible principale : Claude Code**, où Claude peut lire ses PNG. claude.ai
  est supporté au mieux : même skill, mais l'autocritique sur rendu dépend de
  la capacité de Claude à afficher les images dans le bac à sable ; sinon
  livraison sans boucle visuelle. On n'embarque que les textures utiles aux
  blocs de construction (≈ 1 Mo), pour rester sous les limites d'upload.
- **Budget de rendu par passe** (pas par vue) : par défaut 2 vues 3/4
  opposées en basse résolution, plus une coupe si l'intérieur compte ; les
  autres vues à la demande. Cible : une passe en moins de 30 s pour 50×40×50.
- **Version** *(décidé par l'utilisateur)* : on vise **la version Java
  stable la plus récente** par défaut. Couverture des blocs jusqu'à cette
  version ; DataVersion choisissable par préréglage pour les versions plus
  anciennes. Si le pack par défaut ne couvre pas les blocs les plus récents,
  ceux-ci tombent sur la couleur de secours. L'import accepte les fichiers plus
  récents en gardant les noms de blocs tels quels.
- **Seuil de la v1** : 4 styles (médiéval, fantasy, japonais, moderne),
  5 recettes (maison, tour, château, pont, arbre géant), nature de base
  (arbres, rochers, terrain), import et transformations. Le reste viendra
  après publication.
- **Validation** : liste fixe de 8 demandes test (4 précises, 4 vagues) ;
  Claude passe la grille d'autocritique, puis l'utilisateur juge les rendus.
  Ces builds forment la galerie du README.

## Questions encore ouvertes

- Nom du projet et du dépôt, compte GitHub qui l'héberge.
