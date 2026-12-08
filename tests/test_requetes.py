"""Requêtes logiques : ET, NON, parenthèses et requêtes mal formées."""

from pathlib import Path

import pytest

from filefinder.requetes import executer_requete


def test_requete_et_non():
    f1 = Path("cours_c.txt")
    f2 = Path("cours_python.txt")
    f3 = Path("td_recursivite.pdf")
    fichiers = [f1, f2, f3]

    index_simule = {
        "pointeur": {f1, f3},
        "python": {f2},
    }

    resultat = executer_requete(
        "pointeur ET NON python",
        fichiers,
        lambda mot: index_simule.get(mot, set()),
    )

    assert resultat == {f1, f3}


def test_requete_parentheses_priorite():
    f1 = Path("a.txt")
    f2 = Path("b.txt")
    f3 = Path("c.txt")
    fichiers = [f1, f2, f3]

    index_simule = {
        "python": {f1, f2},
        "liste": {f2},
        "pointeur": {f3},
    }

    resultat = executer_requete(
        "python ET (liste OU pointeur)",
        fichiers,
        lambda mot: index_simule.get(mot, set()),
    )

    assert resultat == {f2}


@pytest.mark.parametrize(
    "requete_invalide",
    [
        "",
        "   ",
        "python ET",
        "(liste OU pointeur",
        "OU python",
        "python ) liste",
    ],
)
def test_requetes_mal_formees(requete_invalide: str):
    with pytest.raises(ValueError):
        executer_requete(requete_invalide, [], lambda mot: set())
