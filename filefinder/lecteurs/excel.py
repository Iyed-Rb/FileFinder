"""Lecteur de fichiers Excel (.xlsx), avec openpyxl.

Un Fragment par cellule non vide, avec le nom de la feuille et sa coordonnée.
Les cellules vides sont ignorées : un classeur vide donne donc [].
"""

from pathlib import Path

from openpyxl import load_workbook

from filefinder.lecteurs.base import Lecteur
from filefinder.modeles import Fragment


class LecteurExcel(Lecteur):
    extensions = (".xlsx",)

    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        try:
            classeur = load_workbook(chemin, read_only=True, data_only=True)
        except FileNotFoundError:
            raise
        except Exception as erreur:
            raise ValueError(f"Fichier Excel invalide ou endommagé : {chemin}") from erreur

        fragments: list[Fragment] = []
        try:
            for feuille in classeur.worksheets:
                for ligne in feuille.iter_rows():
                    for cellule in ligne:
                        if cellule.value is not None:
                            texte = str(cellule.value).strip()
                            if texte:
                                fragments.append(
                                    Fragment(
                                        texte=texte,
                                        feuille=feuille.title,
                                        cellule=cellule.coordinate,
                                    )
                                )
        finally:
            classeur.close()

        return fragments