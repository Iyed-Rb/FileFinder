"""La ligne de commande de bout en bout : options, fichiers affichés et erreurs."""

import sys

import pytest

from filefinder.cli import main


def lancer(monkeypatch, capsys, *arguments):
    """Lance la CLI comme dans le terminal et renvoie les lignes affichées."""
    monkeypatch.setattr(sys, "argv", ["scanner.py", *map(str, arguments)])
    main()
    return set(capsys.readouterr().out.splitlines())


@pytest.mark.parametrize(
    "options, attendus",
    [
        pytest.param(
            ["--extension", ".txt"],
            ["cours.txt", "archives/ancien.txt", "archives/ancien_rapport.txt"],
            id="extension",
        ),
        pytest.param(["--extension", "pdf"], ["Rapport.PDF"], id="extension-majuscules"),
        pytest.param(
            ["--nom", "rapport"],
            ["Rapport.PDF", "archives/ancien_rapport.txt"],
            id="nom-partiel",
        ),
        pytest.param(["--nom", "ancien.txt", "--exact"], ["archives/ancien.txt"], id="nom-exact"),
        pytest.param(
            ["--nom", "rapport", "--extension", ".txt"],
            ["archives/ancien_rapport.txt"],
            id="extension-et-nom",
        ),
        pytest.param(["--nom", "introuvable"], [], id="aucun-resultat"),
    ],
)
def test_recherche(monkeypatch, capsys, dossier_exemple, options, attendus):
    lignes = lancer(monkeypatch, capsys, dossier_exemple, *options)

    assert lignes == {str(dossier_exemple / nom) for nom in attendus}


def test_sans_option_affiche_tous_les_fichiers(monkeypatch, capsys, dossier_exemple):
    lignes = lancer(monkeypatch, capsys, dossier_exemple)

    assert len(lignes) == 5


def test_exact_sans_nom(monkeypatch, capsys, dossier_exemple):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier_exemple, "--exact")

    assert "--exact nécessite --nom" in capsys.readouterr().err


def test_dossier_invalide(monkeypatch, capsys, tmp_path):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, tmp_path / "inexistant")

    assert "Dossier introuvable ou invalide" in capsys.readouterr().err
