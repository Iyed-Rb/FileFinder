"""Doublons : fichiers au contenu identique.

On regroupe d'abord par taille (rapide), puis on ne calcule l'empreinte
SHA-256 que des fichiers qui ont la même taille qu'un autre.
"""

import hashlib
from collections import defaultdict
from pathlib import Path

TAILLE_BLOC = 65536


def calculer_hash(chemin: Path) -> str:
    """Empreinte SHA-256 du fichier, lu par blocs pour ne pas tout charger en mémoire."""
    empreinte = hashlib.sha256()
    with chemin.open("rb") as fichier:
        while bloc := fichier.read(TAILLE_BLOC):
            empreinte.update(bloc)
    return empreinte.hexdigest()


def trouver_doublons(fichiers: list[Path]) -> list[list[Path]]:
    """Groupes d'au moins deux fichiers au contenu identique ; illisibles ignorés."""
    par_taille: dict[int, list[Path]] = defaultdict(list)
    for chemin in fichiers:
        try:
            taille = chemin.stat().st_size
        except OSError:
            continue
        par_taille[taille].append(chemin)

    par_hash: dict[str, list[Path]] = defaultdict(list)
    for groupe_taille in par_taille.values():
        if len(groupe_taille) < 2:
            continue
        for chemin in groupe_taille:
            try:
                empreinte = calculer_hash(chemin)
            except OSError:
                continue
            par_hash[empreinte].append(chemin)

    return [groupe for groupe in par_hash.values() if len(groupe) >= 2]
