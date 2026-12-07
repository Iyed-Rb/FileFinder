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

    python scanner.py DOSSIER [options]

Exemples :

    python scanner.py exemples --extension .txt .md
    python scanner.py exemples --nom cours
    python scanner.py exemples --taille-min 100 --apres 2026-01-01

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