"""FiltreTaille : taille en octets, bornes incluses, bornes invalides refusées à la création."""

import pytest

from filefinder.filtres import FiltreTaille, appliquer_filtres


def test_bornes_incluses(creer_fichier):
    petit = creer_fichier("petit.txt", 10)
    moyen = creer_fichier("moyen.txt", 50)
    grand = creer_fichier("grand.txt", 100)
    fichiers = [petit, moyen, grand]

    assert appliquer_filtres(fichiers, [FiltreTaille(taille_min=50)]) == [moyen, grand]
    assert appliquer_filtres(fichiers, [FiltreTaille(taille_max=50)]) == [petit, moyen]
    assert appliquer_filtres(fichiers, [FiltreTaille(taille_min=10, taille_max=50)]) == [petit, moyen]


def test_taille_exacte(creer_fichier):
    petit = creer_fichier("petit.txt", 10)
    grand = creer_fichier("grand.txt", 100)

    resultat = appliquer_filtres([petit, grand], [FiltreTaille(taille_min=10, taille_max=10)])

    assert resultat == [petit]


@pytest.mark.parametrize(
    "bornes",
    [
        {"taille_min": -1},
        {"taille_max": -1},
        {"taille_min": 100, "taille_max": 10},
    ],
)
def test_bornes_invalides(bornes):
    with pytest.raises(ValueError):
        FiltreTaille(**bornes)


def test_fichier_absent_refuse(tmp_path):
    assert FiltreTaille(taille_min=0).accepte(tmp_path / "absent.txt") is False
