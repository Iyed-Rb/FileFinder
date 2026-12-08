"""Index du contenu (SQLite FTS5) : mêmes résultats et même affichage que sans index."""

import io
import sys

import pytest
from rich.console import Console

from filefinder import affichage
from filefinder.cli import main
from filefinder.index import index_contenu, stockage


@pytest.fixture(autouse=True)
def dossier_index_temporaire(tmp_path, monkeypatch):
    """Les index vont dans tmp_path/index, jamais dans le vrai index/ du projet."""
    monkeypatch.setattr(stockage, "DOSSIER_INDEX", tmp_path / "index")


@pytest.fixture
def dossier(tmp_path):
    racine = tmp_path / "donnees"
    (racine / "cours").mkdir(parents=True)
    contenus = {
        "ete.txt": "Cet été, révisions.\nLe pointeur avance.",
        "liste.txt": "Une liste chaînée en Python.",
        "coupee.txt": "On parle de liste\nchaînée sur deux lignes.",
        "cours/python.txt": "python et les listes\npython encore",
        "vide.txt": "",
        "image.png": "liste chaînée",  # format non lu : jamais trouvé
    }
    for nom, texte in contenus.items():
        (racine / nom).write_text(texte, encoding="utf-8")
    return racine


def lancer(monkeypatch, capsys, *arguments):
    """Lance la CLI et renvoie (lignes de stdout, texte de stderr)."""
    monkeypatch.setattr(sys, "argv", ["scanner.py", *map(str, arguments)])
    main()
    sortie = capsys.readouterr()
    return sortie.out.splitlines(), sortie.err


def lancer_terminal(monkeypatch, capsys, *arguments):
    """Comme dans un terminal : renvoie l'affichage Rich, sans la ligne du bilan (durée)."""
    ecran = io.StringIO()
    monkeypatch.setattr(affichage, "console", Console(file=ecran, width=120))
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    lignes, _ = lancer(monkeypatch, capsys, *arguments)
    autres = [ligne for ligne in lignes if "trouvé(s) (" not in ligne]  # sans le bilan
    return ecran.getvalue(), autres


def avec_et_sans_index(monkeypatch, capsys, dossier, *options):
    sans_index = lancer(monkeypatch, capsys, dossier, *options)
    lancer(monkeypatch, capsys, dossier, "--indexer")
    avec_index = lancer(monkeypatch, capsys, dossier, *options)
    return sans_index, avec_index


@pytest.mark.parametrize("texte", ["ete", "ointe", "liste chaînée", "Liste", "!!"])
def test_contenu_memes_fichiers_avec_et_sans_index(monkeypatch, capsys, dossier, texte):
    (sans, bilan_sans), (avec, bilan_avec) = avec_et_sans_index(
        monkeypatch, capsys, dossier, "--contenu", texte
    )
    assert avec == sans
    assert "(sans index," in bilan_sans
    assert "(via l'index," in bilan_avec


@pytest.mark.parametrize(
    "phrase, attendus",
    [
        ("liste chaînée", {"liste.txt", "coupee.txt"}),  # coupee.txt : sur deux lignes
        ("LISTE chainee", {"liste.txt", "coupee.txt"}),
        ("chaînée liste", set()),  # l'ordre des mots compte
        ("python et", {"python.txt"}),
    ],
)
def test_phrase_avec_et_sans_index(monkeypatch, capsys, dossier, phrase, attendus):
    (sans, _), (avec, bilan) = avec_et_sans_index(monkeypatch, capsys, dossier, "--phrase", phrase)

    assert avec == sans
    assert {ligne.rsplit("/", 1)[-1] for ligne in avec} == attendus
    assert "(via l'index," in bilan


def test_phrase_sans_mot(monkeypatch, capsys, dossier):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier, "--phrase", "!!")
    assert "au moins un mot" in capsys.readouterr().err


def test_suggestion_identique_avec_et_sans_index(monkeypatch, capsys, dossier):
    (_, err_sans), (_, err_avec) = avec_et_sans_index(
        monkeypatch, capsys, dossier, "--contenu", "pointer"
    )
    assert "« pointeur »" in err_sans
    assert "« pointeur »" in err_avec


@pytest.mark.parametrize(
    "options",
    [
        ("--requete", "python ET NON chaînée"),
        ("--requete", "liste OU NON python"),
        ("--phrase", "liste chaînée"),
        ("--contenu", "ete"),
    ],
)
def test_affichage_identique_avec_et_sans_index(monkeypatch, capsys, dossier, options):
    sans_index = lancer_terminal(monkeypatch, capsys, dossier, *options)
    lancer(monkeypatch, capsys, dossier, "--indexer")
    avec_index = lancer_terminal(monkeypatch, capsys, dossier, *options)

    assert avec_index == sans_index


def test_candidats_sur_ensemble(monkeypatch, capsys, dossier):
    lancer(monkeypatch, capsys, dossier, "--indexer")
    noms = lambda chemins: {chemin.name for chemin in chemins}

    assert noms(index_contenu.candidats(dossier, "ointe")) == {"ete.txt"}
    assert {"liste.txt", "coupee.txt"} <= noms(index_contenu.candidats(dossier, "liste chaînée"))
    assert index_contenu.candidats(dossier, "zzz") == []
    assert index_contenu.candidats(dossier, "!!") is None
