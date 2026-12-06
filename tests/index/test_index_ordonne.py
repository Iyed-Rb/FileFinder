"""IndexOrdonne : recherche par intervalle, bornes incluses, doublons gérés."""

from datetime import date

import pytest

from filefinder.index import IndexOrdonne


@pytest.fixture
def index():
    """Valeurs 10, 50, 50, 100 (deux fichiers de même taille), dans le désordre."""
    index = IndexOrdonne()
    index.ajouter(100, 4)
    index.ajouter(50, 2)
    index.ajouter(10, 1)
    index.ajouter(50, 3)
    index.finaliser()
    return index


@pytest.mark.parametrize(
    "minimum, maximum, attendu",
    [
        pytest.param(None, None, {1, 2, 3, 4}, id="sans-borne"),
        pytest.param(20, None, {2, 3, 4}, id="min-seul"),
        pytest.param(None, 60, {1, 2, 3}, id="max-seul"),
        pytest.param(10, None, {1, 2, 3, 4}, id="min-egal-plus-petite-valeur"),
        pytest.param(None, 100, {1, 2, 3, 4}, id="max-egal-plus-grande-valeur"),
        pytest.param(50, None, {2, 3, 4}, id="min-egal-doublon"),
        pytest.param(None, 50, {1, 2, 3}, id="max-egal-doublon"),
        pytest.param(50, 50, {2, 3}, id="intervalle-reduit-au-doublon"),
        pytest.param(11, 49, set(), id="intervalle-vide-entre-deux-valeurs"),
        pytest.param(100, 10, set(), id="min-superieur-au-max"),
        pytest.param(101, None, set(), id="min-au-dela-de-tout"),
        pytest.param(None, 9, set(), id="max-en-deca-de-tout"),
    ],
)
def test_chercher_intervalle(index, minimum, maximum, attendu):
    assert index.chercher_intervalle(minimum, maximum) == attendu


def test_index_vide():
    index = IndexOrdonne()
    index.finaliser()

    assert index.chercher_intervalle() == set()
    assert index.chercher_intervalle(0, 10) == set()


def test_recherche_avant_finaliser():
    index = IndexOrdonne()
    index.ajouter(10, 1)

    with pytest.raises(RuntimeError, match="finaliser"):
        index.chercher_intervalle(0, 100)


def test_ajout_apres_finaliser_demande_un_nouveau_tri():
    index = IndexOrdonne()
    index.ajouter(10, 1)
    index.finaliser()
    index.ajouter(5, 2)

    with pytest.raises(RuntimeError):
        index.chercher_intervalle()

    index.finaliser()
    assert index.chercher_intervalle(None, 7) == {2}


def test_fonctionne_aussi_avec_des_dates():
    index = IndexOrdonne()
    index.ajouter(date(2026, 1, 20), 3)
    index.ajouter(date(2026, 1, 1), 1)
    index.ajouter(date(2026, 1, 10), 2)
    index.finaliser()

    assert index.chercher_intervalle(date(2026, 1, 10), None) == {2, 3}
    assert index.chercher_intervalle(None, date(2026, 1, 10)) == {1, 2}
