# FileFinder - L2 Projet Python

Équipe :
- RABIA CHERIF, Iyed, 20265918
- CHERTOUK, Laeticia, 20265871
- MECEDDED, Asma, 20265575
- MEDJBER, Lylia, 20255973

FileFinder est un moteur de recherche de fichiers en terminal : on choisit un dossier,
des critères, et le programme affiche les fichiers qui correspondent.

## Version 2 : consolider la base

La V1 posait les premières briques. La V2 rend cette base solide et extensible,
avant d'ajouter de nouvelles fonctionnalités.

**Architecture orientée objet**
- Les filtres (extension, nom, taille, date) héritent d'une classe commune `Filtre`.
- Les lecteurs de fichiers (texte, PDF) héritent d'une classe commune `Lecteur`.
- Les données manipulées ont leurs propres classes : `Fragment` (un morceau de texte
  et sa position) et `Resultat` (un fichier trouvé et ses passages).
- Ajouter un nouveau filtre ou un nouveau format ne demande pas de modifier le reste du code.

**Ligne de commande**
- Tous les filtres sont maintenant utilisables depuis le terminal.
- Plusieurs extensions peuvent être données à la fois.

**Robustesse**
- Un fichier illisible ou mal encodé ne fait plus planter le programme.
- Une saisie incorrecte affiche un message d'erreur clair.

**Tests**
- Plus de cas couverts, organisés selon la même structure que le code.

Prochaine étape : la recherche dans le contenu des fichiers, puis un index.

## Installation

Python 3.10 ou plus.

    pip install -e ".[dev]"

## Utilisation

    python scanner.py                       # sans argument : menu interactif
    python scanner.py DOSSIER [options]     # en une ligne

Sans argument, un menu numéroté propose toutes les recherches, un tutoriel
(montré au premier lancement) et la mise à jour de l'index. Le dernier dossier
choisi est retenu dans `~/.filefinder/config.json`.

Exemples :

    python scanner.py exemples --extension .txt .md
    python scanner.py exemples --nom cours
    python scanner.py exemples --nom "td_*.pdf"        # jokers : * = n'importe quoi, ? = un caractère
    python scanner.py exemples --taille-min 100 --apres 2026-01-01

`--nom` cherche un morceau du nom ; avec `*` ou `?`, c'est le nom entier qui doit
correspondre au motif (sans tenir compte des majuscules). Mettre le motif entre
guillemets pour que le terminal ne l'interprète pas.

Formats lus dans le contenu (`--contenu`, `--regex`, `--requete`) : `.txt`, `.pdf`,
`.docx` (un passage par paragraphe) et `.xlsx` (un passage par cellule).
Un fichier abîmé est ignoré.

### Expressions régulières

    python scanner.py exemples --regex "Exercice \d"
    python scanner.py exemples --regex "^TD [0-9]+" --extension .pdf

La casse est respectée (`td` ne trouve pas `TD`). `^` et `$` marquent le début
et la fin de chaque ligne. Une expression invalide donne un message clair,
par exemple « parenthèse non fermée ».

### Requêtes, doublons, statistiques

    python scanner.py exemples --requete "python ET (liste OU pointeur)"
    python scanner.py exemples --requete "python ET NON pointeur"
    python scanner.py exemples --doublons
    python scanner.py exemples --stats --extension .txt

- `--requete` : recherche dans le contenu avec `ET`, `OU`, `NON` (en majuscules)
  et des parenthèses. Priorité : `NON`, puis `ET`, puis `OU`.
- `--doublons` : fichiers au contenu identique (même taille, puis même empreinte SHA-256).
- `--stats` : nombre de fichiers, taille totale, répartition par extension,
  plus gros fichiers, fichiers vides, fichier le plus récent.

`--contenu`, `--regex`, `--requete`, `--doublons` et `--stats` s'excluent : un seul à la fois.
Les filtres (`--extension`, `--nom`, `--taille-*`, `--apres`, `--avant`) s'appliquent
avant, sur les fichiers concernés.

### Index

Pour aller plus vite sur un gros dossier, on peut construire un index une fois :

    python scanner.py exemples --indexer      # construit et sauvegarde l'index
    python scanner.py exemples --reindexer    # supprime l'index et le reconstruit

L'index est rangé dans `index/`, à la racine du projet (un fichier JSON par dossier,
`<nom du dossier>_<6 caractères du md5 du chemin>.json`), jamais dans le dossier indexé.
Ensuite, les recherches par extension, taille, date et nom (jokers compris)
l'utilisent automatiquement, ainsi que `--stats` et `--doublons` (pour obtenir la liste
des fichiers) ; `--contenu`, `--regex` et `--requete`, qui lisent le contenu,
ne l'utilisent pas encore. La dernière ligne indique la méthode
et le temps, par exemple « 3 fichier(s) trouvé(s) (via l'index, 0,01 s) »
(hors terminal, cette ligne part sur la sortie d'erreur).

**L'index n'est pas mis à jour tout seul** : un fichier ajouté, supprimé ou modifié
après `--indexer` n'est pris en compte qu'après `--reindexer`
(ou l'entrée « Mettre à jour l'index » du menu).

Lancer les tests :

    python -m pytest

## Benchmark

Compare la recherche avec l'index en mémoire (`filefinder/index/`) et la méthode
sans index (parcours du disque + filtres à chaque recherche) :

    python -m benchmark.benchmark_index                      # faux fichiers : N = 1 000, 10 000, 50 000
    python -m benchmark.benchmark_index --dossier ~/Documents   # un vrai dossier

Trois scénarios : A (une recherche par taille), B (taille + date + extension),
C (10 recherches). Pour chacun : temps sans index, temps de construction et de
recherche avec index (médiane de 5 répétitions), nombre d'appels à `Path.stat()`,
et vérification que les deux méthodes trouvent les mêmes fichiers.
Résultats : tableau dans le terminal, `benchmark/resultats.md` et `benchmark/courbe.png`
(la courbe demande matplotlib, installé avec `pip install -e ".[dev]"`).

## Organisation du code

    scanner.py      point d'entrée
    filefinder/     code source (ligne de commande, parcours, filtres, lecteurs, modèles)
    tests/          tests, même découpage que le code
    exemples/       fichiers d'exemple