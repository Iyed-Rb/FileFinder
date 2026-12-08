"""Menu interactif et tutoriel : utiliser FileFinder sans connaître les options.

Le menu ne recalcule rien : chaque action demande des informations avec input(),
puis appelle les fonctions qui existent déjà (scanner_dossier, filtres, recherches,
affichage). Les options en ligne de commande restent pour les utilisateurs pressés.

Pour les tests, deux choses sont injectables : le chemin du fichier de config et la
fonction qui lit au clavier (`lire`, par défaut input).
"""

import importlib
import json
import shlex
from collections.abc import Callable
from datetime import date
from pathlib import Path

from rich.markup import escape
from rich.panel import Panel

from filefinder import affichage
from filefinder.contenu import rechercher_contenu
from filefinder.filtres import (
    FiltreDate,
    FiltreExtension,
    FiltreNom,
    FiltreTaille,
    appliquer_filtres,
)
from filefinder.index import index_contenu, stockage
from filefinder.motifs import compiler_regex, rechercher_regex
from filefinder.parcours import scanner_dossier

Lecture = Callable[[str], str]

# Entrée sur laquelle on ne peut pas agir : le texte est affiché en gris.
BIENTOT = "(bientôt)"

TUTORIEL = (
    "FileFinder cherche des fichiers dans un dossier et ses sous-dossiers.\n"
    "Les recherches se font avec les numéros du menu, sans rien à retenir.",
    "Trois façons de chercher :\n"
    "  - par nom : « cours » ou avec des jokers, « td_*.pdf » (* = n'importe quoi,\n"
    "    ? = un seul caractère) ;\n"
    "  - dans le contenu : le texte exact, avec les passages surlignés ;\n"
    "  - avec une regex : une forme de texte, par exemple « Exercice \\d ».",
    "Encore d'autres recherches :\n"
    "  - phrase exacte : les mots qui se suivent, ex. « liste chaînée » ;\n"
    "  - requête : des mots avec ET / OU / NON, ex. « python ET NON pointeur » ;\n"
    "  - doublons : les fichiers qui ont exactement le même contenu ;\n"
    "  - mode libre : les options de la ligne de commande,\n"
    "    ex. « --nom \"td_*\" --extension .pdf ».\n"
    "En haut du menu, « Index : oui / non » dit si le dossier est indexé\n"
    "(plus rapide) ; l'entrée « Mettre à jour l'index » le crée.",
    "Les utilisateurs pressés peuvent tout faire en une ligne :\n\n"
    "  python scanner.py exemples --extension .pdf --contenu récursivité\n\n"
    "Tapez 12 dans le menu pour revoir ce tutoriel, 0 pour quitter.",
)


# --- configuration (~/.filefinder/config.json) --------------------------------


def chemin_config_defaut() -> Path:
    """Chemin du fichier de config dans le dossier personnel de l'utilisateur."""
    return Path.home() / ".filefinder" / "config.json"


def lire_config(chemin: Path) -> dict:
    """Lit la config ; fichier absent, illisible ou abîmé : on renvoie {}."""
    try:
        with open(chemin, encoding="utf-8") as fichier:
            config = json.load(fichier)
    except (OSError, ValueError):  # JSONDecodeError et UnicodeDecodeError sont des ValueError
        return {}
    return config if isinstance(config, dict) else {}


def ecrire_config(chemin: Path, config: dict) -> None:
    """Écrit la config en JSON, en créant le dossier si besoin."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(config, fichier, ensure_ascii=False, indent=2)


def _sauver_config(etat: dict) -> None:
    """Enregistre la config ; si c'est impossible (dossier en lecture seule), on continue."""
    try:
        ecrire_config(etat["chemin_config"], etat["config"])
    except OSError:
        pass


# --- petits outils de saisie ---------------------------------------------------


def _dire(message: str) -> None:
    affichage.console.print(message)


def _erreur(message: str) -> None:
    _dire(f"[red]{escape(message)}[/red]")


