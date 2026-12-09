# FileFinder - L2 Projet Python

Équipe :
- RABIA CHERIF, Iyed, 20265918
- CHERTOUK, Laeticia, 20265871
- MECEDDED, Asma, 20265575
- MEDJBER, Lylia, 20255973

## 1. FileFinder

FileFinder est un moteur de recherche de fichiers qui s'utilise dans le terminal.
On choisit un dossier, et le programme retrouve les fichiers selon leur **nom**
(avec jokers `*` et `?`), leur **extension**, leur **taille**, leur **date** de modification
ou leur **contenu** (fichiers `.txt`, `.pdf`, `.docx` et `.xlsx`), avec les passages trouvés surlignés.
Un **index** peut être construit pour accélérer les recherches : il ne change jamais
les résultats, il les rend seulement plus rapides.

## 2. Installation

Il faut **Python 3.10 ou plus récent**. Depuis le dossier du projet :

```bash
python -m venv .venv                 # facultatif : un environnement isolé
source .venv/bin/activate            # Windows : .venv\Scripts\activate
pip install -e .
```

`pip install -e .` installe les dépendances listées dans `pyproject.toml` :

- `pymupdf` : lire le texte des fichiers PDF ;
- `rich` : affichage en couleurs dans le terminal (tableaux, encadrés, surlignage) ;
- `python-docx` : lire les fichiers Word (`.docx`) ;
- `openpyxl` : lire les fichiers Excel (`.xlsx`).
- `matplotlib` : dessiner les graphiques du benchmark.

Le programme fonctionne sous Linux, Windows et macOS : les chemins sont gérés avec
`pathlib`, et l'index du contenu utilise `sqlite3`, inclus dans Python.

## 3. Utilisation

### a. Menu interactif

Lancer le programme **sans argument** ouvre un menu, pratique quand on ne connaît pas les options :

```bash
python scanner.py
```

Au premier lancement, un court tutoriel s'affiche. L'en-tête du menu rappelle le dossier
courant et l'état de son index (« Index : oui (contenu : oui) » ou « Index : non »).
Les entrées :

| N° | Entrée |
|---|---|
| 1 | Rechercher par nom (jokers `*` et `?`) |
| 2 | Rechercher dans le contenu |
| 3 | Phrase exacte |
| 4 | Requête (ET / OU / NON) |
| 5 | Rechercher avec une regex |
| 6 | Filtrer (extension, taille, date) |
| 7 | Trouver les doublons |
| 8 | Statistiques du dossier |
| 9 | Mode libre (on tape des options comme en ligne de commande) |
| 10 | Changer de dossier |
| 11 | Mettre à jour l'index |
| 12 | Revoir le tutoriel |
| 0 | Quitter |

Le dernier dossier utilisé est retenu dans `~/.filefinder/config.json`.

### b. Ligne de commande

```bash
python scanner.py DOSSIER [options]
```

| Option | Rôle | Exemple |
|---|---|---|
| `DOSSIER` | Dossier à parcourir (sous-dossiers compris) | `python scanner.py exemples` |
| `-h`, `--help` | Afficher l'aide | `python scanner.py --help` |
| `--extension EXT [EXT ...]` | Garder une ou plusieurs extensions | `--extension .txt .pdf` |
| `--nom TEXTE` | Texte dans le nom du fichier ; jokers `*` et `?` acceptés | `--nom "td_*"` |
| `--exact` | Avec `--nom` : nom complet, extension comprise | `--nom cours.txt --exact` |
| `--taille-min N` | Taille minimale en octets (incluse) | `--taille-min 500` |
| `--taille-max N` | Taille maximale en octets (incluse) | `--taille-max 2000` |
| `--apres AAAA-MM-JJ` | Modifié ce jour-là ou après | `--apres 2026-11-01` |
| `--avant AAAA-MM-JJ` | Modifié ce jour-là ou avant | `--avant 2026-12-31` |
| `--contenu TEXTE` | Texte à chercher dans les fichiers | `--contenu pointeur` |
| `--phrase TEXTE` | Mots qui se suivent, dans cet ordre | `--phrase "liste chaînée"` |
| `--requete EXPR` | Requête avec `ET`, `OU`, `NON` et parenthèses | `--requete "python ET NON pointeur"` |
| `--regex EXPR` | Expression régulière dans le contenu (majuscules respectées) | `--regex "TD \d+"` |
| `--doublons` | Fichiers au contenu exactement identique | `--doublons` |
| `--stats` | Statistiques des fichiers (nombre, tailles, extensions) | `--stats` |
| `--indexer` | Construire l'index du dossier | `--indexer` |
| `--reindexer` | Supprimer l'index du dossier et le reconstruire | `--reindexer` |

