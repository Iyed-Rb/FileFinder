"""Lecteur de fichiers texte (.txt).

Un Fragment par ligne, numéroté à partir de 1.
Un fichier vide donne une liste vide.
Le fichier est lu en UTF-8 ; s'il n'est pas en UTF-8, il est relu en latin-1.
"""

from pathlib import Path

from filefinder.lecteurs.base import Lecteur
from filefinder.modeles import Fragment


class LecteurTexte(Lecteur):
    extensions = (".txt",)

    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        try:
            return self._lire(chemin, "utf-8")
        except UnicodeDecodeError:
            # latin-1 accepte n'importe quel octet : cette relecture ne peut pas échouer.
            # On repart du début, donc aucune ligne n'est comptée deux fois.
            return self._lire(chemin, "latin-1")

    def _lire(self, chemin: Path, encodage: str) -> list[Fragment]:
        fragments = []
        with open(chemin, encoding=encodage) as fichier:
            for numero, ligne in enumerate(fichier, start=1): # A chaque tour de boucle, Python lit une seule ligne à la fois.
                fragments.append(Fragment(texte=ligne.rstrip("\n"), ligne=numero))
        return fragments
