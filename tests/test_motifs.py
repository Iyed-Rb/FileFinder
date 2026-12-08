"""Motifs : jokers dans les noms (B10) et expressions régulières dans le contenu (B8)."""

import fnmatch
import random
import re
from pathlib import Path

import pytest

from filefinder.lecteurs import Lecteur
from filefinder.modeles import Fragment
from filefinder.motifs import compiler_regex, correspond, rechercher_regex


# --- B10 : correspond ------------------------------------------------------------


@pytest.mark.parametrize(
    "nom, motif, attendu",
    [
        pytest.param("td_recursivite.pdf", "td_*.pdf", True, id="debut-et-fin"),
        pytest.param("mon_td_1.pdf", "td_*", False, id="nom-complet-pas-contient"),
        pytest.param("cours_python.txt", "*_python.*", True, id="etoiles-aux-extremites"),
        pytest.param("cours_algo.txt", "cours_?.txt", False, id="point-interrogation-trop-court"),
        pytest.param("cours_c.txt", "cours_?.txt", True, id="point-interrogation"),
        pytest.param("eleve", "*e", True, id="etoile-recule-et-retente"),
        pytest.param("eleve", "*l", False, id="fin-differente"),
        pytest.param("", "", True, id="tout-vide"),
        pytest.param("", "*", True, id="etoile-avale-rien"),
        pytest.param("", "?", False, id="interrogation-exige-un-caractere"),
        pytest.param("abc", "", False, id="motif-vide-nom-non-vide"),
        pytest.param("abc", "abc", True, id="sans-joker"),
        pytest.param("abc", "abd", False, id="sans-joker-different"),
        pytest.param("abc", "***", True, id="plusieurs-etoiles"),
        pytest.param("abc", "a**c", True, id="etoiles-collees"),
        pytest.param("ab", "a?b", False, id="interrogation-sans-caractere"),
        pytest.param("a.b", "a?b", True, id="le-point-est-un-caractere-comme-un-autre"),
        pytest.param("Cours.TXT", "cours.txt", False, id="casse-respectee-ici"),
    ],
)
def test_correspond(nom, motif, attendu):
    assert correspond(nom, motif) is attendu


def test_correspond_comme_fnmatch():
    """Sur des milliers de cas au hasard, on obtient les mêmes réponses que fnmatch."""
    hasard = random.Random(42)
    for _ in range(5000):
        nom = "".join(hasard.choice("ab.") for _ in range(hasard.randint(0, 8)))
        motif = "".join(hasard.choice("ab.*?") for _ in range(hasard.randint(0, 7)))
        assert correspond(nom, motif) == fnmatch.fnmatchcase(nom, motif), (nom, motif)


def test_correspond_beaucoup_d_etoiles_reste_rapide():
    # Une version récursive naïve essaie ici des milliards de combinaisons.
    assert correspond("a" * 200, "*a" * 30 + "b") is False
    assert correspond("a" * 200, "*a" * 30) is True


# --- B8 : compiler_regex ---------------------------------------------------------


def test_compiler_regex_valide():
    regex = compiler_regex(r"TD \d+")

    assert isinstance(regex, re.Pattern)
    assert regex.search("voir TD 12 page 3")
    assert not regex.search("td 12")


def test_compiler_regex_ignorer_casse():
    assert compiler_regex("python", ignorer_casse=True).search("PYTHON")
    assert not compiler_regex("python").search("PYTHON")


def test_compiler_regex_debut_et_fin_de_ligne():
    # Un fragment PDF est une page entière : ^ doit marcher à chaque ligne.
    regex = compiler_regex("^Exercice")

    assert regex.search("Titre\nExercice 1")


@pytest.mark.parametrize(
    "motif, morceaux",
    [
        pytest.param("fact(", ["« fact( »", "parenthèse non fermée", "position 4"], id="parenthese-ouvrante"),
        pytest.param("fact)", ["parenthèse fermante"], id="parenthese-fermante"),
        pytest.param("*a", ["rien à répéter"], id="rien-a-repeter"),
        pytest.param("[abc", ["crochet"], id="crochet"),
        pytest.param("a\\q", ["échappement"], id="echappement"),
        pytest.param("", ["vide"], id="vide"),
    ],
)
def test_compiler_regex_invalide(motif, morceaux):
    with pytest.raises(ValueError) as erreur:
        compiler_regex(motif)

    for morceau in morceaux:
        assert morceau in str(erreur.value)


# --- B8 : rechercher_regex -------------------------------------------------------


def test_rechercher_regex_trouve_et_trie(tmp_path: Path):
    un = tmp_path / "un.txt"
    un.write_text("TD 4\nrien\n", encoding="utf-8")
    deux = tmp_path / "deux.txt"
    deux.write_text("TD 1\nTD 22\nautre\n", encoding="utf-8")
    aucun = tmp_path / "aucun.txt"
    aucun.write_text("rien du tout", encoding="utf-8")

    resultats = rechercher_regex([un, deux, aucun], compiler_regex(r"TD \d+"))

    assert [r.chemin for r in resultats] == [deux, un]
    assert [r.score for r in resultats] == [2.0, 1.0]
    assert [p.ligne for p in resultats[0].passages] == [1, 2]


def test_rechercher_regex_cherche_partout_dans_la_ligne(tmp_path: Path):
    # search et non match : la forme n'est pas au début de la ligne.
    fichier = tmp_path / "a.txt"
    fichier.write_text("voir le TD 4 demain", encoding="utf-8")

    assert len(rechercher_regex([fichier], compiler_regex(r"TD \d"))) == 1


def test_rechercher_regex_dans_pdf(creer_pdf):
    pdf = creer_pdf("td.pdf", ["Introduction", "Exercice 2"])

    resultats = rechercher_regex([pdf], compiler_regex(r"Exercice \d"))

    assert [p.page for p in resultats[0].passages] == [2]


def test_rechercher_regex_ignore_formats_inconnus_et_fichiers_casses(tmp_path: Path):
    image = tmp_path / "photo.png"
    image.write_bytes(b"TD 4")
    pdf = tmp_path / "casse.pdf"
    pdf.write_bytes(b"pas un pdf")
    texte = tmp_path / "a.txt"
    texte.write_text("TD 4", encoding="utf-8")

    resultats = rechercher_regex([image, pdf, texte], compiler_regex(r"TD \d"))

    assert [r.chemin for r in resultats] == [texte]


class LecteurSansDroits(Lecteur):
    extensions = (".txt",)

    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        raise PermissionError(chemin)


def test_rechercher_regex_fichier_illisible_ignore(tmp_path: Path):
    fichier = tmp_path / "a.txt"
    fichier.write_text("TD 4", encoding="utf-8")

    assert rechercher_regex([fichier], compiler_regex("TD"), lecteurs=[LecteurSansDroits()]) == []