"""Tests unitaires pour le module d'affichage Rich (filefinder/affichage.py)."""

from pathlib import Path

from rich.console import Console

import filefinder.affichage as affichage
from filefinder.affichage import (
    _formater_position,
    _formater_taille,
    _surligner_terme,
    afficher_fichiers,
    afficher_resultats_contenu,
)
from filefinder.modeles import Fragment, Resultat


# --- 1. Tests des outils de mise en forme ---

def test_formater_taille() -> None:
    assert _formater_taille(0) == "0 o"
    assert _formater_taille(500) == "500 o"
    assert _formater_taille(1024) == "1.0 Ko"
    assert _formater_taille(2560) == "2.5 Ko"
    assert _formater_taille(1024 * 1024) == "1.0 Mo"
    assert _formater_taille(1024**3) == "1.0 Go"


def test_formater_position() -> None:
    # Cas simple : uniquement une ligne
    frag_txt = Fragment(texte="ligne", ligne=12)
    assert _formater_position(frag_txt) == "Ligne 12"

    # Cas combiné : feuille + cellule (Excel)
    frag_xls = Fragment(texte="val", feuille="Budget", cellule="B4")
    assert _formater_position(frag_xls) == "Feuille Budget -- Cellule B4"

    # Cas par défaut : aucune métadonnée renseignée
    frag_vide = Fragment(texte="extrait")
    assert _formater_position(frag_vide) == "Extrait"


# --- 2. Tests du surlignage ---

def test_surligner_terme_conserve_casse() -> None:
    texte_riche = _surligner_terme("J'aime Python et PYTHON !", "python")

    
    assert texte_riche.plain == "J'aime Python et PYTHON !"
    assert len(texte_riche.spans) == 2
    assert all(span.style == "bold black on yellow" for span in texte_riche.spans)


def test_surligner_terme_vide() -> None:
    texte_riche = _surligner_terme("Texte normal", "")
    assert texte_riche.plain == "Texte normal"
    assert len(texte_riche.spans) == 0


# --- 3. Tests de l'affichage en tableau (afficher_fichiers) ---

def test_afficher_fichiers_vide(monkeypatch) -> None:
    console_test = Console(record=True)
    monkeypatch.setattr(affichage, "console", console_test)

    afficher_fichiers([], dossier=Path("docs"))
    sortie = console_test.export_text()

    assert "0 fichier trouvé" in sortie
    assert "docs" in sortie


def test_afficher_fichiers_avec_resultats(monkeypatch, tmp_path: Path) -> None:
    console_test = Console(record=True, width=120)
    monkeypatch.setattr(affichage, "console", console_test)

    f1 = tmp_path / "rapport.txt"
    f1.write_text("contenu de test", encoding="utf-8")

    afficher_fichiers([f1], dossier=tmp_path)
    sortie = console_test.export_text()

    assert "1 fichier(s) trouvé(s)" in sortie
    assert "rapport.txt" in sortie
    assert "15 o" in sortie


# --- 4. Tests de l'affichage des encadrés (afficher_resultats_contenu) ---

def test_afficher_resultats_contenu_vide(monkeypatch) -> None:
    console_test = Console(record=True)
    monkeypatch.setattr(affichage, "console", console_test)

    afficher_resultats_contenu([], terme="introuvable")
    sortie = console_test.export_text()

    assert "aucune occurrence trouvée" in sortie
    assert "introuvable" in sortie


def test_afficher_resultats_contenu_avec_passages(monkeypatch) -> None:
    console_test = Console(record=True, width=120)
    monkeypatch.setattr(affichage, "console", console_test)

    res = Resultat(
        chemin=Path("notes/projet.md"),
        score=2.0,
        passages=[
            Fragment(texte="Première mention de Python.", ligne=3),
            Fragment(texte="Deuxième mention de python.", ligne=10),
        ],
    )

    afficher_resultats_contenu([res], terme="python", dossier=Path("notes"))
    sortie = console_test.export_text()

    assert "2 passage(s) trouvé(s) dans 1 fichier(s)" in sortie
    assert "projet.md" in sortie
    assert "score : 2" in sortie
    assert "[Ligne 3]" in sortie
    assert "[Ligne 10]" in sortie