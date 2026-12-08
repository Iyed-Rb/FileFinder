"""Lecteur de fichiers Word (.docx). Un Fragment par paragraphe non vide."""

from pathlib import Path
from docx import Document

from filefinder.lecteurs.base import Lecteur
from filefinder.modeles import Fragment


class LecteurDocx(Lecteur):
    extensions = (".docx",)

    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        document = Document(chemin)
        fragments = []
        for numero, paragraphe in enumerate(document.paragraphs, start=1):
            texte = paragraphe.text.strip()
            if texte:
                fragments.append(Fragment(texte=texte, ligne=numero))
        return fragments