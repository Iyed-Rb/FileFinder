"""CLI avec index : --indexer, --reindexer, et mêmes fichiers avec ou sans index."""

import os
import sys
from datetime import datetime
from pathlib import Path

import pytest

from filefinder.cli import main
from filefinder.index import stockage


@pytest.fixture(autouse=True)
def dossier_index_temporaire(tmp_path, monkeypatch):
    """Les index vont dans tmp_path/index, jamais dans le vrai index/ du projet."""
    dossier_index = tmp_path / "index"
    monkeypatch.setattr(stockage, "DOSSIER_INDEX", dossier_index)
    return dossier_index


@pytest.fixture
def dossier(tmp_path):
    """Dossier indexé : tailles, dates et extensions variées, un sous-dossier."""
    racine = tmp_path / "donnees"
    (racine / "archives").mkdir(parents=True)
    for nom, taille, jour in [
        ("cours.txt", 10, 1),
        ("NOTES.TXT", 50, 10),
        ("rapport.pdf", 50, 10),
        ("Resume.PDF", 100, 20),
        ("notes.md", 0, 5),
        ("archives/ancien.txt", 200, 1),
        ("archives/ancien_rapport.txt", 30, 15),
    ]:
        chemin = racine / nom
        chemin.write_text("a" * taille)
        horodatage = datetime(2026, 1, jour, 12).timestamp()
        os.utime(chemin, (horodatage, horodatage))
    return racine


def lancer(monkeypatch, capsys, *arguments):
    """Lance la CLI et renvoie (lignes de stdout, texte de stderr)."""
    monkeypatch.setattr(sys, "argv", ["scanner.py", *map(str, arguments)])
    main()
    sortie = capsys.readouterr()
    return set(sortie.out.splitlines()), sortie.err


def test_indexer(monkeypatch, capsys, dossier, dossier_index_temporaire):
    lignes, _ = lancer(monkeypatch, capsys, dossier, "--indexer")

    assert lignes == {"Index créé : 7 fichiers"}
    assert stockage.index_existe(dossier)
    # Le fichier est dans le dossier des index, pas dans le dossier indexé.
    assert stockage.chemin_index(dossier).parent == dossier_index_temporaire
    assert not any(chemin.suffix == ".json" for chemin in dossier.rglob("*"))


def test_indexer_deux_fois(monkeypatch, capsys, dossier):
    lancer(monkeypatch, capsys, dossier, "--indexer")

    lignes, _ = lancer(monkeypatch, capsys, dossier, "--indexer")

    assert any("existe déjà" in ligne for ligne in lignes)


def test_indexer_et_reindexer_ensemble_refuse(monkeypatch, capsys, dossier):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier, "--indexer", "--reindexer")


@pytest.mark.parametrize(
    "options",
    [
        pytest.param([], id="aucune-option"),
        pytest.param(["--extension", ".txt"], id="extension"),
        pytest.param(["--extension", "PDF", ".md"], id="plusieurs-extensions"),
        pytest.param(["--extension", ".docx"], id="extension-inconnue"),
        pytest.param(["--taille-min", "50"], id="taille-min"),
        pytest.param(["--taille-max", "30"], id="taille-max"),
        pytest.param(["--taille-min", "0", "--taille-max", "0"], id="taille-zero"),
        pytest.param(["--apres", "2026-01-10"], id="apres"),
        pytest.param(["--avant", "2026-01-10"], id="avant"),
        pytest.param(
            ["--extension", ".txt", ".pdf", "--taille-min", "10", "--apres", "2026-01-05"],
            id="combine",
        ),
    ],
)
def test_memes_fichiers_avec_et_sans_index(monkeypatch, capsys, dossier, options):
    sans_index, bilan_sans = lancer(monkeypatch, capsys, dossier, *options)
    lancer(monkeypatch, capsys, dossier, "--indexer")
    avec_index, bilan_avec = lancer(monkeypatch, capsys, dossier, *options)

    assert avec_index == sans_index
    assert "(sans index," in bilan_sans
    assert "(via l'index," in bilan_avec
    assert f"{len(avec_index)} fichier(s) trouvé(s)" in bilan_avec


