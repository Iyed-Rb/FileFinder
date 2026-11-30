"""Fixtures partagées par tous les tests.

Tout est créé dans tmp_path : aucun test ne dépend des fichiers de exemples/.
"""

from pathlib import Path

import pymupdf
import pytest


@pytest.fixture
def dossier_exemple(tmp_path: Path) -> Path:
    """Petite arborescence qui ressemble à exemples/, avec un sous-dossier."""
    (tmp_path / "archives").mkdir()
    for nom in [
        "cours.txt",
        "notes.md",
        "Rapport.PDF",
        "archives/ancien.txt",
        "archives/ancien_rapport.txt",
    ]:
        (tmp_path / nom).write_text("contenu", encoding="utf-8")
    return tmp_path


@pytest.fixture
def fichier_txt(tmp_path: Path) -> Path:
    chemin = tmp_path / "cours.txt"
    chemin.write_text("Introduction\nLes listes\nLes dictionnaires\n", encoding="utf-8")
    return chemin


@pytest.fixture
def fichier_txt_vide(tmp_path: Path) -> Path:
    chemin = tmp_path / "vide.txt"
    chemin.write_text("", encoding="utf-8")
    return chemin


@pytest.fixture
def creer_pdf(tmp_path: Path):
    """Fabrique de PDF : une page par texte donné ("" donne une page blanche)."""

    def _creer(nom: str, pages: list[str]) -> Path:
        chemin = tmp_path / nom
        with pymupdf.open() as document:
            for texte in pages:
                page = document.new_page()
                if texte:
                    page.insert_text((72, 72), texte)
            document.save(chemin)
        return chemin

    return _creer


@pytest.fixture
def creer_fichier(tmp_path: Path):
    """Fabrique de fichiers d'une taille donnée, en octets."""

    def _creer(nom: str, taille: int) -> Path:
        chemin = tmp_path / nom
        chemin.write_text("a" * taille)
        return chemin

    return _creer
