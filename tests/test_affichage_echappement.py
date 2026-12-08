"""Affichage Rich : les crochets tapés ou présents dans les noms s'affichent tels quels."""

import re
from pathlib import Path

import pytest
from rich.console import Console

from filefinder import affichage
from filefinder.modeles import Fragment, Resultat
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


def test_regex_surligne_les_correspondances(sortie):
    resultat = Resultat(
        chemin=Path("td.txt"),
        passages=[Fragment(texte="voir TD 12 et TD 3", ligne=1)],
        score=1.0,
    )

    affichage.afficher_resultats_contenu([resultat], r"TD \d+", regex=re.compile(r"TD \d+"))

    texte = sortie.export_text()
    assert "voir TD 12 et TD 3" in texte
    assert "1 passage(s)" in texte


def test_surligner_regex_morceaux_et_correspondance_vide():
    texte = affichage._surligner_regex("aXbXc", re.compile("X"))
    vide = affichage._surligner_regex("abc", re.compile("z*"))  # ne trouve que du vide

    assert texte.plain == "aXbXc"
    assert [texte.plain[s.start : s.end] for s in texte.spans] == ["X", "X"]
    assert vide.plain == "abc"
    assert vide.spans == []
