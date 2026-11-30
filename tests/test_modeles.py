"""Fragment (position optionnelle, non modifiable) et Resultat (valeurs par défaut)."""

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from filefinder.modeles import Fragment, Resultat


def test_fragment_positions_a_none_par_defaut():
    fragment = Fragment(texte="bonjour")

    assert fragment.ligne is None
    assert fragment.page is None
    assert fragment.feuille is None
    assert fragment.cellule is None


def test_fragment_non_modifiable():
    fragment = Fragment(texte="bonjour", ligne=1)

    with pytest.raises(FrozenInstanceError):
        fragment.texte = "autre"


def test_resultat_creation():
    passages = [Fragment(texte="Les listes", ligne=2)]

    resultat = Resultat(chemin=Path("cours.txt"), passages=passages, score=1.5)

    assert resultat.chemin == Path("cours.txt")
    assert resultat.passages == passages
    assert resultat.score == 1.5


def test_resultat_valeurs_par_defaut():
    resultat = Resultat(chemin=Path("cours.txt"))

    assert resultat.passages == []
    assert resultat.score == 0.0


def test_resultats_ne_partagent_pas_la_meme_liste():
    # C'est la raison du field(default_factory=list).
    premier = Resultat(chemin=Path("a.txt"))
    second = Resultat(chemin=Path("b.txt"))

    premier.passages.append(Fragment(texte="x"))

    assert second.passages == []
