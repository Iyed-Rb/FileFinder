"""Table des fichiers indexés : chaque fichier reçoit un numéro (id) 1, 2, 3...

Les index ne stockent que ces ids ; la table permet de retrouver
le chemin et les informations d'un fichier à partir de son id.
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class InfosFichier:
    """Informations lues une seule fois sur un fichier."""

    chemin: Path
    taille: int  # en octets (st_size)
    date: float  # date de modification brute (st_mtime), en secondes
    extension: str  # dernier suffixe en minuscules, "" si pas d'extension


class TableFichiers:
    """Associe un id (entier) aux informations d'un fichier."""

    def __init__(self):
        self.fichiers: dict[int, InfosFichier] = {}
        self.prochain_id = 1

    def ajouter(self, chemin: Path) -> int | None:
        """Ajoute un fichier et renvoie son id, ou None s'il est illisible.

        Un seul appel à stat() : taille et date viennent du même résultat.
        """
        try:
            informations = chemin.stat()
        except OSError:
            # Fichier absent ou sans droit : on l'ignore, comme les filtres.
            return None

        return self.ajouter_infos(
            InfosFichier(
                chemin=chemin,
                taille=informations.st_size,
                date=informations.st_mtime,
                extension=chemin.suffix.lower(),
            )
        )

    def ajouter_infos(self, infos: InfosFichier) -> int:
        """Range des informations déjà connues (ex. lues dans un JSON), sans stat().

        Renvoie l'id attribué.
        """
        identifiant = self.prochain_id
        self.fichiers[identifiant] = infos
        self.prochain_id += 1
        return identifiant

    def obtenir(self, identifiant: int) -> InfosFichier:
        """Renvoie les informations du fichier (KeyError si l'id est inconnu)."""
        return self.fichiers[identifiant]

    def tous_les_ids(self) -> set[int]:
        return set(self.fichiers)

    def __len__(self) -> int:
        return len(self.fichiers)
