"""Moteur d'index en mémoire : on parcourt le dossier une fois, puis on cherche
sans relire le disque.

Les règles sont exactement celles des filtres (filtres.py) :
- extension insensible à la casse ;
- taille en octets, bornes incluses ;
- date de modification au jour près (date locale), bornes incluses.
"""

from datetime import date
from pathlib import Path

from filefinder.index.index_extension import IndexExtension
from filefinder.index.index_ordonne import IndexOrdonne
from filefinder.index.table_fichiers import TableFichiers
from filefinder.parcours import scanner_dossier


class MoteurIndex:
    def __init__(self):
        self.table = TableFichiers()
        self.index_extension = IndexExtension()
        self.index_taille = IndexOrdonne()
        self.index_date = IndexOrdonne()

    def construire(self, dossier: Path) -> None:
        """Parcourt le dossier et remplit la table et les trois index."""
        for chemin in scanner_dossier(dossier):
            identifiant = self.table.ajouter(chemin)
            if identifiant is None:
                continue  # fichier illisible : ignoré
            self.indexer(identifiant)

        self.finaliser()

    def indexer(self, identifiant: int) -> None:
        """Range un fichier déjà présent dans la table dans les trois index.

        Sert à la construction (depuis le disque) et au chargement (depuis le JSON).
        """
        infos = self.table.obtenir(identifiant)
        self.index_extension.ajouter(infos.extension, identifiant)
        self.index_taille.ajouter(infos.taille, identifiant)
        # FiltreDate compare des jours, pas des secondes : on indexe le jour.
        self.index_date.ajouter(date.fromtimestamp(infos.date), identifiant)

    def finaliser(self) -> None:
        """Un seul tri par index, une fois tous les fichiers ajoutés."""
        self.index_taille.finaliser()
        self.index_date.finaliser()

    def rechercher(
        self,
        extensions: list[str] | None = None,
        taille_min: int | None = None,
        taille_max: int | None = None,
        apres: date | None = None,
        avant: date | None = None,
    ) -> list[Path]:
        """Fichiers qui respectent tous les critères donnés, triés par chemin.

        Un critère à None est ignoré. Sans aucun critère : tous les fichiers.
        """
        # Un ensemble d'ids par critère donné.
        # "is not None" car 0 est une taille valide et [] une liste valide.
        ensembles = []
        if extensions is not None:
            ensembles.append(self.index_extension.chercher(extensions))
        if taille_min is not None or taille_max is not None:
            ensembles.append(self.index_taille.chercher_intervalle(taille_min, taille_max))
        if apres is not None or avant is not None:
            ensembles.append(self.index_date.chercher_intervalle(apres, avant))

        if not ensembles:
            ids = self.table.tous_les_ids()
        else:
            # Intersection : on ne garde que les ids présents dans tous les ensembles.
            ids = ensembles[0]
            for ensemble in ensembles[1:]:
                ids = ids & ensemble

        # Conversion id -> chemin, triée pour avoir un résultat stable.
        return sorted(self.table.obtenir(identifiant).chemin for identifiant in ids)
