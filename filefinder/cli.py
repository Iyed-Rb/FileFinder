"""Lit les arguments du terminal et affiche les fichiers trouvés."""

import argparse
import os
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

from filefinder.affichage import (
    afficher_doublons,
    afficher_fichiers,
    afficher_resultats_contenu,
    afficher_resultats_requete,
    afficher_stats,
)
from rich.console import Console
from rich.progress import Progress

from filefinder.contenu import (
    contient_phrase,
    decouper_mots,
    rechercher_contenu,
    rechercher_dans_fichier,
    rechercher_mots,
    rechercher_phrase,
    lecteurs_par_defaut,
    vocabulaire,
)
from filefinder.doublons import trouver_doublons
from filefinder.filtres import (
    FiltreDate,
    FiltreExtension,
    FiltreNom,
    FiltreTaille,
    appliquer_filtres,
)
from filefinder.index import MoteurIndex, index_contenu, stockage
from filefinder.menu import lancer_menu
from filefinder.motifs import compiler_regex, rechercher_regex
from filefinder.parcours import scanner_dossier
from filefinder.modeles import Resultat
from filefinder.requetes import Mot, Noeud, Non, decouper_requete, executer_requete, lire_ou
from filefinder.stats import calculer_stats
from filefinder.suggestions import Suggestion

# Créé une fois : propose un mot proche quand --contenu ne trouve rien.
suggesteur = Suggestion()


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
        index_contenu.supprimer_base(dossier)
    elif stockage.index_existe(dossier):
        print("Un index existe déjà : utilisez --reindexer pour le reconstruire.")
        return

    # Sans FTS5, on construit quand même l'index JSON (noms, tailles, dates).
    avec_contenu = True
    try:
        index_contenu.verifier_fts5()
    except RuntimeError as erreur:
        print(f"Attention : {erreur}", file=sys.stderr)
        avec_contenu = False

    # Barre de progression sur stderr : stdout garde seulement le message final.
    console_erreurs = Console(stderr=True)
    with Progress(console=console_erreurs, disable=not console_erreurs.is_terminal) as barre:
        phase1 = barre.add_task("Phase 1 : parcours des fichiers", total=None)
        moteur = MoteurIndex()
        # Chemin absolu : le JSON garde des chemins absolus.
        moteur.construire(dossier.resolve())
        stockage.sauvegarder(moteur, dossier)
        barre.update(phase1, total=1, completed=1)

        if avec_contenu:
            table = moteur.table
            chemins = [table.obtenir(i).chemin for i in sorted(table.tous_les_ids())]
            phase2 = barre.add_task("Phase 2 : lecture du contenu", total=len(chemins))
            index_contenu.construire_base(
                dossier, chemins, avancer=lambda: barre.advance(phase2)
            )

    action = "recréé" if reconstruire else "créé"
    print(f"Index {action} : {len(moteur.table)} fichiers")


def chemins_comme_tapes(chemins: list[Path], dossier: Path) -> list[Path]:
    """Chemins absolus de l'index -> chemins relatifs au dossier tapé, comme rglob.

    Exemple : /home/.../exemples/cours.txt redevient exemples/cours.txt.

    Rapide : on enlève le début du texte du chemin (le dossier absolu) au lieu
    d'appeler relative_to, qui est lent ; le résultat est le même.
    """
    dossier_absolu = str(dossier.resolve())
    # « /home/moi/exemples » -> préfixe « /home/moi/exemples/ » (racine « / » : déjà fini par /).
    prefixe = dossier_absolu if dossier_absolu.endswith(os.sep) else dossier_absolu + os.sep
    resultat = []
    for chemin in chemins:
        texte = str(chemin)
        if texte.startswith(prefixe):
            resultat.append(dossier / texte[len(prefixe):])
        else:
            # Cas imprévu (chemin hors du dossier) : l'ancienne méthode, avec son erreur.
            resultat.append(dossier / chemin.relative_to(dossier_absolu))
    return resultat


