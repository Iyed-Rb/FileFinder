"""Lecteurs de fichiers : une classe par format, toutes dérivées de Lecteur."""

from filefinder.lecteurs.base import Lecteur
from filefinder.lecteurs.docx import LecteurDocx
from filefinder.lecteurs.excel import LecteurExcel
from filefinder.lecteurs.pdf import LecteurPdf
from filefinder.lecteurs.texte import LecteurTexte

__all__ = ["Lecteur", "LecteurDocx", "LecteurExcel", "LecteurPdf", "LecteurTexte"]
