"""Module d'affichage terminal enrichi avec Rich pour FileFinder."""

from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from filefinder.modeles import Fragment, Resultat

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
    """Met en évidence toutes les occurrences du terme recherché sans casser la casse."""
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


def afficher_fichiers(fichiers: list[Path], dossier: Path | None = None) -> None:
    """Affiche un récapitulatif puis un tableau Rich des fichiers trouvés."""
    cible = f" dans [bold]{dossier}[/bold]" if dossier else ""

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
        table.add_row(fichier.name, str(fichier.parent), taille, date_modif)

    console.print(table)


def afficher_resultats_contenu(resultats: list[Resultat], terme: str, dossier: Path | None = None) -> None:
    """Affiche un récapitulatif puis les encadrés de passages surlignés."""
    cible = f" dans [bold]{dossier}[/bold]" if dossier else ""

    if not resultats:
        console.print(
            f"[yellow]Récapitulatif : aucune occurrence trouvée pour « {terme} »{cible}.[/yellow]"
        )
        return

    total_passages = sum(len(r.passages) for r in resultats)
    console.print(
        f"\n[bold green]Récapitulatif :[/bold green] {total_passages} passage(s) trouvé(s) "
        f"dans [bold]{len(resultats)}[/bold] fichier(s) pour « [bold yellow]{terme}[/bold yellow] »{cible}.\n"
    )

    for resultat in resultats:
        lignes_panel = Text()
        for i, passage in enumerate(resultat.passages):
            if i > 0:
                lignes_panel.append("\n")
            position = _formater_position(passage)
            lignes_panel.append(f"[{position}] ", style="bold blue")
            lignes_panel.append_text(_surligner_terme(passage.texte.strip(), terme))

        titre = f"[bold cyan]{resultat.chemin}[/bold cyan]  [dim](score : {resultat.score:.0f})[/dim]"
        console.print(Panel(lignes_panel, title=titre, title_align="left", border_style="cyan"))