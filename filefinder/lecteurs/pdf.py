"""Lecteur de fichiers PDF, avec PyMuPDF.

Un Fragment par page qui contient du texte, numérotée à partir de 1.
Les pages sans texte sont ignorées : un PDF sans texte donne donc [].
"""

from pathlib import Path

import pymupdf

from filefinder.lecteurs.base import Lecteur
from filefinder.modeles import Fragment


class LecteurPdf(Lecteur):
    extensions = (".pdf",)

    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        fragments = []
        with pymupdf.open(chemin) as document:
            for numero, page in enumerate(document, start=1):
                texte = page.get_text().strip() # récupère le texte de la page, pas ligne par ligne.
                if texte:
                    fragments.append(Fragment(texte=texte, page=numero))
        return fragments
