"""Classe de base commune à tous les lecteurs de fichiers."""

from abc import ABC, abstractmethod
from pathlib import Path

from filefinder.modeles import Fragment


class Lecteur(ABC):
    """Lit un format de fichier et le découpe en fragments.

    Un lecteur ne fait que lire : il ne cherche rien et n'affiche rien.
    Chaque sous-classe indique dans `extensions` les formats qu'elle gère.
    """

    extensions: tuple[str, ...] = ()

    @abstractmethod
    def lire_fragments(self, chemin: Path) -> list[Fragment]:
        """Renvoie le contenu du fichier sous forme de fragments."""
