"""Affichage Rich : les crochets tapés ou présents dans les noms s'affichent tels quels."""

from pathlib import Path

import pytest
from rich.console import Console

from filefinder import affichage
from filefinder.stats import calculer_stats


@pytest.fixture
def sortie(monkeypatch):
    """Remplace la console d'affichage par une console « terminal » qui enregistre."""
    console = Console(record=True, force_terminal=True, width=200)
    monkeypatch.setattr(affichage, "console", console)
    return console


@pytest.fixture
def fichier_crochets(tmp_path) -> Path:
    chemin = tmp_path / "[bold]notes[1].txt"
    chemin.write_text("contenu", encoding="utf-8")
    return chemin


def test_requete_avec_balise_fermante(sortie):
    # Sans escape, Rich lève MarkupError sur « [/x] ».
    affichage.afficher_resultats_requete(set(), "[/x]")

    assert "[/x]" in sortie.export_text()


def test_requete_resultats(sortie, fichier_crochets):
    affichage.afficher_resultats_requete({fichier_crochets}, "notes [/x]", fichier_crochets.parent)

    texte = sortie.export_text()
    assert "[bold]notes[1].txt" in texte
    assert "notes [/x]" in texte


def test_fichiers(sortie, fichier_crochets):
    affichage.afficher_fichiers([fichier_crochets])

    assert "[bold]notes[1].txt" in sortie.export_text()


def test_doublons(sortie, tmp_path, fichier_crochets):
    copie = tmp_path / "[red]copie.txt"
    copie.write_text("contenu", encoding="utf-8")

    affichage.afficher_doublons([[fichier_crochets, copie]])

    texte = sortie.export_text()
    assert "[bold]notes[1].txt" in texte
    assert "[red]copie.txt" in texte


def test_stats(sortie, fichier_crochets):
    affichage.afficher_stats(calculer_stats([fichier_crochets]))

    assert "[bold]notes[1].txt" in sortie.export_text()


def test_contenu_terme_avec_crochets(sortie):
    affichage.afficher_resultats_contenu([], "[/x]")

    assert "[/x]" in sortie.export_text()
