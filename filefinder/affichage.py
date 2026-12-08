"""Module d'affichage terminal enrichi avec Rich pour FileFinder."""

import re
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from filefinder.modeles import Fragment, Resultat
from filefinder.normalisation import Normalisateur
from filefinder.stats import Statistiques

# Créé une fois : sert au surlignage sans majuscules ni accents.
normalisateur = Normalisateur()

# escape() : un texte tapé par l'utilisateur ou un nom de fichier peut contenir
# des crochets ("[/x]", "notes[1].txt") que Rich prendrait pour du style,
# et "[/x]" le fait même planter. On l'échappe avant de l'afficher.

console = Console()


def _formater_taille(octets: int) -> str:
    """Convertit une taille en octets en format lisible (o, Ko, Mo, Go)."""
    taille = float(octets)
    for unite in ("o", "Ko", "Mo", "Go"):
        if taille < 1024:
            return f"{taille:.0f} {unite}" if unite == "o" else f"{taille:.1f} {unite}"
        taille /= 1024
    return f"{taille:.1f} To"


def _formater_position(fragment: Fragment) -> str:
    """Construit une étiquette lisible pour la position d'un fragment."""
    parties = []
    if fragment.page is not None:
        parties.append(f"Page {fragment.page}")
    if fragment.feuille is not None:
        parties.append(f"Feuille {fragment.feuille}")
    if fragment.cellule is not None:
        parties.append(f"Cellule {fragment.cellule}")
    if fragment.ligne is not None:
        parties.append(f"Ligne {fragment.ligne}")
    return " -- ".join(parties) if parties else "Extrait"


def _surligner_terme(texte: str, terme: str) -> Text:
    """Surligne le terme dans la ligne, sans tenir compte des majuscules ni des accents.

    On cherche dans la ligne normalisée (« ete » trouve « Été ») et on surligne
    la même position dans la ligne d'origine, qui garde ses accents.
    """
    ligne = normalisateur.normaliser(texte)
    cherche = normalisateur.normaliser(terme)

    if not cherche:
        return Text(texte)

    if len(ligne) != len(texte):
        # ß -> ss, ﬁ -> fi, accent déjà séparé de sa lettre (NFD) : les positions
        # ne correspondent plus, on revient à l'ancienne méthode pour cette ligne...
        if len(texte.casefold()) == len(texte):
            return _surligner_terme_casefold(texte, terme)
        # ... sauf si casefold change lui aussi la longueur (ß, ﬁ) : aucune position
        # n'est sûre, on affiche la ligne sans surligner plutôt qu'au mauvais endroit.
        return Text(texte)

    # Même longueur : chaque caractère d'origine (é) a donné un seul caractère (e),
    # donc une position trouvée dans « ligne » est la même dans « texte ».
    resultat = Text()
    index = 0
    longueur = len(cherche)
    while index < len(texte):
        trouve = ligne.find(cherche, index)
        if trouve == -1:
            resultat.append(texte[index:])
            break
        resultat.append(texte[index:trouve])
        resultat.append(texte[trouve : trouve + longueur], style="bold black on yellow")
        index = trouve + longueur

    return resultat


def _surligner_terme_casefold(texte: str, terme: str) -> Text:
    """Ancienne méthode : majuscules ignorées, accents comptés (positions toujours sûres)."""
    resultat = Text()
    texte_min = texte.casefold()
    terme_min = terme.casefold()

    if not terme_min:
        return Text(texte)

    index = 0
    longueur = len(terme)
    while index < len(texte):
        trouve = texte_min.find(terme_min, index)
        if trouve == -1:
            resultat.append(texte[index:])
            break
        resultat.append(texte[index:trouve])
        resultat.append(texte[trouve : trouve + longueur], style="bold black on yellow")
        index = trouve + longueur

    return resultat


def _surligner_termes(texte: str, termes: list[str]) -> Text:
    """Surligne plusieurs mots (--requete) : chacun comme _surligner_terme."""
    resultat = Text(texte)
    for terme in termes:
        # _surligner_terme garde le texte tel quel et ajoute des zones colorées :
        # on recopie ces zones sur le résultat.
        for zone in _surligner_terme(texte, terme).spans:
            resultat.stylize(zone.style, zone.start, zone.end)
    return resultat


def _surligner_regex(texte: str, regex: re.Pattern) -> Text:
    """Met en évidence chaque morceau du texte trouvé par la regex (--regex)."""
    resultat = Text()
    index = 0
    for trouve in regex.finditer(texte):
        if trouve.start() == trouve.end():
            continue  # correspondance vide (ex. « a* ») : rien à surligner
        resultat.append(texte[index : trouve.start()])
        resultat.append(trouve.group(), style="bold black on yellow")
        index = trouve.end()
    resultat.append(texte[index:])
    return resultat


