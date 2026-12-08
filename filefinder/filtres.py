"""Filtres sur les fichiers : chaque filtre dit s'il garde un chemin ou non."""

from abc import ABC, abstractmethod
from datetime import date
from pathlib import Path

from filefinder.motifs import correspond
from filefinder.normalisation import Normalisateur

# Créé une fois : « resume » trouve « Résumé.pdf » (sans majuscules ni accents).
normalisateur = Normalisateur()


class Filtre(ABC):
    @abstractmethod
    def accepte(self, chemin: Path) -> bool:
        """Renvoie True si le fichier passe le filtre."""


def appliquer_filtres(fichiers: list[Path], filtres: list[Filtre]) -> list[Path]:
    """Garde les fichiers acceptés par tous les filtres, dans le même ordre."""
    return [
        fichier
        for fichier in fichiers
        if all(filtre.accepte(fichier) for filtre in filtres)
    ]


class FiltreExtension(Filtre):
    """Une ou plusieurs extensions, avec ou sans point, sans tenir compte des majuscules.

    Avec une liste vide, aucun fichier n'est accepté.
    """

    def __init__(self, extensions: list[str]):
        self.extensions = {
            "." + extension.lower().lstrip(".")
            for extension in extensions
        }

    def accepte(self, chemin: Path) -> bool:
        return chemin.suffix.lower() in self.extensions


class FiltreNom(Filtre):
    """Texte contenu dans le nom du fichier, ou nom complet si exact=True.

    Sans tenir compte des majuscules ni des accents (B3).
    Avec des jokers (* ou ?), le nom ENTIER doit correspondre au motif (B10) :
    « td_*.pdf » garde td_recursivite.pdf mais pas mon_td_1.pdf.
    """

    def __init__(self, nom: str, exact: bool = False):
        self.nom = normalisateur.normaliser(nom)
        self.exact = exact

    def accepte(self, chemin: Path) -> bool:
        nom_fichier = normalisateur.normaliser(chemin.name)

        # correspond respecte la casse : les deux côtés sont déjà normalisés
        # (minuscules, sans accents).
        if "*" in self.nom or "?" in self.nom:
            return correspond(nom_fichier, self.nom)

        if self.exact:
            return nom_fichier == self.nom
        return self.nom in nom_fichier


class FiltreTaille(Filtre):
    """Taille en octets, bornes incluses.

    Un fichier dont on ne peut pas lire les informations (absent, sans droit) est refusé.
    """

    def __init__(self, taille_min: int | None = None, taille_max: int | None = None):
        if taille_min is not None and taille_min < 0:
            raise ValueError("La taille minimale doit être positive ou nulle.")

        if taille_max is not None and taille_max < 0:
            raise ValueError("La taille maximale doit être positive ou nulle.")

        if (
            taille_min is not None
            and taille_max is not None
            and taille_min > taille_max
        ):
            raise ValueError("La taille minimale dépasse la taille maximale.")

        self.taille_min = taille_min
        self.taille_max = taille_max

    def accepte(self, chemin: Path) -> bool:
        try:
            taille = chemin.stat().st_size
        except OSError:
            return False

        if self.taille_min is not None and taille < self.taille_min:
            return False
        if self.taille_max is not None and taille > self.taille_max:
            return False
        return True


class FiltreDate(Filtre):
    """Date de modification (au jour près), bornes incluses.

    Un fichier dont on ne peut pas lire les informations (absent, sans droit) est refusé.
    """

    def __init__(self, date_min: date | None = None, date_max: date | None = None):
        if (
            date_min is not None
            and date_max is not None
            and date_min > date_max
        ):
            raise ValueError("La date minimale dépasse la date maximale.")

        self.date_min = date_min
        self.date_max = date_max

    def accepte(self, chemin: Path) -> bool:
        try:
            horodatage = chemin.stat().st_mtime
        except OSError:
            return False
        date_modification = date.fromtimestamp(horodatage)

        if self.date_min is not None and date_modification < self.date_min:
            return False
        if self.date_max is not None and date_modification > self.date_max:
            return False
        return True