def afficher_bilan(nombre: int, via_index: bool, duree: float, terminal: bool) -> None:
    """Dernière ligne : nombre de fichiers, méthode utilisée et temps de recherche.

    Hors terminal, elle va sur stderr : stdout ne garde que les chemins,
    un par ligne, pour pouvoir les envoyer à un autre programme.
    """
    methode = "via l'index" if via_index else "sans index"
    secondes = f"{duree:.2f}".replace(".", ",")  # virgule décimale
    texte = f"{nombre} fichier(s) trouvé(s) ({methode}, {secondes} s)"
    print(texte, file=sys.stdout if terminal else sys.stderr)


def afficher_suggestion(suggestion: str, terminal: bool) -> None:
    """« Vouliez-vous dire » ; hors terminal sur stderr, comme le bilan."""
    texte = f"Vouliez-vous dire : « {suggestion} » ?"
    print(texte, file=sys.stdout if terminal else sys.stderr)


def garder_candidats(candidats: list[Path], fichiers: list[Path], dossier: Path) -> list[Path]:
    """Candidats de l'index (absolus) qui sont aussi dans les fichiers filtrés.

    Renvoie des chemins comme tapés, triés : le même ordre que sans index.
    """
    filtres = set(fichiers)
    return sorted(c for c in chemins_comme_tapes(candidats, dossier) if c in filtres)


def fichiers_a_lire(texte: str, fichiers: list[Path], dossier: Path, avec_index: bool) -> list[Path]:
    """Fichiers à relire pour chercher le texte, triés par chemin.

    Sans index : tous les fichiers filtrés. Avec l'index : seulement les candidats.
    """
    if avec_index:
        candidats = index_contenu.candidats(dossier, texte)
        if candidats is not None:
            return garder_candidats(candidats, fichiers, dossier)
    return sorted(fichiers)


def chercher_mot(mot: str, fichiers: list[Path], dossier: Path, avec_index: bool) -> set[Path]:
    """Fichiers dont le contenu contient le mot (avec l'index : plus rapide, même résultat)."""
    a_lire = fichiers_a_lire(mot, fichiers, dossier, avec_index)
    return {resultat.chemin for resultat in rechercher_contenu(a_lire, mot)}


def mots_positifs(noeud: Noeud, sous_non: bool = False) -> list[str]:
    """Mots de la requête qui ne sont pas sous un NON (ceux qu'on surligne)."""
    if isinstance(noeud, Mot):
        return [] if sous_non else [noeud.texte]
    if isinstance(noeud, Non):
        return mots_positifs(noeud.enfant, sous_non=True)
    # Et / Ou : les deux côtés.
    return mots_positifs(noeud.gauche, sous_non) + mots_positifs(noeud.droite, sous_non)


def lancer_requete(
    requete: str, fichiers: list[Path], dossier: Path, terminal: bool, avec_index: bool
) -> int:
    """--requete : évalue la requête logique ; renvoie le nombre de fichiers trouvés.

    Lève ValueError si la requête est mal formée.
    """
    # executer_requete attend une fonction qui ne prend que le mot :
    # le lambda fixe les autres paramètres.
    correspondances = executer_requete(
        requete, fichiers, lambda mot: chercher_mot(mot, fichiers, dossier, avec_index)
    )
    if terminal:
        # La requête est valide (sinon ValueError plus haut) : on relit son arbre.
        arbre, _ = lire_ou(decouper_requete(requete), 0)
        mots = list(dict.fromkeys(mots_positifs(arbre)))  # sans doublons, dans l'ordre
        if mots:
            # Passages des mots positifs, en relisant seulement les fichiers trouvés.
            resultats = rechercher_mots(sorted(correspondances), mots)
            afficher_resultats_contenu(resultats, requete, dossier, termes=mots)
        else:
            afficher_resultats_requete(correspondances, requete, dossier)
    else:
        for chemin in sorted(correspondances):
            print(chemin)
    return len(correspondances)


