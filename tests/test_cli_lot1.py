"""CLI du lot 1 : --requete, --doublons, --stats, modes exclusifs, avec et sans index."""

import sys

import pytest

from filefinder.cli import main
from filefinder.index import stockage


@pytest.fixture(autouse=True)
def dossier_index_temporaire(tmp_path, monkeypatch):
    """Les index vont dans tmp_path/index, jamais dans le vrai index/ du projet."""
    monkeypatch.setattr(stockage, "DOSSIER_INDEX", tmp_path / "index")


@pytest.fixture
def dossier(tmp_path):
    """Quatre textes, dont une copie exacte (a.txt / archives/copie_a.txt)."""
    racine = tmp_path / "donnees"
    (racine / "archives").mkdir(parents=True)
    contenus = {
        "a.txt": "python et les listes",
        "b.txt": "python et les pointeurs",
        "c.txt": "python tout seul",
        "d.txt": "des listes sans le serpent",
        "archives/copie_a.txt": "python et les listes",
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


def test_requete(monkeypatch, capsys, dossier):
    lignes, bilan = lancer(monkeypatch, capsys, dossier, "--requete", "python ET (liste OU pointeur)")

    attendus = ["a.txt", "b.txt", "archives/copie_a.txt"]
    assert lignes == {str(dossier / nom) for nom in attendus}
    assert "3 fichier(s) trouvé(s) (sans index," in bilan


def test_requete_avec_non(monkeypatch, capsys, dossier):
    lignes, _ = lancer(monkeypatch, capsys, dossier, "--requete", "liste ET NON python")

    assert lignes == {str(dossier / "d.txt")}


@pytest.mark.parametrize(
    "requete, message",
    [
        pytest.param("python ET", "incomplète", id="incomplete"),
        pytest.param("(python", "Parenthèse", id="parenthese"),
        pytest.param("   ", "ne peut pas être vide", id="vide"),
    ],
)
def test_requete_invalide(monkeypatch, capsys, dossier, requete, message):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier, "--requete", requete)

    assert message in capsys.readouterr().err


def test_doublons(monkeypatch, capsys, dossier):
    lignes, bilan = lancer(monkeypatch, capsys, dossier, "--doublons")

    assert lignes == {str(dossier / "a.txt"), str(dossier / "archives/copie_a.txt")}
    assert "2 fichier(s) trouvé(s)" in bilan


def test_stats(monkeypatch, capsys, dossier):
    lignes, _ = lancer(monkeypatch, capsys, dossier, "--stats", "--extension", ".txt")

    taille_totale = sum(f.stat().st_size for f in dossier.rglob("*.txt"))
    assert lignes == {f"fichiers=5 taille_totale={taille_totale} vides=0"}


@pytest.mark.parametrize(
    "options",
    [
        pytest.param(["--stats", "--doublons"], id="stats-doublons"),
        pytest.param(["--contenu", "python", "--requete", "python"], id="contenu-requete"),
        pytest.param(["--doublons", "--requete", "python"], id="doublons-requete"),
        pytest.param(["--stats", "--contenu", "python"], id="stats-contenu"),
    ],
)
def test_modes_exclusifs(monkeypatch, capsys, dossier, options):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier, *options)

    assert "not allowed with" in capsys.readouterr().err


@pytest.mark.parametrize(
    "options",
    [
        pytest.param(["--stats"], id="stats"),
        pytest.param(["--stats", "--extension", ".txt"], id="stats-extension"),
        pytest.param(["--doublons"], id="doublons"),
    ],
)
def test_stats_et_doublons_avec_et_sans_index(monkeypatch, capsys, dossier, options):
    sans_index, bilan_sans = lancer(monkeypatch, capsys, dossier, *options)
    lancer(monkeypatch, capsys, dossier, "--indexer")
    avec_index, bilan_avec = lancer(monkeypatch, capsys, dossier, *options)

    assert avec_index == sans_index
    assert "(sans index," in bilan_sans
    assert "(via l'index," in bilan_avec


def test_requete_passe_par_l_index_du_contenu(monkeypatch, capsys, dossier):
    sans_index, _ = lancer(monkeypatch, capsys, dossier, "--requete", "python")
    lancer(monkeypatch, capsys, dossier, "--indexer")

    avec_index, bilan = lancer(monkeypatch, capsys, dossier, "--requete", "python")

    assert avec_index == sans_index
    assert "(via l'index," in bilan
