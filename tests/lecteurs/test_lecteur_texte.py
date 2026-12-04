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


def test_fichier_latin1(tmp_path):
    # Fichier enregistré en latin-1 (ancien encodage Windows) : pas lisible en UTF-8.
    chemin = tmp_path / "ancien.txt"
    chemin.write_text("café\nété", encoding="latin-1")

    fragments = LecteurTexte().lire_fragments(chemin)

    assert fragments == [
        Fragment(texte="café", ligne=1),
        Fragment(texte="été", ligne=2),
    ]


def test_latin1_apres_lignes_ascii_sans_doublon(tmp_path):
    # L'erreur UTF-8 n'arrive qu'à la 2e ligne : la relecture repart du début.
    chemin = tmp_path / "melange.txt"
    chemin.write_bytes(b"debut\nfin \xe9t\xe9\n")

    fragments = LecteurTexte().lire_fragments(chemin)

    assert fragments == [
        Fragment(texte="debut", ligne=1),
        Fragment(texte="fin été", ligne=2),
    ]


def test_utf8_accentue_reste_en_utf8(tmp_path):
    chemin = tmp_path / "accents.txt"
    chemin.write_text("café", encoding="utf-8")

    assert LecteurTexte().lire_fragments(chemin) == [Fragment(texte="café", ligne=1)]
