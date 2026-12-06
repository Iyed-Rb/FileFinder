"""IndexExtension : union des extensions demandées, insensible à la casse."""

import pytest

from filefinder.index import IndexExtension


@pytest.fixture
def index():
    index = IndexExtension()
    index.ajouter(".txt", 1)
    index.ajouter(".pdf", 2)
    index.ajouter(".txt", 3)
    index.ajouter("", 4)  # fichier sans extension
    return index


@pytest.mark.parametrize(
    "extensions, attendu",
    [
        pytest.param([".pdf"], {2}, id="minuscules"),
        pytest.param([".PDF"], {2}, id="majuscules"),
        pytest.param(["pdf"], {2}, id="sans-point"),
        pytest.param(["PDF"], {2}, id="sans-point-majuscules"),
        pytest.param([".txt"], {1, 3}, id="plusieurs-fichiers"),
        pytest.param([".txt", ".PDF"], {1, 2, 3}, id="union"),
        pytest.param([".docx"], set(), id="extension-inconnue"),
        pytest.param([".docx", ".pdf"], {2}, id="inconnue-et-connue"),
        pytest.param([], set(), id="liste-vide"),
    ],
)
def test_chercher(index, extensions, attendu):
    assert index.chercher(extensions) == attendu


def test_extension_ajoutee_en_majuscules():
    index = IndexExtension()
    index.ajouter(".PDF", 7)

    assert index.chercher([".pdf"]) == {7}