Quelques règles :
- Les filtres (`--extension`, `--nom`, tailles, dates) se combinent entre eux et avec un mode de recherche.
- `--contenu`, `--phrase`, `--requete`, `--regex`, `--doublons` et `--stats` sont exclusifs : un seul à la fois.
- La recherche de texte ignore les majuscules et les accents : `eleve` trouve « Élève ».
  Elle cherche aussi à l'intérieur des mots : `ointe` trouve « pointeur ».
- Dans un terminal, les résultats s'affichent en couleurs (tableaux, passages surlignés avec leur ligne,
  page ou cellule). Redirigés vers un fichier ou un autre programme, ils s'écrivent un chemin par ligne.
- La dernière ligne donne le nombre de fichiers, la méthode et le temps,
  par exemple `3 fichier(s) trouvé(s) (via l'index, 0,00 s)`.

Exemples sur le dossier `exemples/` fourni :

```bash
# Nom avec jokers : le nom ENTIER doit correspondre au motif
python scanner.py exemples --nom "td_*"
#   -> exemples/td_recursivite.pdf

# Nom + extension
python scanner.py exemples --nom "cours_*" --extension .txt
#   -> cours_algo.txt, cours_langage_c.txt, cours_python.txt

# Taille et date
python scanner.py exemples --taille-min 500 --apres 2026-11-01
#   -> les fichiers d'au moins 500 octets modifiés depuis le 1er novembre 2026

# Contenu, sans tenir compte des accents ni des majuscules
python scanner.py exemples --contenu eleve
#   -> exemples/archives/notes_eleves_latin1.txt (qui contient « élève »)

# Faute de frappe : une suggestion est proposée
python scanner.py exemples --contenu pyhton
#   -> 0 fichier, puis : Vouliez-vous dire : « Python » ?

# Phrase exacte : les mots doivent se suivre, dans cet ordre
python scanner.py exemples --phrase "liste chaînée"
#   -> 4 fichiers, dont td_recursivite.pdf (page 3)

# Requête logique
python scanner.py exemples --requete "python ET (liste OU pointeur)"
#   -> notes_eleves_latin1.txt, cours_python.txt, resume_python.pdf

# Expression régulière
python scanner.py exemples --regex "Exercice \d"
#   -> exemples/td_recursivite.pdf, avec ses 3 exercices surlignés

# Doublons et statistiques
python scanner.py exemples --doublons
#   -> un groupe de 4 fichiers identiques (ici des fichiers vides)
python scanner.py exemples --stats
#   -> 11 fichiers, 3 extensions (.txt, .pdf, .md), 4 fichiers vides

# Index
python scanner.py exemples --indexer      # -> Index créé : 11 fichiers
python scanner.py exemples --reindexer    # -> Index recréé : 11 fichiers
```

### c. L'index

Sans index, chaque recherche reparcourt tout le dossier, et relit tous les fichiers
pour une recherche dans le contenu. L'index fait ce travail **une seule fois** :

