"""LecteurDocx : un paragraphe non vide = un Fragment (numéroté à partir de 1)."""

import pytest
from docx import Document
from docx.opc.exceptions import PackageNotFoundError

from filefinder.lecteurs import LecteurDocx
from filefinder.modeles import Fragment


def test_lit_paragraphes(tmp_path):
    chemin = tmp_path / "cours.docx"
    doc = Document()
    doc.add_paragraph("Introduction")
    doc.add_paragraph("")  # paragraphe vide ignoré
    doc.add_paragraph("Chapitre 1")
    doc.save(chemin)

    assert LecteurDocx().lire_fragments(chemin) == [
        Fragment(texte="Introduction", ligne=1),
        Fragment(texte="Chapitre 1", ligne=3),
    ]


def test_document_vide(tmp_path):
    chemin = tmp_path / "vide.docx"
    Document().save(chemin)

    assert LecteurDocx().lire_fragments(chemin) == []


def test_fichier_absent(tmp_path):
    # Selon la version de python-docx : FileNotFoundError (récentes) ou PackageNotFoundError.
    with pytest.raises((FileNotFoundError, PackageNotFoundError)):
        LecteurDocx().lire_fragments(tmp_path / "absent.docx")