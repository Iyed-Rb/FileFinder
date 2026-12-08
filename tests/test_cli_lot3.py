"""CLI du lot 3 : jokers dans --nom, --regex, lecteurs Word/Excel et menu sans argument."""

import sys

import pytest
from docx import Document
from openpyxl import Workbook

from filefinder import cli
from filefinder.cli import main
from filefinder.index import stockage


@pytest.fixture(autouse=True)
def dossier_index_temporaire(tmp_path, monkeypatch):
    """Les index vont dans tmp_path/index, jamais dans le vrai index/ du projet."""
    monkeypatch.setattr(stockage, "DOSSIER_INDEX", tmp_path / "index")


@pytest.fixture
def dossier(tmp_path):
    """Noms variés pour les jokers, et du texte pour --regex."""
    racine = tmp_path / "donnees"
    (racine / "archives").mkdir(parents=True)
    contenus = {
        "td_recursivite.pdf": "pas un vrai pdf",
        "mon_td_1.pdf": "pas un vrai pdf",
        "cours_c.txt": "TD 4 sur les pointeurs",
        "cours_algo.txt": "TD 12\nTD 13\nrien",
        "Cours_Python.TXT": "le langage python",
        "archives/td_vieux.txt": "aucun numéro",
    }
    for nom, texte in contenus.items():
        (racine / nom).write_text(texte, encoding="utf-8")
    return racine


def lancer(monkeypatch, capsys, *arguments):
    """Lance la CLI et renvoie (lignes de stdout, texte de stderr)."""
    monkeypatch.setattr(sys, "argv", ["scanner.py", *map(str, arguments)])
    main()
    sortie = capsys.readouterr()
    return set(sortie.out.splitlines()), sortie.err


# --- B10 : jokers ----------------------------------------------------------------


@pytest.mark.parametrize(
    "options, attendus",
    [
        pytest.param(["--nom", "td_*.pdf"], ["td_recursivite.pdf"], id="etoile"),
        pytest.param(["--nom", "td_*"], ["td_recursivite.pdf", "archives/td_vieux.txt"], id="etoile-fin"),
        pytest.param(["--nom", "cours_?.txt"], ["cours_c.txt"], id="point-interrogation"),
        pytest.param(["--nom", "COURS_*"], ["cours_c.txt", "cours_algo.txt", "Cours_Python.TXT"], id="casse-ignoree"),
        pytest.param(["--nom", "*", "--extension", ".pdf"], ["td_recursivite.pdf", "mon_td_1.pdf"], id="avec-extension"),
        pytest.param(["--nom", "td"], ["td_recursivite.pdf", "mon_td_1.pdf", "archives/td_vieux.txt"], id="sans-joker-contient"),
    ],
)
def test_jokers(monkeypatch, capsys, dossier, options, attendus):
    lignes, _ = lancer(monkeypatch, capsys, dossier, *options)

    assert lignes == {str(dossier / nom) for nom in attendus}


@pytest.mark.parametrize(
    "options",
    [
        pytest.param(["--nom", "td_*.pdf"], id="joker"),
        pytest.param(["--nom", "cours_?.txt"], id="point-interrogation"),
        pytest.param(["--nom", "cours"], id="sans-joker"),
        pytest.param(["--nom", "td_vieux.txt", "--exact"], id="exact"),
        pytest.param(["--nom", "*.txt", "--taille-min", "10"], id="joker-et-taille"),
    ],
)
def test_nom_meme_resultat_avec_et_sans_index(monkeypatch, capsys, dossier, options):
    sans_index, bilan_sans = lancer(monkeypatch, capsys, dossier, *options)
    lancer(monkeypatch, capsys, dossier, "--indexer")
    avec_index, bilan_avec = lancer(monkeypatch, capsys, dossier, *options)

    assert avec_index == sans_index
    assert "(sans index," in bilan_sans
    assert "(via l'index," in bilan_avec


