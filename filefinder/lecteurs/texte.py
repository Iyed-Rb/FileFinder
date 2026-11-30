"""Lecteur de fichiers texte (.txt).

Un Fragment par ligne, numéroté à partir de 1.
Un fichier vide donne une liste vide.
"""

from pathlib import Path

from filefinder.lecteurs.base import Lecteur
from filefinder.modeles import Fragment


class LecteurTexte(Lecteur):
    extensions = (".txt",)

    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        fragments = []
        with open(chemin, encoding="utf-8") as fichier:
            for numero, ligne in enumerate(fichier, start=1): # A chaque tour de boucle, Python lit une seule ligne à la fois.
                fragments.append(Fragment(texte=ligne.rstrip("\n"), ligne=numero))
        return fragments
