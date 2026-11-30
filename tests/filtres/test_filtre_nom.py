"""FiltreNom : texte contenu dans le nom ou nom exact, sans tenir compte des majuscules."""

from pathlib import Path

import pytest

from filefinder.filtres import FiltreNom, appliquer_filtres


@pytest.mark.parametrize(
    "fichiers, nom, exact, attendu",
    [
        pytest.param(
            [Path("cours_python.txt"), Path("notes.txt")],
            "python", False,
            [Path("cours_python.txt")],
            id="contient",
        ),
        pytest.param(
            [Path("Rapport.PDF"), Path("notes.txt")],
            "rapport", False,
            [Path("Rapport.PDF")],
            id="ignore-la-casse",
        ),
        pytest.param(
            [Path("notes.txt"), Path("notes.txt.bak"), Path("mes_notes.txt")],
            "notes.txt", True,
            [Path("notes.txt")],
            id="exact",
        ),
    ],
)
def test_filtre_nom(fichiers, nom, exact, attendu):
    assert appliquer_filtres(fichiers, [FiltreNom(nom, exact=exact)]) == attendu
