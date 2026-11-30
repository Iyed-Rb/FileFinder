"""LecteurTexte : une ligne = un Fragment, numéros de ligne à partir de 1."""

import pytest

from filefinder.lecteurs import LecteurTexte
from filefinder.modeles import Fragment


def test_lit_chaque_ligne_avec_son_numero(fichier_txt):
    fragments = LecteurTexte().lire_fragments(fichier_txt)

    assert fragments == [
        Fragment(texte="Introduction", ligne=1),
        Fragment(texte="Les listes", ligne=2),
        Fragment(texte="Les dictionnaires", ligne=3),
    ]


def test_ligne_vide_gardee(tmp_path):
    # Une ligne vide compte quand même : sinon les numéros suivants seraient faux.
    chemin = tmp_path / "trou.txt"
    chemin.write_text("avant\n\napres", encoding="utf-8")

    fragments = LecteurTexte().lire_fragments(chemin)

    assert [f.texte for f in fragments] == ["avant", "", "apres"]
    assert fragments[2].ligne == 3


def test_fichier_vide(fichier_txt_vide):
    assert LecteurTexte().lire_fragments(fichier_txt_vide) == []


def test_fichier_absent(tmp_path):
    with pytest.raises(FileNotFoundError):
        LecteurTexte().lire_fragments(tmp_path / "absent.txt")