- `--indexer` (ou l'entrée 11 du menu) parcourt le dossier et range les informations
  dans le dossier `index/`, à la racine du projet (jamais dans le dossier indexé) :
  - `index/<nom du dossier>_<6 caractères>.json` : chemin, taille, date et extension
    de chaque fichier ;
  - `index/<nom du dossier>_<6 caractères>.db` : une base **SQLite FTS5** qui contient
    le texte de chaque fichier, pour retrouver très vite les fichiers qui contiennent un mot.
- Ensuite, l'index est utilisé **automatiquement** s'il existe : la dernière ligne
  affiche alors « via l'index » au lieu de « sans index ».
- Les résultats sont **identiques** avec ou sans index. Pour le contenu, l'index
  donne seulement la liste des fichiers candidats, que l'on relit ensuite comme
  sans index, d'où les mêmes passages surlignés.
- Dans le menu, l'index chargé reste en mémoire entre deux recherches.
- Si des fichiers ont été ajoutés, modifiés ou supprimés, relancer `--reindexer`.
- `--regex` relit toujours les fichiers, sans index.

## 4. Structure du projet

```
FileFinder/
├── scanner.py                  point d'entrée : python scanner.py
├── pyproject.toml              nom du projet, version de Python, dépendances
├── filefinder/
│   ├── __init__.py             le package
│   ├── cli.py                  options de la ligne de commande, choix avec ou sans index
│   ├── menu.py                 menu interactif et tutoriel
│   ├── parcours.py             liste les fichiers d'un dossier et de ses sous-dossiers
│   ├── filtres.py              filtres extension, nom, taille, date (classe abstraite Filtre)
│   ├── motifs.py               jokers * et ? dans les noms, expressions régulières
│   ├── contenu.py              recherche de texte et de phrase dans le contenu des fichiers
│   ├── requetes.py             requêtes ET / OU / NON avec parenthèses
│   ├── doublons.py             fichiers au contenu identique
│   ├── stats.py                statistiques (nombre, tailles, extensions, plus gros fichiers)
│   ├── normalisation.py        texte sans majuscules ni accents
│   ├── suggestions.py          « Vouliez-vous dire » (distance de Levenshtein)
│   ├── modeles.py              classes Fragment (morceau de texte + position) et Resultat
│   ├── affichage.py            affichage en couleurs avec Rich, surlignage des passages
│   ├── lecteurs/
│   │   ├── __init__.py         regroupe les lecteurs
│   │   ├── base.py             classe abstraite Lecteur
│   │   ├── texte.py            fichiers .txt (une ligne = un fragment)
│   │   ├── pdf.py              fichiers .pdf (une page = un fragment)
│   │   ├── docx.py             fichiers Word .docx (un paragraphe = un fragment)
│   │   └── excel.py            fichiers Excel .xlsx (une cellule = un fragment)
│   └── index/
│       ├── __init__.py         regroupe les classes de l'index
│       ├── table_fichiers.py   table des fichiers : un numéro par fichier
│       ├── index_extension.py  extension -> numéros des fichiers
│       ├── index_ordonne.py    listes triées (taille, date) et recherche par intervalle (bisect)
│       ├── moteur_index.py     construit l'index et combine les critères de recherche
│       ├── stockage.py         sauvegarde et chargement en JSON, cache en mémoire
│       └── index_contenu.py    index du contenu avec SQLite FTS5
├── benchmark/
│   ├── __init__.py             le package du benchmark
│   ├── benchmark.py            mesure les temps avec et sans index, dessine les graphiques
│   ├── filtres.png             graphique : 10 recherches par filtres
│   └── contenu.png             graphique : temps cumulé de --contenu
└── exemples/                   petit dossier de démonstration (voir section 6)
```

## 5. Benchmark

```bash
python -m benchmark.benchmark
```

Le script crée des faux fichiers `.txt` dans un dossier temporaire, avec des tailles,
des dates et des textes variés (toujours les mêmes grâce à `random.seed(42)`).
Il compare ensuite la méthode sans index et la méthode avec index, en vérifiant
qu'elles trouvent exactement les mêmes fichiers. Tout est supprimé à la fin.
Il dure environ 15 secondes.

- **Filtres** : 10 recherches par extension, taille et date, sur 1 000, 10 000 et 50 000 fichiers.
  Sans index : un parcours du dossier par recherche. Avec index : un seul parcours
  pour construire l'index, puis 10 recherches en mémoire.
- **Contenu** : la recherche d'un mot rare sur 10 000 fichiers. Sans index, tous les fichiers
  sont relus à chaque recherche. Avec index, on construit d'abord la base FTS5, puis on relit
  seulement les fichiers candidats.

![10 recherches par filtres](benchmark/filtres.png)

![Temps cumulé de --contenu](benchmark/contenu.png)

Chiffres obtenus (ils varient un peu d'une machine et d'un lancement à l'autre) :

| Mesure | Sans index | Avec index | Gain |
|---|---:|---:|---:|
| 10 recherches par filtres, 50 000 fichiers (construction comprise) | 4,05 s | 0,94 s | × 4,3 |
| 1 recherche dans le contenu, 10 000 fichiers | 0,68 s | 0,020 s | × 35 |
| Construction de l'index du contenu, 10 000 fichiers | | 0,77 s | |

L'index du contenu est **rentable dès 2 recherches** : sa construction est vite rattrapée.

## 6. Données d'exemple

Le dossier `exemples/` sert à essayer toutes les recherches :

| Fichier | Contenu et intérêt |
|---|---|
| `cours_algo.txt` | cours d'algorithmique (récursivité, listes chaînées) |
| `cours_langage_c.txt` | cours de C sur les pointeurs |
| `cours_python.txt` | cours de Python |
| `resume_python.pdf` | résumé Python sur 2 pages : recherche dans un PDF |
| `td_recursivite.pdf` | TD de 3 pages avec 3 exercices : positions par page, regex « Exercice \d » |
| `rapport_casse.pdf` | PDF abîmé : il est ignoré sans faire planter le programme |
| `cours.txt`, `notes.md` | fichiers vides : statistiques, doublons |
| `archives/notes_eleves_latin1.txt` | notes d'élèves encodées en latin-1 (et non en UTF-8) : accents bien lus |
| `archives/ancien.txt`, `archives/ancien_rapport.txt` | fichiers vides dans un sous-dossier : recherche récursive, doublons |

## 7. Membres et contributions

| Membre | Contributions | Fichiers |
|---|---|---|
| Iyed | Architecture de base en programmation orientée objet (classes abstraites et polymorphisme : filtres, lecteurs, classes de résultat et de fragment), parcours des dossiers, ligne de commande, partie index, benchmark | `scanner.py`, `filefinder/cli.py`, `filefinder/parcours.py`, `filefinder/filtres.py`, `filefinder/modeles.py`, `filefinder/lecteurs/base.py`, `filefinder/index/` (`table_fichiers.py`, `index_extension.py`, `index_ordonne.py`, `moteur_index.py`, `stockage.py`, `index_contenu.py`), `benchmark/benchmark.py` |
| Asma | Recherche dans le contenu, affichage avec Rich, langage de requêtes ET / OU / NON, détection des doublons, statistiques | `filefinder/contenu.py`, `filefinder/affichage.py`, `filefinder/requetes.py`, `filefinder/doublons.py`, `filefinder/stats.py` |
| Laeticia | Jokers `*` et `?`, expressions régulières, menu interactif, lecteurs Word et Excel | `filefinder/motifs.py`, `filefinder/menu.py`, `filefinder/lecteurs/docx.py`, `filefinder/lecteurs/excel.py` |
| Lylia | Lecteurs PDF et texte, normalisation (accents, majuscules), suggestions « Vouliez-vous dire » (distance de Levenshtein) | `filefinder/lecteurs/pdf.py`, `filefinder/lecteurs/texte.py`, `filefinder/normalisation.py`, `filefinder/suggestions.py` |


## 8. Limites et pistes d'amélioration

Limites actuelles, et pistes d'amélioration pour le futur :

- **Mise à jour automatique de l'index** : aujourd'hui, si des fichiers
  sont ajoutés, modifiés ou supprimés, il faut relancer `--reindexer`
  (ou l'entrée 11 du menu). Piste : comparer les dates de modification
  et relire seulement les fichiers changés.
- **Chemins Windows** : sous WSL, un chemin comme `C:\Users\...` n'est
  pas converti automatiquement ; il faut écrire `/mnt/c/Users/...`.
  Piste : convertir ces chemins automatiquement.
- **Dossier par défaut** : la ligne de commande demande toujours un
  dossier ; au premier lancement, le menu utilise le dossier courant,
  puis il reprend le dernier dossier utilisé.
- **Regex** : `--regex` n'utilise pas l'index et relit toujours les
  fichiers, car l'index range des mots entiers et une regex peut
  décrire n'importe quel motif.
- **Formats** : seuls .txt, .pdf, .docx et .xlsx sont lus ; les autres
  fichiers sont trouvés par nom, extension, taille et date seulement.