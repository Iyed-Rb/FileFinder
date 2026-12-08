"""Normalisateur (B3) : minuscules et sans accents."""

import pytest

from filefinder.normalisation import Normalisateur


@pytest.mark.parametrize(
    "texte, attendu",
    [
        pytest.param("Élève", "eleve", id="majuscule-accentuee"),
        pytest.param("récursivité", "recursivite", id="plusieurs-accents"),
        pytest.param("Ça", "ca", id="cedille"),
        pytest.param("ß", "ss", id="eszett-change-la-longueur"),
        pytest.param("", "", id="vide"),
    ],
)
def test_normaliser(texte, attendu):
    assert Normalisateur().normaliser(texte) == attendu