def test_dossier_tape_en_relatif(monkeypatch, capsys, dossier):
    # On se place à côté du dossier et on le tape en relatif : « donnees ».
    monkeypatch.chdir(dossier.parent)

    sans_index, _ = lancer(monkeypatch, capsys, "donnees", "--extension", ".txt")
    lancer(monkeypatch, capsys, "donnees", "--indexer")
    avec_index, bilan = lancer(monkeypatch, capsys, "donnees", "--extension", ".txt")

    assert "via l'index" in bilan
    assert avec_index == sans_index
    assert all(ligne.startswith("donnees") for ligne in avec_index)


def test_nom_passe_par_l_index(monkeypatch, capsys, dossier):
    sans_index, _ = lancer(monkeypatch, capsys, dossier, "--nom", "rapport")
    lancer(monkeypatch, capsys, dossier, "--indexer")

    lignes, bilan = lancer(monkeypatch, capsys, dossier, "--nom", "rapport")

    assert lignes == {str(dossier / "rapport.pdf"), str(dossier / "archives/ancien_rapport.txt")}
    assert lignes == sans_index
    assert "via l'index" in bilan


def test_index_perime_puis_reindexer(monkeypatch, capsys, dossier):
    lancer(monkeypatch, capsys, dossier, "--indexer")
    nouveau = dossier / "nouveau.txt"
    nouveau.write_text("x")

    # Pas de mise à jour automatique : le nouveau fichier n'est pas vu.
    lignes, _ = lancer(monkeypatch, capsys, dossier, "--extension", ".txt")
    assert str(nouveau) not in lignes

    lignes, _ = lancer(monkeypatch, capsys, dossier, "--reindexer")
    assert lignes == {"Index recréé : 8 fichiers"}

    lignes, _ = lancer(monkeypatch, capsys, dossier, "--extension", ".txt")
    assert str(nouveau) in lignes


def test_index_corrompu_recherche_sans_index(monkeypatch, capsys, dossier):
    sans_index, _ = lancer(monkeypatch, capsys, dossier, "--extension", ".txt")
    lancer(monkeypatch, capsys, dossier, "--indexer")
    stockage.chemin_index(dossier).write_text("{ abîmé", encoding="utf-8")

    lignes, erreurs = lancer(monkeypatch, capsys, dossier, "--extension", ".txt")

    assert lignes == sans_index
    assert "Index illisible" in erreurs
    assert "(sans index," in erreurs


@pytest.mark.parametrize(
    "forme",
    ["donnees", "./donnees", "donnees/", "absolu", "~/donnees", ".", "./archives/.."],
)
def test_meme_affichage_quelle_que_soit_la_forme_du_dossier(
    monkeypatch, capsys, dossier, forme
):
    """chemins_comme_tapes (version rapide) : mêmes lignes avec et sans index."""
    monkeypatch.setenv("HOME", str(dossier.parent))  # « ~ » = le dossier parent
    if forme in (".", "./archives/.."):
        monkeypatch.chdir(dossier)
    else:
        monkeypatch.chdir(dossier.parent)
    if forme == "absolu":
        forme = str(dossier)
    elif forme.startswith("~"):
        forme = str(Path(forme).expanduser())  # comme le shell ou le menu

    sans_index, _ = lancer(monkeypatch, capsys, forme, "--extension", ".txt")
    lancer(monkeypatch, capsys, forme, "--indexer")
    avec_index, bilan = lancer(monkeypatch, capsys, forme, "--extension", ".txt")

    assert "via l'index" in bilan
    assert avec_index == sans_index


def test_chemins_comme_tapes_comme_relative_to(dossier, monkeypatch):
    """La version rapide donne exactement les mêmes Path que l'ancienne formule."""
    from filefinder.cli import chemins_comme_tapes

    monkeypatch.chdir(dossier.parent)
    absolus = sorted(p.resolve() for p in dossier.rglob("*") if p.is_file())
    for forme in [Path("donnees"), Path("./donnees"), dossier, Path("donnees/../donnees")]:
        ancien = [forme / p.relative_to(forme.resolve()) for p in absolus]
        nouveau = chemins_comme_tapes(absolus, forme)
        assert nouveau == ancien
        assert [str(p) for p in nouveau] == [str(p) for p in ancien]