def afficher_fichiers(fichiers: list[Path], dossier: Path | None = None) -> None:
    """Affiche un récapitulatif puis un tableau Rich des fichiers trouvés."""
    cible = f" dans [bold]{escape(str(dossier))}[/bold]" if dossier else ""

    if not fichiers:
        console.print(f"[yellow]Récapitulatif : 0 fichier trouvé{cible}.[/yellow]")
        return

    console.print(
        f"\n[bold green]Récapitulatif :[/bold green] {len(fichiers)} fichier(s) trouvé(s){cible}.\n"
    )

    table = Table(show_lines=False, header_style="bold white on blue")
    table.add_column("Fichier", style="bold cyan", no_wrap=True)
    table.add_column("Dossier", style="dim")
    table.add_column("Taille", justify="right", style="green")
    table.add_column("Modifié le", justify="right", style="magenta")

    for fichier in fichiers:
        try:
            infos = fichier.stat()
            taille = _formater_taille(infos.st_size)
            date_modif = datetime.fromtimestamp(infos.st_mtime).strftime("%Y-%m-%d %H:%M")
        except OSError:
            taille = "?"
            date_modif = "?"

        # Aligné avec try/except pour s'exécuter dans TOUS les cas !
        table.add_row(escape(fichier.name), escape(str(fichier.parent)), taille, date_modif)

    console.print(table)


def afficher_resultats_contenu(
    resultats: list[Resultat],
    terme: str,
    dossier: Path | None = None,
    regex: re.Pattern | None = None,
    termes: list[str] | None = None,
    sans_passage: str = "(aucun passage à afficher)",
) -> None:
    """Affiche un récapitulatif puis les encadrés de passages surlignés.

    Avec regex (--regex), on surligne ce que trouve la regex au lieu du terme exact.
    Avec termes (--requete), on surligne chacun de ces mots.
    sans_passage : texte affiché pour un fichier trouvé mais sans passage à montrer.
    """
    cible = f" dans [bold]{escape(str(dossier))}[/bold]" if dossier else ""

    if not resultats:
        console.print(
            f"[yellow]Récapitulatif : aucune occurrence trouvée pour « {escape(terme)} »{cible}.[/yellow]"
        )
        return

    total_passages = sum(len(r.passages) for r in resultats)
    console.print(
        f"\n[bold green]Récapitulatif :[/bold green] {total_passages} passage(s) trouvé(s) "
        f"dans [bold]{len(resultats)}[/bold] fichier(s) pour « [bold yellow]{escape(terme)}[/bold yellow] »{cible}.\n"
    )

    for resultat in resultats:
        lignes_panel = Text()
        if not resultat.passages:
            lignes_panel.append(sans_passage, style="dim italic")
        for i, passage in enumerate(resultat.passages):
            if i > 0:
                lignes_panel.append("\n")
            position = _formater_position(passage)
            lignes_panel.append(f"[{position}] ", style="bold blue")
            texte = passage.texte.strip()
            if regex is not None:
                lignes_panel.append_text(_surligner_regex(texte, regex))
            elif termes is not None:
                lignes_panel.append_text(_surligner_termes(texte, termes))
            else:
                lignes_panel.append_text(_surligner_terme(texte, terme))

        titre = f"[bold cyan]{escape(str(resultat.chemin))}[/bold cyan]  [dim](score : {resultat.score:.0f})[/dim]"
        console.print(Panel(lignes_panel, title=titre, title_align="left", border_style="cyan"))


def afficher_doublons(groupes: list[list[Path]], dossier: Path | None = None) -> None:
    """Affiche les groupes de fichiers ayant exactement le même contenu."""
    cible = f" dans [bold]{escape(str(dossier))}[/bold]" if dossier else ""

    # Hors terminal (ex. redirection vers un fichier ou un pipe) : 1 chemin par ligne
    if not console.is_terminal:
        for groupe in groupes:
            for chemin in groupe:
                print(chemin)
        return

    if not groupes:
        console.print(f"[yellow]Aucun doublon trouvé{cible}.[/yellow]")
        return

    nb_fichiers = sum(len(groupe) for groupe in groupes)
    console.print(
        f"\n[bold green]Doublons détectés[/bold green]{cible} : "
        f"[bold]{len(groupes)}[/bold] groupe(s), [bold]{nb_fichiers}[/bold] fichier(s).\n"
    )

    for index, groupe in enumerate(groupes, start=1):
        try:
            taille_str = _formater_taille(groupe[0].stat().st_size)
        except OSError:
            taille_str = "?"

        table = Table(
            title=f"Groupe {index} ({len(groupe)} fichiers — {taille_str})",
            title_style="bold cyan",
            show_lines=False,
            header_style="bold white on blue",
        )
        table.add_column("Fichier", style="bold cyan", no_wrap=True)
        table.add_column("Chemin complet", style="dim")

        for chemin in groupe:
            table.add_row(escape(chemin.name), escape(str(chemin)))

        console.print(table)
        console.print()


