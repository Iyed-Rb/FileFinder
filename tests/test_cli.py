"""La ligne de commande de bout en bout : options, fichiers affichés et erreurs."""

import os
import sys
from datetime import datetime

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
            ["--extension", ".md", "pdf"],
            ["notes.md", "Rapport.PDF"],
            id="plusieurs-extensions",
        ),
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


@pytest.fixture
def dossier_tailles_dates(tmp_path):
    """Trois fichiers : 10 octets le 1er janvier, 50 le 10, 100 le 20 (2026)."""
    for nom, taille, jour in [("petit.txt", 10, 1), ("moyen.txt", 50, 10), ("grand.txt", 100, 20)]:
        chemin = tmp_path / nom
        chemin.write_text("a" * taille)
        # Midi pour ne pas tomber sur un changement de jour selon le fuseau.
        horodatage = datetime(2026, 1, jour, 12).timestamp()
        os.utime(chemin, (horodatage, horodatage))
    return tmp_path


@pytest.mark.parametrize(
    "options, attendus",
    [
        pytest.param(["--taille-min", "50"], ["moyen.txt", "grand.txt"], id="taille-min"),
        pytest.param(["--taille-max", "50"], ["petit.txt", "moyen.txt"], id="taille-max"),
        pytest.param(["--taille-min", "0"], ["petit.txt", "moyen.txt", "grand.txt"], id="taille-min-zero"),
        pytest.param(["--apres", "2026-01-10"], ["moyen.txt", "grand.txt"], id="apres"),
        pytest.param(["--avant", "2026-01-10"], ["petit.txt", "moyen.txt"], id="avant"),
        pytest.param(
            ["--taille-min", "20", "--avant", "2026-01-15"],
            ["moyen.txt"],
            id="taille-et-date",
        ),
    ],
)
def test_taille_et_date(monkeypatch, capsys, dossier_tailles_dates, options, attendus):
    lignes = lancer(monkeypatch, capsys, dossier_tailles_dates, *options)

    assert lignes == {str(dossier_tailles_dates / nom) for nom in attendus}


@pytest.mark.parametrize(
    "options, message",
    [
        pytest.param(["--taille-min", "-1"], "positive ou nulle", id="taille-negative"),
        pytest.param(["--taille-min", "100", "--taille-max", "10"], "dépasse", id="tailles-inversees"),
        pytest.param(["--apres", "2026-13-01"], "Date invalide : 2026-13-01", id="date-invalide"),
        pytest.param(["--avant", "hier"], "AAAA-MM-JJ", id="date-mauvais-format"),
        pytest.param(["--apres", "2026-02-01", "--avant", "2026-01-01"], "dépasse", id="dates-inversees"),
    ],
)
def test_taille_et_date_invalides(monkeypatch, capsys, dossier_tailles_dates, options, message):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier_tailles_dates, *options)

    assert message in capsys.readouterr().err


def test_contenu_avec_extension(monkeypatch, capsys, tmp_path, creer_pdf):
    (tmp_path / "a.txt").write_text("du python ici", encoding="utf-8")
    (tmp_path / "b.txt").write_text("rien", encoding="utf-8")
    (tmp_path / "c.md").write_text("python", encoding="utf-8")
    creer_pdf("d.pdf", ["python"])

    lignes = lancer(monkeypatch, capsys, tmp_path, "--contenu", "python", "--extension", ".txt")

    # Le PDF contient le mot, mais le filtre d'extension l'écarte avant la recherche.
    assert lignes == {str(tmp_path / "a.txt")}


def test_contenu_ignore_pdf_corrompu(monkeypatch, capsys, dossier_exemple):
    # Rapport.PDF n'est pas un vrai PDF : il doit être ignoré sans plantage.
    lignes = lancer(monkeypatch, capsys, dossier_exemple, "--contenu", "contenu")

    attendus = ["cours.txt", "archives/ancien.txt", "archives/ancien_rapport.txt"]
    assert lignes == {str(dossier_exemple / nom) for nom in attendus}


def test_contenu_vide(monkeypatch, capsys, dossier_exemple):
    with pytest.raises(SystemExit):
        lancer(monkeypatch, capsys, dossier_exemple, "--contenu", "  ")

    assert "--contenu ne peut pas être vide" in capsys.readouterr().err
