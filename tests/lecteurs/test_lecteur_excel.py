"""LecteurExcel : une cellule non vide = un Fragment (feuille + coordonnée)."""

import pytest
from openpyxl import Workbook

from filefinder.lecteurs import LecteurExcel
from filefinder.modeles import Fragment


def test_lit_cellules(tmp_path):
    chemin = tmp_path / "cours.xlsx"
    classeur = Workbook()
    classeur.active.title = "Feuil1"
    classeur.active["A1"] = "Python"
    classeur.active["B2"] = 42
    classeur.save(chemin)

    assert LecteurExcel().lire_fragments(chemin) == [
        Fragment(texte="Python", feuille="Feuil1", cellule="A1"),
        Fragment(texte="42", feuille="Feuil1", cellule="B2"),
    ]


def test_classeur_vide(tmp_path):
    chemin = tmp_path / "vide.xlsx"
    Workbook().save(chemin)

    assert LecteurExcel().lire_fragments(chemin) == []


def test_fichier_absent(tmp_path):
    with pytest.raises(FileNotFoundError):
        LecteurExcel().lire_fragments(tmp_path / "absent.xlsx")