def afficher_resultats_requete(
    fichiers: set[Path] | list[Path],
    requete: str,
    dossier: Path | None = None,
) -> None:
    """Affiche les fichiers correspondant à une requête logique."""
    cible = f" dans [bold]{escape(str(dossier))}[/bold]" if dossier else ""
    liste_fichiers = sorted(fichiers)

    if not liste_fichiers:
        console.print(
            f"[yellow]Aucun fichier ne correspond à la requête « {escape(requete)} »{cible}.[/yellow]"
        )
        return

    console.print(
        f"\n[bold green]Requête « {escape(requete)} »[/bold green]{cible} : "
        f"[bold]{len(liste_fichiers)}[/bold] fichier(s) trouvé(s).\n"
    )

    table = Table(show_lines=False, header_style="bold white on blue")
    table.add_column("Fichier", style="bold cyan", no_wrap=True)
    table.add_column("Dossier", style="dim")
    table.add_column("Taille", justify="right", style="green")
    table.add_column("Modifié le", justify="right", style="magenta")

    for fichier in liste_fichiers:
        try:
            infos = fichier.stat()
            taille = _formater_taille(infos.st_size)
            date_modif = datetime.fromtimestamp(infos.st_mtime).strftime("%Y-%m-%d %H:%M")
        except OSError:
            taille = "?"
            date_modif = "?"

        table.add_row(escape(fichier.name), escape(str(fichier.parent)), taille, date_modif)

    console.print(table)


def afficher_stats(stats: Statistiques, dossier: Path | None = None) -> None:
    """Affiche les statistiques d'un ensemble de fichiers avec Rich."""
    cible = f" de [bold]{escape(str(dossier))}[/bold]" if dossier else ""

    if stats.nombre_fichiers == 0:
        console.print(f"[yellow]Statistiques{cible} : 0 fichier.[/yellow]")
        return

    taille_totale_str = _formater_taille(stats.taille_totale)
    console.print(
        f"\n[bold green]Statistiques{cible} :[/bold green] "
        f"[bold]{stats.nombre_fichiers}[/bold] fichier(s), "
        f"[bold]{taille_totale_str}[/bold] au total.\n"
    )

    # Par extension (histogramme proportionnel)
    if stats.par_extension:
        console.print("[bold blue]Par extension[/bold blue]")
        largeur_max = 30
        max_compte = max(stats.par_extension.values())

        for ext, compte in stats.par_extension.most_common():
            nb_blocs = max(1, round(compte * largeur_max / max_compte)) if max_compte > 0 else 0
            barre = "█" * nb_blocs
            taille_ext_str = _formater_taille(stats.taille_par_extension[ext])
            # On aligne d'abord (:<18), puis on échappe : escape ajoute un « \ »
            # que Rich retire à l'affichage, la largeur visible reste juste.
            console.print(
                f"  {escape(f'{ext:<18}')} [magenta]{barre:<30}[/magenta]  "
                f"{compte:>4} fichier(s)   {taille_ext_str}"
            )
        console.print()

    # Les plus gros fichiers
    if stats.plus_gros:
        console.print("[bold blue]Les plus gros fichiers[/bold blue]")
        for rang, (chemin, taille) in enumerate(stats.plus_gros, start=1):
            console.print(f"  {rang}. {escape(chemin.name)}   {_formater_taille(taille)}")
        console.print()

    # À signaler
    console.print("[bold blue]À signaler[/bold blue]")
    recent_str = "aucun"
    if stats.plus_recent is not None:
        recent_chemin, recent_ts = stats.plus_recent
        date_recente = datetime.fromtimestamp(recent_ts).strftime("%Y-%m-%d %H:%M")
        recent_str = f"{escape(recent_chemin.name)} ({date_recente})"

    console.print(
        f"  Fichiers vides : [bold]{stats.fichiers_vides}[/bold]    "
        f"Plus récent : [bold]{recent_str}[/bold]"
    )