# --- B8 : --regex ----------------------------------------------------------------


def test_regex(monkeypatch, capsys, dossier):
    lignes, bilan = lancer(monkeypatch, capsys, dossier, "--regex", r"TD \d+")

    assert lignes == {str(dossier / "cours_c.txt"), str(dossier / "cours_algo.txt")}
    assert "2 fichier(s) trouvé(s) (sans index," in bilan


def test_regex_respecte_la_casse(monkeypatch, capsys, dossier):
    lignes, _ = lancer(monkeypatch, capsys, dossier, "--regex", r"td \d+")

    assert lignes == set()


def test_regex_avec_filtres(monkeypatch, capsys, dossier):
    lignes, _ = lancer(monkeypatch, capsys, dossier, "--regex", r"TD \d+", "--nom", "*algo*")

    assert lignes == {str(dossier / "cours_algo.txt")}


@pytest.mark.parametrize(
    "motif, message",
    [
        pytest.param("fact(", "parenthèse non fermée", id="parenthese"),
        pytest.param("[abc", "crochet", id="crochet"),
        pytest.param("", "vide", id="vide"),
    ],
)
def test_regex_invalide(monkeypatch, capsys, dossier, motif, message):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier, "--regex", motif)

    assert message in capsys.readouterr().err


@pytest.mark.parametrize(
    "options",
    [
        pytest.param(["--regex", "a", "--contenu", "a"], id="regex-contenu"),
        pytest.param(["--regex", "a", "--requete", "a"], id="regex-requete"),
        pytest.param(["--regex", "a", "--stats"], id="regex-stats"),
    ],
)
def test_regex_exclusive(monkeypatch, capsys, dossier, options):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier, *options)

    assert "not allowed with" in capsys.readouterr().err


def test_regex_garde_l_ancienne_methode(monkeypatch, capsys, dossier):
    lancer(monkeypatch, capsys, dossier, "--indexer")

    _, bilan = lancer(monkeypatch, capsys, dossier, "--regex", "TD")

    assert "(sans index," in bilan


# --- Lecteurs Word et Excel ------------------------------------------------------


@pytest.fixture
def dossier_bureautique(tmp_path):
    """Un vrai .docx, un vrai .xlsx, et deux fichiers abîmés aux mêmes extensions."""
    racine = tmp_path / "bureautique"
    racine.mkdir()

    document = Document()
    document.add_paragraph("Chapitre sur la récursivité")
    document.save(racine / "cours.docx")

    classeur = Workbook()
    classeur.active["A1"] = "Notes de récursivité"
    classeur.save(racine / "notes.xlsx")

    (racine / "casse.docx").write_bytes(b"pas un zip")
    (racine / "casse.xlsx").write_bytes(b"pas un zip non plus")
    return racine


@pytest.mark.parametrize(
    "options",
    [
        pytest.param(["--contenu", "récursivité"], id="contenu"),
        pytest.param(["--regex", "r.cursivit."], id="regex"),
        pytest.param(["--requete", "récursivité ET NON python"], id="requete"),
    ],
)
def test_word_et_excel_lus_et_fichiers_abimes_ignores(monkeypatch, capsys, dossier_bureautique, options):
    lignes, _ = lancer(monkeypatch, capsys, dossier_bureautique, *options)

    attendus = {str(dossier_bureautique / "cours.docx"), str(dossier_bureautique / "notes.xlsx")}
    if options[0] == "--requete":
        # « NON python » garde aussi les fichiers abîmés (illisibles = sans « python »).
        assert attendus <= lignes
    else:
        assert lignes == attendus


# --- B2 : menu -------------------------------------------------------------------


def test_sans_argument_lance_le_menu(monkeypatch):
    appels = []
    monkeypatch.setattr(cli, "lancer_menu", lambda: appels.append("menu"))
    monkeypatch.setattr(sys, "argv", ["scanner.py"])

    main()

    assert appels == ["menu"]
