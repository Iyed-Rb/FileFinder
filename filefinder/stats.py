"""Statistiques sur une liste de fichiers : nombre, tailles, extensions."""

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Statistiques:
    """Résultat de calculer_stats."""

    nombre_fichiers: int = 0
    taille_totale: int = 0
    par_extension: Counter[str] = field(default_factory=Counter)
    taille_par_extension: Counter[str] = field(default_factory=Counter)
    plus_gros: list[tuple[Path, int]] = field(default_factory=list)
    fichiers_vides: int = 0
    plus_recent: tuple[Path, float] | None = None


def calculer_stats(fichiers: list[Path]) -> Statistiques:
    """Calcule les statistiques d'une liste de fichiers."""
    stats = Statistiques()
    tailles_fichiers: list[tuple[Path, int]] = []

    for chemin in fichiers:
        stats.nombre_fichiers += 1

        ext = chemin.suffix.lower() if chemin.suffix else "(sans extension)"
        stats.par_extension[ext] += 1

        try:
            infos = chemin.stat()
        except OSError:
            continue

        taille = infos.st_size
        stats.taille_totale += taille
        stats.taille_par_extension[ext] += taille
        tailles_fichiers.append((chemin, taille))

        if taille == 0:
            stats.fichiers_vides += 1

        if stats.plus_recent is None or infos.st_mtime > stats.plus_recent[1]:
            stats.plus_recent = (chemin, infos.st_mtime)

    tailles_fichiers.sort(key=lambda item: item[1], reverse=True)
    stats.plus_gros = tailles_fichiers[:3]
    return stats
