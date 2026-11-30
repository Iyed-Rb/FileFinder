# FileFinder - L2 Projet Python

Équipe :
- RABIA CHERIF, Iyed, 20265918
- CHERTOUK, Laeticia, 20265871
- MECEDDED, Asma, 20265575
- MEDJBER, Lylia, 20255973

FileFinder est un petit moteur de recherche de fichiers qui s'utilise dans le terminal.
On choisit un dossier, on donne quelques critères, et le programme affiche les fichiers
qui correspondent. À terme, il devra aussi chercher dans le contenu des fichiers et dire
où se trouve le résultat.

## Version 1.0

Le projet est en cours. Pour cette première version, on a surtout mis en place la base :
l'architecture du code, la répartition en modules, et les filtres principaux.

**À noter :** tout ce qui est décrit ici correspond à la version 1.0. Au fil du projet,
certaines choses pourront changer si on en a besoin.

Ce qui est fait :
- parcours d'un dossier et de ses sous-dossiers
- filtre par extension (une ou plusieurs) et par nom (partiel ou exact, sans tenir compte des majuscules)
- filtres par taille et par date de modification : ils sont écrits, mais pas encore branchés dans la ligne de commande
- le code est orienté objet : une classe `Filtre` et une classe `Lecteur`, dont héritent les filtres et les lecteurs
- une classe `Fragment` que tous les lecteurs de fichiers renvoient
- une première version de la classe `Resultat` (un fichier trouvé et ses passages)
- une première version des lecteurs texte et PDF
- des tests automatiques pour les filtres, les lecteurs, les modèles et la ligne de commande

Ce qui reste à faire :
- les autres options de la ligne de commande
- la recherche dans le contenu des fichiers (`contenu.py`)
- d'autres formats de fichiers que le texte et le PDF
- plus de tests, pour couvrir plus de cas
- la gestion des erreurs (permissions, fichiers illisibles)
- l'index pour accélérer les recherches, et la comparaison avec la recherche directe

## Installation

Il faut Python 3.10 ou plus.

    pip install -e ".[dev]"

## Utilisation

    python scanner.py DOSSIER [--extension .txt] [--nom texte] [--exact]

Quelques exemples :

    python scanner.py exemples --extension .txt
    python scanner.py exemples --nom cours
    python scanner.py exemples --nom notes.txt --exact

Pour lancer les tests :

    python -m pytest
    python -m pytest tests/filtres                 # un dossier
    python -m pytest tests/test_cli.py             # un fichier

## Organisation du code

    scanner.py            point d'entrée
    filefinder/
      cli.py              arguments du terminal et affichage
      parcours.py         exploration des dossiers
      filtres.py          la classe Filtre et ses sous-classes (extension, nom, taille, date)
      modeles.py          les classes Fragment et Resultat
      contenu.py          recherche dans le contenu (à développer)
      lecteurs/
        base.py           la classe abstraite Lecteur
        texte.py          LecteurTexte
        pdf.py            LecteurPdf
    tests/                même découpage que le code
      conftest.py         fichiers de test créés à la volée (dossier, .txt, .pdf)
      filtres/            un fichier de test par filtre
      lecteurs/           un fichier de test par lecteur
      test_modeles.py
      test_cli.py
    exemples/             fichiers d'exemple

## Comment on lit le contenu des fichiers

Chaque lecteur hérite de la classe abstraite `Lecteur`. Il indique les extensions qu'il
gère (`extensions`) et sa méthode `lire_fragments(chemin)` renvoie une liste d'objets de la
classe `Fragment`. Un `Fragment` est un petit morceau de texte avec sa position. Par exemple,
une ligne pour un fichier texte, ou une page pour un PDF. Un lecteur ne cherche rien et
n'affiche rien, il lit seulement.

On a choisi cette façon de faire pour que la recherche n'ait pas besoin de connaître les
formats, et pour pouvoir dire exactement où se trouve un résultat.

## Ce qui est choisi, ce qui peut changer

Pour l'instant, on a gardé :
- un programme qui s'utilise dans le terminal ;
- la recherche directe dans les fichiers, avant l'index ;
- des lecteurs qui renvoient tous des `Fragment`.

De la même façon, chaque filtre hérite de la classe abstraite `Filtre` et répond à une seule
question avec `accepte(chemin)` : est-ce qu'on garde ce fichier ? Ses paramètres sont donnés
à la création, par exemple `FiltreNom("cours", exact=False)`. `appliquer_filtres` garde les
fichiers acceptés par tous les filtres.

Les classes `Fragment` et `Resultat` et les filtres peuvent encore être modifiés si on découvre qu'il
manque quelque chose en avançant.

## À discuter et à décider

Les formats exacts à la fin, la syntaxe de certaines options, la gestion des accents, la
façon de stocker un index, et la recherche d'une phrase répartie sur plusieurs fragments.