def _demander_texte(lire: Lecture, invite: str) -> str:
    """Demande un texte ; une réponse vide est refusée avec un message."""
    texte = lire(invite).strip()
    if not texte:
        _erreur("Saisie vide : retour au menu.")
    return texte


def _demander_optionnel(lire: Lecture, invite: str, convertir: Callable):
    """Demande une valeur facultative (Entrée = on ignore) et redemande si elle est invalide.

    `convertir` transforme le texte ou lève ValueError avec un message à afficher.
    """
    while True:
        texte = lire(invite).strip()
        if not texte:
            return None
        try:
            return convertir(texte)
        except ValueError as erreur:
            _erreur(str(erreur))


def _convertir_taille(texte: str) -> int:
    try:
        taille = int(texte)
    except ValueError:
        raise ValueError(f"Taille invalide : {texte} (nombre entier d'octets attendu).") from None
    if taille < 0:
        raise ValueError("La taille doit être positive ou nulle.")
    return taille


def _convertir_date(texte: str) -> date:
    # Import tardif : cli importe ce module, donc un import en haut serait circulaire.
    from filefinder.cli import lire_date

    return lire_date(texte)


def _convertir_extensions(texte: str) -> list[str]:
    # « .txt, pdf » ou « .txt pdf » : virgules et espaces sont acceptés.
    extensions = texte.replace(",", " ").split()
    if not extensions:
        raise ValueError("Extension invalide.")
    return extensions


# --- actions du menu -------------------------------------------------------------


def _action_nom(etat: dict, lire: Lecture) -> None:
    texte = _demander_texte(lire, "Nom à chercher (jokers * et ? acceptés) : ")
    if not texte:
        return
    fichiers = appliquer_filtres(scanner_dossier(etat["dossier"]), [FiltreNom(texte)])
    affichage.afficher_fichiers(fichiers, etat["dossier"])


def _action_contenu(etat: dict, lire: Lecture) -> None:
    texte = _demander_texte(lire, "Texte à chercher : ")
    if not texte:
        return
    resultats = rechercher_contenu(scanner_dossier(etat["dossier"]), texte)
    affichage.afficher_resultats_contenu(resultats, texte, etat["dossier"])


def _action_regex(etat: dict, lire: Lecture) -> None:
    motif = _demander_texte(lire, "Expression régulière : ")
    if not motif:
        return
    try:
        regex = compiler_regex(motif)
    except ValueError as erreur:
        _erreur(str(erreur))
        return
    resultats = rechercher_regex(scanner_dossier(etat["dossier"]), regex)
    affichage.afficher_resultats_contenu(resultats, motif, etat["dossier"], regex=regex)


def _action_filtrer(etat: dict, lire: Lecture) -> None:
    _dire("[dim]Entrée vide = ne pas filtrer sur ce critère.[/dim]")
    extensions = _demander_optionnel(lire, "Extension(s) (ex. .pdf .txt) : ", _convertir_extensions)
    taille_min = _demander_optionnel(lire, "Taille minimale en octets : ", _convertir_taille)
    taille_max = _demander_optionnel(lire, "Taille maximale en octets : ", _convertir_taille)
    apres = _demander_optionnel(lire, "Modifié à partir du (AAAA-MM-JJ) : ", _convertir_date)
    avant = _demander_optionnel(lire, "Modifié jusqu'au (AAAA-MM-JJ) : ", _convertir_date)

    filtres = []
    try:
        if extensions:
            filtres.append(FiltreExtension(extensions))
        if taille_min is not None or taille_max is not None:
            filtres.append(FiltreTaille(taille_min, taille_max))
        if apres is not None or avant is not None:
            filtres.append(FiltreDate(apres, avant))
    except ValueError as erreur:  # par exemple : minimum plus grand que le maximum
        _erreur(str(erreur))
        return

    fichiers = appliquer_filtres(scanner_dossier(etat["dossier"]), filtres)
    affichage.afficher_fichiers(fichiers, etat["dossier"])


