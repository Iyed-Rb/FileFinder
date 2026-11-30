"""Lecteurs de fichiers : une classe par format, toutes dérivées de Lecteur."""

from filefinder.lecteurs.base import Lecteur
from filefinder.lecteurs.pdf import LecteurPdf
from filefinder.lecteurs.texte import LecteurTexte

__all__ = ["Lecteur", "LecteurPdf", "LecteurTexte"]
