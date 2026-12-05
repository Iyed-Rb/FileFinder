"""Lit les arguments du terminal et affiche les fichiers trouvés."""

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

from filefinder.affichage import afficher_fichiers, afficher_resultats_contenu
from filefinder.contenu import rechercher_contenu
from filefinder.filtres import (
    FiltreDate,
    FiltreExtension,
    FiltreNom,
    FiltreTaille,
    appliquer_filtres,
)
from filefinder.parcours import scanner_dossier


def lire_date(texte: str) -> date:
    """Transforme "AAAA-MM-JJ" en date, ou lève ValueError avec un message lisible."""
    try:
        return datetime.strptime(texte, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(
            f"Date invalide : {texte} (format attendu : AAAA-MM-JJ)"
        ) from None


def main():
    parser = argparse.ArgumentParser(
        description="Rechercher des fichiers"
    )

    parser.add_argument(
        "dossier",
        type=Path,
        help="Dossier à parcourir",
    )
    parser.add_argument(
        "--extension",
        nargs="+",
        help="Une ou plusieurs extensions à rechercher, exemple : .txt .pdf",
    )
    parser.add_argument(
        "--nom",
        help="Texte à rechercher dans le nom du fichier",
    )
    parser.add_argument(
        "--exact",
        action="store_true",
        help="Rechercher le nom complet, extension comprise",
    )
    parser.add_argument(
        "--taille-min",
        type=int,
        help="Taille minimale en octets (incluse)",
    )
    parser.add_argument(
        "--taille-max",
        type=int,
        help="Taille maximale en octets (incluse)",
    )
    parser.add_argument(
        "--apres",
        help="Modifié ce jour-là ou après, format AAAA-MM-JJ",
    )
    parser.add_argument(
        "--avant",
        help="Modifié ce jour-là ou avant, format AAAA-MM-JJ",
    )
    parser.add_argument(
        "--contenu",
        metavar="TEXTE",
        help="Texte à rechercher à l'intérieur des fichiers (.txt, .pdf)",
    )

    args = parser.parse_args()

    if args.exact and not args.nom:
        parser.error("--exact nécessite --nom")

    # Un texte vide serait trouvé dans toutes les lignes.
    if args.contenu is not None and not args.contenu.strip():
        parser.error("--contenu ne peut pas être vide")

    if not args.dossier.is_dir():
        parser.error(f"Dossier introuvable ou invalide : {args.dossier}")

    filtres = []
    try:
        if args.extension:
            filtres.append(FiltreExtension(args.extension))
        if args.nom:
            filtres.append(FiltreNom(args.nom, exact=args.exact))
        # "is not None" car 0 est une taille valide.
        if args.taille_min is not None or args.taille_max is not None:
            filtres.append(FiltreTaille(args.taille_min, args.taille_max))
        if args.apres or args.avant:
            date_min = lire_date(args.apres) if args.apres else None
            date_max = lire_date(args.avant) if args.avant else None
            filtres.append(FiltreDate(date_min, date_max))
    except ValueError as erreur:
        parser.error(str(erreur))

    fichiers = appliquer_filtres(scanner_dossier(args.dossier), filtres)

    # Hors terminal (redirection, tube, tests), on garde un chemin par ligne.
    terminal = sys.stdout.isatty()

    if args.contenu is not None:
        # Les filtres d'abord, puis la recherche dans les fichiers restants.
        resultats = rechercher_contenu(fichiers, args.contenu)
        if terminal:
            afficher_resultats_contenu(resultats, args.contenu, args.dossier)
        else:
            for resultat in resultats:
                print(resultat.chemin)
    elif terminal:
        afficher_fichiers(fichiers, args.dossier)
    else:
        for fichier in fichiers:
            print(fichier)