def _stats_disponibles() -> bool:
    """Vrai quand les statistiques (lot 1) sont présentes dans le projet."""
    try:
        stats = importlib.import_module("filefinder.stats")
    except ImportError:
        return False
    return hasattr(stats, "calculer_stats") and hasattr(affichage, "afficher_stats")


def _action_stats(etat: dict, lire: Lecture) -> None:
    if not _stats_disponibles():
        _dire("[dim]Les statistiques arrivent bientôt.[/dim]")
        return
    from filefinder.stats import calculer_stats

    statistiques = calculer_stats(scanner_dossier(etat["dossier"]))
    affichage.afficher_stats(statistiques, etat["dossier"])


def _action_dossier(etat: dict, lire: Lecture) -> None:
    texte = _demander_texte(lire, "Nouveau dossier : ")
    if not texte:
        return
    dossier = Path(texte).expanduser()
    if not dossier.is_dir():
        _erreur(f"Dossier introuvable ou invalide : {texte}")
        return
    etat["dossier"] = dossier
    etat["config"]["dernier_dossier"] = str(dossier)
    _sauver_config(etat)


def _action_tutoriel(etat: dict, lire: Lecture) -> None:
    afficher_tutoriel(lire)


def _action_index(etat: dict, lire: Lecture) -> None:
    # Même chose que « --reindexer ». Import tardif : cli importe ce module.
    from filefinder.cli import creer_index

    creer_index(etat["dossier"], reconstruire=True)


def _lancer_cli(etat: dict, options: list[str]) -> None:
    """Lance la ligne de commande sur le dossier du menu : même chemin, même affichage.

    Le dossier est toujours donné en premier : main ne relance donc jamais le menu.
    Une erreur d'option ou --help (SystemExit) ramène au menu au lieu de quitter.
    """
    # Import tardif : cli importe ce module.
    from filefinder.cli import main

    try:
        main([str(etat["dossier"]), *options])
    except SystemExit:
        pass  # le message d'erreur (ou l'aide) est déjà affiché


def _action_phrase(etat: dict, lire: Lecture) -> None:
    texte = _demander_texte(lire, "Phrase exacte : ")
    if texte:
        _lancer_cli(etat, ["--phrase", texte])


def _action_requete(etat: dict, lire: Lecture) -> None:
    texte = _demander_texte(lire, "Requête (ET / OU / NON, parenthèses) : ")
    if texte:
        _lancer_cli(etat, ["--requete", texte])


def _action_doublons(etat: dict, lire: Lecture) -> None:
    _lancer_cli(etat, ["--doublons"])


def _action_libre(etat: dict, lire: Lecture) -> None:
    ligne = lire('Options (ex. --nom "td_*" --extension .pdf, Entrée = retour) : ').strip()
    if not ligne:
        return
    try:
        options = shlex.split(ligne)  # découpe comme le terminal, guillemets compris
    except ValueError:
        _erreur("Guillemet non fermé : vérifiez vos guillemets.")
        return
    _lancer_cli(etat, options)


def _action_quitter(etat: dict, lire: Lecture) -> None:
    etat["continuer"] = False


# Numéro tapé -> (libellé, fonction). Pour ajouter une entrée : une ligne ici.
ACTIONS: dict[str, tuple[str, Callable[[dict, Lecture], None]]] = {
    "1": ("Rechercher par nom (jokers * et ?)", _action_nom),
    "2": ("Rechercher dans le contenu", _action_contenu),
    "3": ("Phrase exacte", _action_phrase),
    "4": ("Requête (ET / OU / NON)", _action_requete),
    "5": ("Rechercher avec une regex", _action_regex),
    "6": ("Filtrer (extension, taille, date)", _action_filtrer),
    "7": ("Trouver les doublons", _action_doublons),
    "8": ("Statistiques du dossier", _action_stats),
    "9": ("Mode libre (options comme en ligne de commande)", _action_libre),
    "10": ("Changer de dossier", _action_dossier),
    "11": ("Mettre à jour l'index", _action_index),
    "12": ("Revoir le tutoriel", _action_tutoriel),
    "0": ("Quitter", _action_quitter),
}


