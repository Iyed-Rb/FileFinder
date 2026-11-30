"""FiltreExtension : une ou plusieurs extensions, avec ou sans point, sans tenir compte des majuscules."""

from pathlib import Path

import pytest

from filefinder.filtres import FiltreExtension, appliquer_filtres

PDF_ET_TXT = [Path("cours.pdf"), Path("notes.txt")]


@pytest.mark.parametrize(
    "fichiers, extensions, attendu",
    [
        pytest.param(
            [Path("cours.pdf"), Path("notes.txt"), Path("rapport.PDF"), Path("tableau.xlsx")],
            [".pdf", ".xlsx"],
            [Path("cours.pdf"), Path("rapport.PDF"), Path("tableau.xlsx")],
            id="plusieurs-extensions",
        ),
        pytest.param(PDF_ET_TXT, ["pdf"], [Path("cours.pdf")], id="sans-point"),
        pytest.param(PDF_ET_TXT, [".xlsx"], [], id="aucun-resultat"),
        pytest.param(PDF_ET_TXT, [], [], id="liste-vide"),
    ],
)
def test_filtre_extension(fichiers, extensions, attendu):
    assert appliquer_filtres(fichiers, [FiltreExtension(extensions)]) == attendu
