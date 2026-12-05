from pathlib import Path

import pytest

from filefinder.contenu import rechercher_contenu
from filefinder.lecteurs import Lecteur
from filefinder.modeles import Fragment


def test_rechercher_contenu_trouve_et_trie(tmp_path: Path):
    fichier_1 = tmp_path / "a.txt"
    fichier_1.write_text("J'apprends python", encoding="utf-8")

    fichier_2 = tmp_path / "b.txt"
    fichier_2.write_text("Python est cool\nVive PYTHON", encoding="utf-8")


    resultats = rechercher_contenu([fichier_1, fichier_2], "python")

    assert len(resultats) == 2
    assert resultats[0].chemin == fichier_2
    assert resultats[0].score == 2.0
    assert resultats[1].score == 1.0


def test_mot_absent(tmp_path: Path):
    fichier = tmp_path / "a.txt"
    fichier.write_text("Les listes\nLes dictionnaires", encoding="utf-8")

    assert rechercher_contenu([fichier], "python") == []


@pytest.mark.parametrize(
    "contenu, recherche",
    [
        pytest.param("Intro\nVive PYTHON", "python", id="texte-en-majuscules"),
        pytest.param("Intro\nvive python", "PyThOn", id="recherche-en-majuscules"),
    ],
)
def test_majuscules_differentes(tmp_path: Path, contenu, recherche):
    fichier = tmp_path / "a.txt"
    fichier.write_text(contenu, encoding="utf-8")

    resultats = rechercher_contenu([fichier], recherche)

    assert len(resultats) == 1
    assert [p.ligne for p in resultats[0].passages] == [2]


def test_recherche_dans_pdf(creer_pdf):
    pdf = creer_pdf("doc.pdf", ["Introduction", "Chapitre Python"])

    resultats = rechercher_contenu([pdf], "python")

    assert len(resultats) == 1
    assert resultats[0].chemin == pdf
    assert [p.page for p in resultats[0].passages] == [2]


def test_pdf_corrompu_ignore(tmp_path: Path):
    pdf = tmp_path / "casse.pdf"
    pdf.write_bytes(b"pas un pdf")
    texte = tmp_path / "a.txt"
    texte.write_text("python", encoding="utf-8")

    resultats = rechercher_contenu([pdf, texte], "python")

    assert [r.chemin for r in resultats] == [texte]


class LecteurCasse(Lecteur):
    """Lecteur de test qui échoue comme un fichier sans droits de lecture."""

    extensions = (".txt",)

    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        raise PermissionError(f"Permission refusée : {chemin}")


def test_fichier_illisible_ignore(tmp_path: Path):
    fichier = tmp_path / "a.txt"
    fichier.write_text("python", encoding="utf-8")

    assert rechercher_contenu([fichier], "python", lecteurs=[LecteurCasse()]) == []


def test_tri_par_score(tmp_path: Path):
    un = tmp_path / "un.txt"
    un.write_text("python", encoding="utf-8")
    trois = tmp_path / "trois.txt"
    trois.write_text("python\npython\npython", encoding="utf-8")
    deux = tmp_path / "deux.txt"
    deux.write_text("python\nautre\npython", encoding="utf-8")

    resultats = rechercher_contenu([un, trois, deux], "python")

    assert [r.chemin for r in resultats] == [trois, deux, un]
    assert [r.score for r in resultats] == [3.0, 2.0, 1.0]