def lancer_regex(
    regex: re.Pattern, motif: str, fichiers: list[Path], dossier: Path, terminal: bool
) -> int:
    """--regex : cherche la regex dans le contenu ; renvoie le nombre de fichiers trouvés."""
    resultats = rechercher_regex(fichiers, regex)
    if terminal:
        afficher_resultats_contenu(resultats, motif, dossier, regex=regex)
    else:
        for resultat in resultats:
            print(resultat.chemin)
    return len(resultats)


def lancer_phrase(
    phrase: str, fichiers: list[Path], dossier: Path, terminal: bool, avec_index: bool
) -> int:
    """--phrase : les mots de la phrase se suivent, dans l'ordre ; renvoie le nombre trouvé."""
    if avec_index:
        # L'index donne les candidats ; on vérifie avec la même fonction que sans index.
        candidats = garder_candidats(index_contenu.chercher_phrase(dossier, phrase), fichiers, dossier)
        lecteurs = lecteurs_par_defaut()
        trouves = [c for c in candidats if contient_phrase(c, phrase, lecteurs)]
    else:
        trouves = rechercher_phrase(fichiers, phrase)

    if terminal:
        lecteurs = lecteurs_par_defaut()
        resultats = []
        for chemin in trouves:
            resultat = rechercher_dans_fichier(chemin, phrase, lecteurs)
            if resultat is None:
                # Trouvée, mais pas telle quelle sur une seule ligne.
                resultat = Resultat(chemin=chemin, passages=[], score=0.0)
            resultats.append(resultat)
        afficher_resultats_contenu(
            resultats, phrase, dossier, sans_passage="(phrase répartie sur plusieurs lignes)"
        )
    else:
        for chemin in trouves:
            print(chemin)
    return len(trouves)


def lancer_doublons(fichiers: list[Path], dossier: Path, terminal: bool) -> int:
    """--doublons : affiche les groupes de copies ; renvoie le nombre de fichiers en double."""
    groupes = trouver_doublons(fichiers)
    if terminal:
        afficher_doublons(groupes, dossier)
    else:
        for groupe in groupes:
            for fichier in groupe:
                print(fichier)
    return sum(len(groupe) for groupe in groupes)


def lancer_stats(fichiers: list[Path], dossier: Path, terminal: bool) -> int:
    """--stats : affiche les statistiques ; renvoie le nombre de fichiers analysés."""
    stats = calculer_stats(fichiers)
    if terminal:
        afficher_stats(stats, dossier)
    else:
        print(
            f"fichiers={stats.nombre_fichiers} "
            f"taille_totale={stats.taille_totale} "
            f"vides={stats.fichiers_vides}"
        )
    return stats.nombre_fichiers


