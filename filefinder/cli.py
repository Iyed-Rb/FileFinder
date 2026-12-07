"""Lit les arguments du terminal et affiche les fichiers trouvés."""

import argparse
import sys
import time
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
from filefinder.index import MoteurIndex, stockage
from filefinder.parcours import scanner_dossier


def lire_date(texte: str) -> date:
    """Transforme "AAAA-MM-JJ" en date, ou lève ValueError avec un message lisible."""
    try:
        return datetime.strptime(texte, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(
            f"Date invalide : {texte} (format attendu : AAAA-MM-JJ)"
        ) from None


def creer_index(dossier: Path, reconstruire: bool) -> None:
    """--indexer et --reindexer : construit l'index du dossier et le sauvegarde."""
    if reconstruire:
        stockage.supprimer(dossier)
    elif stockage.index_existe(dossier):
        print("Un index existe déjà : utilisez --reindexer pour le reconstruire.")
        return

    moteur = MoteurIndex()
    # Chemin absolu : le JSON garde des chemins absolus.
    moteur.construire(dossier.resolve())
    stockage.sauvegarder(moteur, dossier)

    action = "recréé" if reconstruire else "créé"
    print(f"Index {action} : {len(moteur.table)} fichiers")


def chemins_comme_tapes(chemins: list[Path], dossier: Path) -> list[Path]:
    """Chemins absolus de l'index -> chemins relatifs au dossier tapé, comme rglob.

    Exemple : /home/.../exemples/cours.txt redevient exemples/cours.txt.
    """
    dossier_absolu = dossier.resolve()
    return [dossier / chemin.relative_to(dossier_absolu) for chemin in chemins]


def afficher_bilan(nombre: int, via_index: bool, duree: float, terminal: bool) -> None:
    """Dernière ligne : nombre de fichiers, méthode utilisée et temps de recherche.

    Hors terminal, elle va sur stderr : stdout ne garde que les chemins,
    un par ligne, pour pouvoir les envoyer à un autre programme.
    """
    methode = "via l'index" if via_index else "sans index"
    secondes = f"{duree:.2f}".replace(".", ",")  # virgule décimale
    texte = f"{nombre} fichier(s) trouvé(s) ({methode}, {secondes} s)"
    print(texte, file=sys.stdout if terminal else sys.stderr)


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
    # On ne peut pas demander les deux à la fois.
    groupe_index = parser.add_mutually_exclusive_group()
    groupe_index.add_argument(
        "--indexer",
        action="store_true",
        help="Construire l'index du dossier (rangé dans index/ à la racine du projet)",
    )
    groupe_index.add_argument(
        "--reindexer",
        action="store_true",
        help="Supprimer l'index du dossier et le reconstruire entièrement",
    )

    args = parser.parse_args()

    if args.exact and not args.nom:
        parser.error("--exact nécessite --nom")

    # Un texte vide serait trouvé dans toutes les lignes.
    if args.contenu is not None and not args.contenu.strip():
        parser.error("--contenu ne peut pas être vide")

    if not args.dossier.is_dir():
        parser.error(f"Dossier introuvable ou invalide : {args.dossier}")

    # Mode indexation : on construit l'index et on s'arrête là.
    if args.indexer or args.reindexer:
        creer_index(args.dossier, reconstruire=args.reindexer)
        return

    # Les filtres sont toujours construits : ils vérifient les options
    # (tailles, dates), même si la recherche passe ensuite par l'index.
    filtres = []
    date_min = None
    date_max = None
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

    # L'index ne connaît que l'extension, la taille et la date :
    # --nom et --contenu gardent l'ancienne méthode pour l'instant.
    via_index = not args.nom and args.contenu is None and stockage.index_existe(args.dossier)

    debut = time.perf_counter()  # le chargement du JSON compte dans le temps

    if via_index:
        try:
            moteur = stockage.charger(args.dossier)
        except ValueError as erreur:
            print(f"Attention : {erreur} Recherche sans index.", file=sys.stderr)
            via_index = False

    if via_index:
        trouves = moteur.rechercher(
            extensions=args.extension,
            taille_min=args.taille_min,
            taille_max=args.taille_max,
            apres=date_min,
            avant=date_max,
        )
        fichiers = chemins_comme_tapes(trouves, args.dossier)
    else:
        fichiers = appliquer_filtres(scanner_dossier(args.dossier), filtres)

    # Hors terminal (redirection, tube, tests), on garde un chemin par ligne.
    terminal = sys.stdout.isatty()

    if args.contenu is not None:
        # Les filtres d'abord, puis la recherche dans les fichiers restants.
        resultats = rechercher_contenu(fichiers, args.contenu)
        duree = time.perf_counter() - debut
        if terminal:
            afficher_resultats_contenu(resultats, args.contenu, args.dossier)
        else:
            for resultat in resultats:
                print(resultat.chemin)
        afficher_bilan(len(resultats), via_index, duree, terminal)
        return

    duree = time.perf_counter() - debut
    if terminal:
        afficher_fichiers(fichiers, args.dossier)
    else:
        for fichier in fichiers:
            print(fichier)
    afficher_bilan(len(fichiers), via_index, duree, terminal)