def _libelle(numero: str) -> str:
    """Libellé affiché, grisé avec « (bientôt) » si la fonctionnalité n'existe pas encore."""
    libelle = ACTIONS[numero][0]
    if ACTIONS[numero][1] is _action_stats and not _stats_disponibles():
        return f"[dim]{numero}. {libelle} {BIENTOT}[/dim]"
    return f"[bold]{numero}.[/bold] {libelle}"


# --- tutoriel, menu, boucle principale -------------------------------------------


def afficher_tutoriel(lire: Lecture = input) -> None:
    """Affiche le tutoriel étape par étape ; « q » (ou Ctrl+D) pour passer."""
    _dire("\n[bold green]Bienvenue dans FileFinder ![/bold green]")
    total = len(TUTORIEL)
    for numero, texte in enumerate(TUTORIEL, start=1):
        _dire(f"\n[bold]Petit tutoriel (étape {numero}/{total})[/bold]\n")
        _dire(escape(texte))
        if numero < total:
            reponse = lire("\n[Entrée] suite   [q] passer : ").strip().lower()
            if reponse == "q":
                break
    _dire("")


def _etat_index(dossier: Path) -> str:
    """« Index : oui / non » pour l'en-tête ; on regarde seulement si les fichiers existent."""
    conseil = "lancez l'entrée Mettre à jour l'index"
    if not stockage.index_existe(dossier):
        return f"Index : non ({conseil})"
    if not index_contenu.base_existe(dossier):
        return f"Index : oui (contenu : non, {conseil})"
    return "Index : oui (contenu : oui)"


def afficher_menu(dossier: Path) -> None:
    """Affiche le cadre du menu et ses entrées."""
    _dire(
        Panel(f"Dossier actuel : [yellow]{escape(str(dossier))}[/yellow]\n{_etat_index(dossier)}",
              title="FileFinder", border_style="cyan", expand=False)
    )
    ordre = [numero for numero in ACTIONS if numero != "0"] + ["0"]
    for numero in ordre:
        _dire("  " + _libelle(numero))
    _dire("")


def traiter_choix(choix: str, etat: dict, lire: Lecture = input) -> None:
    """Exécute le choix tapé (sans rien lire au clavier sauf pour l'action elle-même).

    Un choix invalide affiche un message et ne change rien.
    """
    action = ACTIONS.get(choix.strip())
    if action is None:
        derniere = max(ACTIONS, key=int)
        _erreur(f"Choix invalide : tapez un nombre de 0 à {derniere}.")
        return
    try:
        action[1](etat, lire)
    except OSError as erreur:
        # Dossier supprimé ou devenu illisible pendant l'utilisation, par exemple.
        _erreur(f"Erreur : {erreur}")


def lancer_menu(chemin_config: Path | None = None, lire: Lecture = input) -> None:
    """Boucle du menu : affiche, lit un choix, exécute, recommence jusqu'à « 0 ».

    Le tutoriel est montré au premier lancement seulement (« tutoriel_vu » dans la
    config). Ctrl+C et Ctrl+D quittent proprement.
    """
    if chemin_config is None:
        chemin_config = chemin_config_defaut()

    config = lire_config(chemin_config)
    dossier = Path(config.get("dernier_dossier", "."))
    if not dossier.is_dir():
        dossier = Path(".")
    etat = {
        "dossier": dossier,
        "config": config,
        "chemin_config": chemin_config,
        "continuer": True,
    }

    try:
        if not config.get("tutoriel_vu"):
            afficher_tutoriel(lire)
            config["tutoriel_vu"] = True
            _sauver_config(etat)

        while etat["continuer"]:
            afficher_menu(etat["dossier"])
            traiter_choix(lire("Votre choix : "), etat, lire)
    except (KeyboardInterrupt, EOFError):
        _dire("")  # saut de ligne après ^C / ^D

    _dire("[green]Au revoir ![/green]")