def main(argv: list[str] | None = None):
    """argv : les options (sans « scanner.py ») ; None = celles du terminal.

    Le menu (mode libre, phrase, requête, doublons) appelle main avec sa propre liste.
    """
    if argv is None:
        argv = sys.argv[1:]

    # Sans aucun argument : le menu interactif au lieu des options.
    if not argv:
        lancer_menu()
        return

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
    # Un seul mode à la fois : contenu, requête, doublons ou statistiques.
    groupe_mode = parser.add_mutually_exclusive_group()
    groupe_mode.add_argument(
        "--contenu",
        metavar="TEXTE",
        help="Texte à rechercher à l'intérieur des fichiers (.txt, .pdf, .docx, .xlsx)",
    )
    groupe_mode.add_argument(
        "--requete",
        metavar="EXPR",
        help="Requête logique sur le contenu, ex. : python ET (liste OU NON pointeur)",
    )
    groupe_mode.add_argument(
        "--phrase",
        metavar="TEXTE",
        help="Mots qui se suivent dans cet ordre, ex. : \"liste chaînée\"",
    )
    groupe_mode.add_argument(
        "--regex",
        metavar="EXPR",
        help="Expression régulière à chercher dans le contenu, ex. : \"TD \\d+\" (casse respectée)",
    )
    groupe_mode.add_argument(
        "--doublons",
        action="store_true",
        help="Rechercher les fichiers ayant exactement le même contenu",
    )
    groupe_mode.add_argument(
        "--stats",
        action="store_true",
        help="Afficher les statistiques des fichiers filtrés",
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

    args = parser.parse_args(argv)

    if args.exact and not args.nom:
        parser.error("--exact nécessite --nom")

    # Un texte vide serait trouvé dans toutes les lignes.
    if args.contenu is not None and not args.contenu.strip():
        parser.error("--contenu ne peut pas être vide")

    if args.requete is not None and not args.requete.strip():
        parser.error("--requete ne peut pas être vide")

    if args.phrase is not None and not decouper_mots(args.phrase):
        parser.error("--phrase doit contenir au moins un mot")

    # La regex est compilée tout de suite : une erreur s'affiche avant toute recherche.
    regex = None
    if args.regex is not None:
        try:
            regex = compiler_regex(args.regex)
        except ValueError as erreur:
            parser.error(str(erreur))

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

    # L'index JSON connaît l'extension, la taille, la date et les chemins (donc les noms).
    # --contenu, --requete et --phrase ont aussi besoin de l'index du contenu (.db).
    # --regex garde l'ancienne méthode (relire tous les fichiers).
    lit_contenu = (
        args.contenu is not None or args.requete is not None or args.phrase is not None
    )
    via_index = (
        args.regex is None
        and stockage.index_existe(args.dossier)
        and (not lit_contenu or index_contenu.base_existe(args.dossier))
    )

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
        if args.nom:
            # Le nom (jokers compris) est filtré en mémoire avec le même FiltreNom
            # que la méthode sans index : même résultat, sans relire le disque.
            fichiers = appliquer_filtres(fichiers, [FiltreNom(args.nom, exact=args.exact)])
    else:
        fichiers = appliquer_filtres(scanner_dossier(args.dossier), filtres)

    # Hors terminal (redirection, tube, tests), on garde un chemin par ligne.
    terminal = sys.stdout.isatty()

    if args.stats:
        nombre = lancer_stats(fichiers, args.dossier, terminal)
        afficher_bilan(nombre, via_index, time.perf_counter() - debut, terminal)
        return

    if args.doublons:
        nombre = lancer_doublons(fichiers, args.dossier, terminal)
        afficher_bilan(nombre, via_index, time.perf_counter() - debut, terminal)
        return

    if args.requete is not None:
        try:
            nombre = lancer_requete(args.requete, fichiers, args.dossier, terminal, via_index)
        except ValueError as erreur:
            parser.error(str(erreur))
        afficher_bilan(nombre, via_index, time.perf_counter() - debut, terminal)
        return

    if args.phrase is not None:
        nombre = lancer_phrase(args.phrase, fichiers, args.dossier, terminal, via_index)
        afficher_bilan(nombre, via_index, time.perf_counter() - debut, terminal)
        return

    if regex is not None:
        nombre = lancer_regex(regex, args.regex, fichiers, args.dossier, terminal)
        afficher_bilan(nombre, via_index, time.perf_counter() - debut, terminal)
        return

    if args.contenu is not None:
        # Les filtres d'abord, puis la recherche dans les fichiers restants
        # (avec l'index : seulement les candidats ; triés par chemin dans les deux cas).
        a_lire = fichiers_a_lire(args.contenu, fichiers, args.dossier, via_index)
        resultats = rechercher_contenu(a_lire, args.contenu)
        suggestion = None
        if not resultats:
            # Le vocabulaire vient toujours des fichiers filtrés, relus ici (mots avec
            # accents) : même suggestion avec ou sans index. Pas de relance automatique.
            suggestion = suggesteur.suggerer(args.contenu, vocabulaire(fichiers))
        duree = time.perf_counter() - debut
        if terminal:
            afficher_resultats_contenu(resultats, args.contenu, args.dossier)
        else:
            for resultat in resultats:
                print(resultat.chemin)
        if suggestion is not None:
            afficher_suggestion(suggestion, terminal)
        afficher_bilan(len(resultats), via_index, duree, terminal)
        return

    duree = time.perf_counter() - debut
    if terminal:
        afficher_fichiers(fichiers, args.dossier)
    else:
        for fichier in fichiers:
            print(fichier)
    afficher_bilan(len(fichiers), via_index, duree, terminal)
