"""Index en mémoire : recherche par extension, taille et date sans relire le disque."""

from filefinder.index.index_extension import IndexExtension
from filefinder.index.index_ordonne import IndexOrdonne
from filefinder.index.moteur_index import MoteurIndex
from filefinder.index.table_fichiers import InfosFichier, TableFichiers
from filefinder.index import stockage  # sauvegarder / charger en JSON

__all__ = [
    "IndexExtension",
    "IndexOrdonne",
    "InfosFichier",
    "MoteurIndex",
    "TableFichiers",
    "stockage",
]
