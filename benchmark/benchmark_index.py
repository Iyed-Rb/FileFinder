"""Benchmark : recherche avec l'index en mémoire contre l'ancienne méthode.

Ancienne méthode : scanner_dossier + appliquer_filtres, à chaque recherche.
Nouvelle méthode : MoteurIndex.construire une fois, puis MoteurIndex.rechercher.

Lancement depuis la racine du dépôt :
    python -m benchmark.benchmark_index
    python -m benchmark.benchmark_index --dossier ~/Documents
"""

import argparse
import os
import platform
import random
import statistics
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from rich.console import Console
from rich.table import Table

from filefinder.filtres import FiltreDate, FiltreExtension, FiltreTaille, appliquer_filtres
from filefinder.index import MoteurIndex
from filefinder.parcours import scanner_dossier

# Les fichiers produits (resultats.md, courbe.png) vont à côté de ce script.
DOSSIER_SORTIE = Path(__file__).parent
EXTENSIONS = [".txt", ".pdf", ".md", ".py", ".csv", ".json", ".png", ".docx"]
NB_SOUS_DOSSIERS = 20
GRAINE = 42
KO = 1024

console = Console()


# ---------------------------------------------------------------------------
# Données de test
# ---------------------------------------------------------------------------

def creer_faux_fichiers(dossier: Path, n: int) -> None:
    """Crée n fichiers aux extensions, tailles et dates variées.

    random.seed fixe le hasard : les mêmes fichiers à chaque lancement.
    """
    random.seed(GRAINE)
    sous_dossiers = [dossier]  # la racine compte comme un emplacement possible
    for numero in range(NB_SOUS_DOSSIERS):
        sous_dossier = dossier / f"dossier_{numero:02d}"
        sous_dossier.mkdir()
        sous_dossiers.append(sous_dossier)

    maintenant = time.time()
    deux_ans = 2 * 365 * 24 * 3600  # en secondes

    for numero in range(n):
        emplacement = random.choice(sous_dossiers)
        extension = random.choice(EXTENSIONS)
        chemin = emplacement / f"fichier_{numero}{extension}"

        # Fichier vide, puis truncate lui donne sa taille sans rien écrire :
        # st_size est juste, mais le disque ne se remplit pas (fichier « creux »).
        chemin.touch()
        os.truncate(chemin, random.randint(0, 1024 * KO))

        # Date de modification au hasard dans les deux dernières années.
        horodatage = maintenant - random.uniform(0, deux_ans)
        os.utime(chemin, (horodatage, horodatage))


# ---------------------------------------------------------------------------
# Recherches : chaque recherche est un dict de critères, compris par les
# deux méthodes (mêmes noms que les paramètres de MoteurIndex.rechercher).
# ---------------------------------------------------------------------------

def recherches_pour(aujourdhui: date, jours_recents: int) -> dict[str, list[dict]]:
    """Scénario -> liste de recherches. A et B : une recherche ; C : dix."""

    def il_y_a(jours: int) -> date:
        """La date d'il y a « jours » jours."""
        return aujourdhui - timedelta(days=jours)

    return {
        "A": [
            {"taille_min": 100 * KO},
        ],
        "B": [
            {"extensions": [".pdf"], "taille_min": 100 * KO, "apres": il_y_a(jours_recents)},
        ],
        "C": [
            {"extensions": [".txt"]},
            {"extensions": [".pdf", ".docx"]},
            {"taille_max": 10 * KO},
            {"taille_min": 500 * KO},
            {"taille_min": 100 * KO, "taille_max": 200 * KO},
            {"apres": il_y_a(90)},
            {"avant": il_y_a(365)},
            {"extensions": [".py"], "taille_max": 50 * KO},
            {"extensions": [".csv"], "apres": il_y_a(180)},
            {"extensions": [".md", ".txt"], "taille_min": KO, "apres": il_y_a(730), "avant": il_y_a(30)},
        ],
    }


# ---------------------------------------------------------------------------
# Les deux méthodes comparées
# ---------------------------------------------------------------------------

def filtres_pour(criteres: dict) -> list:
    """Construit les mêmes filtres que cli.py, seulement pour les critères donnés."""
    filtres = []
    if criteres.get("extensions") is not None:
        filtres.append(FiltreExtension(criteres["extensions"]))
    if criteres.get("taille_min") is not None or criteres.get("taille_max") is not None:
        filtres.append(FiltreTaille(criteres.get("taille_min"), criteres.get("taille_max")))
    if criteres.get("apres") is not None or criteres.get("avant") is not None:
        filtres.append(FiltreDate(criteres.get("apres"), criteres.get("avant")))
    return filtres


def methode_sans_index(dossier: Path, recherches: list[dict]) -> list[set[Path]]:
    """Ancienne méthode : un parcours complet du disque pour CHAQUE recherche."""
    trouves = []
    for criteres in recherches:
        fichiers = scanner_dossier(dossier)
        trouves.append(set(appliquer_filtres(fichiers, filtres_pour(criteres))))
    return trouves


def construire_index(dossier: Path) -> MoteurIndex:
    """Nouvelle méthode, étape 1 : un seul parcours du disque."""
    moteur = MoteurIndex()
    moteur.construire(dossier)
    return moteur


def rechercher_avec_index(moteur: MoteurIndex, recherches: list[dict]) -> list[set[Path]]:
    """Nouvelle méthode, étape 2 : les recherches se font en mémoire."""
    return [set(moteur.rechercher(**criteres)) for criteres in recherches]


# ---------------------------------------------------------------------------
# Mesures
# ---------------------------------------------------------------------------

def chronometrer(fonction):
    """Lance fonction() et renvoie (son résultat, la durée en secondes)."""
    debut = time.perf_counter()
    resultat = fonction()
    duree = time.perf_counter() - debut
    return resultat, duree


def mediane_des_temps(fonction, repetitions: int):
    """Lance la mesure plusieurs fois et garde la médiane des durées.

    La médiane est moins sensible qu'une moyenne à une mesure ratée
    (autre programme qui tourne, cache disque encore froid...).
    """
    durees = []
    for _ in range(repetitions):
        resultat, duree = chronometrer(fonction)
        durees.append(duree)
    return resultat, statistics.median(durees)


def compter_appels_stat(fonction):
    """Lance fonction() et renvoie (son résultat, le nombre d'appels à Path.stat).

    Technique du « monkey patching » : on remplace temporairement une méthode
    d'une classe par notre propre version, ici pour compter ses appels.
    """
    compteur = 0

    # 1. On garde la vraie méthode de côté, pour pouvoir l'appeler et la remettre.
    stat_originale = Path.stat

    # 2. Notre version : elle compte, puis fait le vrai travail
    #    en appelant la méthode originale avec les mêmes arguments.
    def stat_qui_compte(self, *args, **kwargs):
        nonlocal compteur  # modifier la variable de compter_appels_stat
        compteur += 1
        return stat_originale(self, *args, **kwargs)

    # 3. On remplace la méthode sur la CLASSE Path : tous les chemins,
    #    y compris ceux de filtres.py et table_fichiers.py, passent par elle.
    Path.stat = stat_qui_compte
    try:
        # 4. On lance le code à mesurer.
        resultat = fonction()
    finally:
        # 5. Quoi qu'il arrive (même une exception), on remet la vraie méthode.
        #    Sans ça, tout le reste du programme continuerait à être compté.
        Path.stat = stat_originale

    return resultat, compteur


def verifier_memes_resultats(nom: str, sans_index: list[set], avec_index: list[set]) -> None:
    """Lève une erreur claire si les deux méthodes ne trouvent pas les mêmes fichiers."""
    for numero, (attendu, obtenu) in enumerate(zip(sans_index, avec_index), start=1):
        if attendu != obtenu:
            raise RuntimeError(
                f"Scénario {nom}, recherche {numero} : l'index trouve {len(obtenu)} "
                f"fichiers, la méthode sans index {len(attendu)}."
            )


def diviser(a: float, b: float) -> float:
    """Division protégée : un temps nul (trop rapide pour être mesuré) donne l'infini."""
    return a / b if b > 0 else float("inf")


def mesurer_scenario(nom: str, dossier: Path, recherches: list[dict], repetitions: int) -> dict:
    """Mesure un scénario sans puis avec index et renvoie les chiffres."""
    # Temps : mesurés SANS le compteur de stat(), qui ralentirait un peu.
    sans_index, temps_sans = mediane_des_temps(
        lambda: methode_sans_index(dossier, recherches), repetitions
    )
    moteur, temps_construction = mediane_des_temps(
        lambda: construire_index(dossier), repetitions
    )
    avec_index, temps_recherche = mediane_des_temps(
        lambda: rechercher_avec_index(moteur, recherches), repetitions
    )
    verifier_memes_resultats(nom, sans_index, avec_index)

    # Nombre de stat() : une exécution à part, car il est le même à chaque fois.
    _, stat_sans = compter_appels_stat(lambda: methode_sans_index(dossier, recherches))
    _, stat_avec = compter_appels_stat(
        lambda: rechercher_avec_index(construire_index(dossier), recherches)
    )

    temps_avec = temps_construction + temps_recherche
    return {
        "scenario": nom,
        "nb_recherches": len(recherches),
        "temps_sans": temps_sans,
        "temps_construction": temps_construction,
        "temps_recherche": temps_recherche,
        "temps_avec": temps_avec,
        "stat_sans": stat_sans,
        "stat_avec": stat_avec,
        # Gain honnête : on compte aussi la construction de l'index.
        "gain_total": diviser(temps_sans, temps_avec),
        # Gain une fois l'index construit (recherches suivantes).
        "gain_recherche": diviser(temps_sans, temps_recherche),
        "nb_trouves": sum(len(ensemble) for ensemble in avec_index),
    }


def mesurer_dossier(dossier: Path, recherches: dict, repetitions: int) -> list[dict]:
    """Mesure les trois scénarios sur un dossier ; ajoute N (nombre de fichiers)."""
    n = len(scanner_dossier(dossier))
    resultats = []
    for nom, liste in recherches.items():
        console.print(f"  scénario {nom} ({len(liste)} recherche(s))...")
        mesure = mesurer_scenario(nom, dossier, liste, repetitions)
        mesure["n"] = n
        resultats.append(mesure)
    return resultats


# ---------------------------------------------------------------------------
# Sorties : terminal, Markdown, courbe
# ---------------------------------------------------------------------------

def formater_gain(gain: float) -> str:
    return "∞" if gain == float("inf") else f"× {gain:.1f}"


def afficher_tableau(resultats: list[dict]) -> None:
    """Tableau rich dans le terminal."""
    table = Table(title="Benchmark : sans index / avec index (médianes, en secondes)")
    colonnes = [
        "N", "Scén.", "Sans index", "Construct.", "Recherche",
        "stat sans", "stat avec", "Gain total", "Gain rech.", "Trouvés",
    ]
    for colonne in colonnes:
        table.add_column(colonne, justify="right")

    for r in resultats:
        table.add_row(
            f"{r['n']:,}".replace(",", " "),
            r["scenario"],
            f"{r['temps_sans']:.4f}",
            f"{r['temps_construction']:.4f}",
            f"{r['temps_recherche']:.4f}",
            str(r["stat_sans"]),
            str(r["stat_avec"]),
            formater_gain(r["gain_total"]),
            formater_gain(r["gain_recherche"]),
            str(r["nb_trouves"]),
        )
    console.print(table)


def lignes_tableau_markdown(resultats: list[dict]) -> list[str]:
    """Un tableau Markdown pour une même valeur de N."""
    lignes = [
        "| Scénario | Sans index (s) | Construction (s) | Recherche(s) (s) "
        "| stat() sans | stat() avec | Gain total | Gain recherche | Trouvés |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in resultats:
        lignes.append(
            f"| {r['scenario']} ({r['nb_recherches']} rech.) | {r['temps_sans']:.4f} "
            f"| {r['temps_construction']:.4f} | {r['temps_recherche']:.4f} "
            f"| {r['stat_sans']} | {r['stat_avec']} | {formater_gain(r['gain_total'])} "
            f"| {formater_gain(r['gain_recherche'])} | {r['nb_trouves']} |"
        )
    return lignes


def ecrire_markdown(resultats: list[dict], chemin: Path, description: str, repetitions: int) -> None:
    """Écrit benchmark/resultats.md : un tableau par valeur de N, puis des notes."""
    lignes = [
        "# Résultats du benchmark de l'index",
        "",
        f"- Date : {datetime.now():%Y-%m-%d %H:%M}",
        f"- Python : {platform.python_version()}",
        f"- Données : {description}",
        f"- Répétitions : {repetitions} (on garde la médiane des temps)",
        "",
        "Scénarios : **A** = une recherche par taille ; **B** = une recherche "
        "taille + date + extension ; **C** = 10 recherches différentes.",
        "",
    ]
    for n in sorted({r["n"] for r in resultats}):
        lignes.append(f"## N = {n:,} fichiers".replace(",", " "))
        lignes.append("")
        lignes.extend(lignes_tableau_markdown([r for r in resultats if r["n"] == n]))
        lignes.append("")

    lignes += [
        "## Comment lire ces chiffres",
        "",
        "- **Sans index** : pour chaque recherche, `scanner_dossier` + `appliquer_filtres`.",
        "- **Avec index** : `MoteurIndex.construire` une fois, puis `MoteurIndex.rechercher`.",
        "- **Gain total** = sans index / (construction + recherches) : construction comprise.",
        "- **Gain recherche** = sans index / recherches seules : une fois l'index construit.",
        "- **stat()** : appels à `Path.stat` (filtres de taille/date, `TableFichiers.ajouter`).",
        "  Le `os.stat` fait par `Path.is_file()` pendant le parcours n'est pas compté :",
        "  depuis Python 3.14 il ne passe plus par `Path.stat`. Il coûte un appel par",
        "  fichier et par parcours, pour les deux méthodes.",
        "- Les deux méthodes ont été vérifiées : elles trouvent exactement les mêmes fichiers.",
        "",
    ]
    chemin.write_text("\n".join(lignes), encoding="utf-8")


def tracer_courbe(resultats: list[dict], chemin: Path) -> None:
    """Courbe du temps en fonction de N, scénario C, sans index et avec index."""
    try:
        import matplotlib
    except ImportError:
        # markup=False : sinon rich prendrait « [dev] » pour une balise de style.
        console.print(
            'matplotlib n\'est pas installé (pip install -e ".[dev]") : courbe non générée.',
            style="yellow",
            markup=False,
        )
        return

    matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
    import matplotlib.pyplot as plt

    scenario_c = sorted((r for r in resultats if r["scenario"] == "C"), key=lambda r: r["n"])
    valeurs_n = [r["n"] for r in scenario_c]

    figure, axe = plt.subplots()
    axe.plot(valeurs_n, [r["temps_sans"] for r in scenario_c], marker="o", label="Sans index")
    axe.plot(
        valeurs_n, [r["temps_avec"] for r in scenario_c],
        marker="o", label="Avec index (construction + recherches)",
    )
    axe.set_xlabel("Nombre de fichiers (N)")
    axe.set_ylabel("Temps (s, médiane)")
    axe.set_title("Scénario C : 10 recherches")
    axe.legend()
    axe.grid(True)
    figure.savefig(chemin, dpi=120)
    plt.close(figure)
    console.print(f"Courbe enregistrée : {chemin}")


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def lire_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare la recherche avec index et sans index."
    )
    parser.add_argument(
        "--dossier",
        type=Path,
        help="Mesurer ce vrai dossier au lieu de créer de faux fichiers",
    )
    parser.add_argument(
        "--tailles",
        type=int,
        nargs="+",
        default=[1000, 10000, 50000],
        help="Nombres de faux fichiers à créer (défaut : 1000 10000 50000)",
    )
    parser.add_argument(
        "--repetitions",
        type=int,
        default=5,
        help="Nombre de répétitions de chaque mesure (défaut : 5)",
    )
    args = parser.parse_args()

    if args.dossier is not None and not args.dossier.is_dir():
        parser.error(f"Dossier introuvable ou invalide : {args.dossier}")
    if args.repetitions < 1:
        parser.error("--repetitions doit valoir au moins 1")
    if any(n < 1 for n in args.tailles):
        parser.error("--tailles : chaque nombre doit valoir au moins 1")
    return args


def main():
    args = lire_arguments()
    aujourdhui = date.today()
    console.print(f"Python {platform.python_version()}, {args.repetitions} répétitions par mesure.")

    if args.dossier is not None:
        # Vrai dossier : recherches génériques (≥ 100 Ko, depuis 30 jours, pdf).
        console.print(f"Dossier mesuré : {args.dossier}")
        recherches = recherches_pour(aujourdhui, jours_recents=30)
        resultats = mesurer_dossier(args.dossier, recherches, args.repetitions)
        description = f"vrai dossier {args.dossier}"
    else:
        # Faux fichiers : dates sur deux ans, donc « depuis un an » pour B.
        recherches = recherches_pour(aujourdhui, jours_recents=365)
        resultats = []
        for n in args.tailles:
            with tempfile.TemporaryDirectory() as dossier_temporaire:
                dossier = Path(dossier_temporaire)
                console.print(f"Création de {n} faux fichiers...")
                creer_faux_fichiers(dossier, n)
                resultats += mesurer_dossier(dossier, recherches, args.repetitions)
        description = f"faux fichiers (random.seed({GRAINE})), N = {args.tailles}"

    afficher_tableau(resultats)

    chemin_markdown = DOSSIER_SORTIE / "resultats.md"
    ecrire_markdown(resultats, chemin_markdown, description, args.repetitions)
    console.print(f"Résultats enregistrés : {chemin_markdown}")

    if args.dossier is not None:
        console.print("Une seule valeur de N avec --dossier : pas de courbe.")
    else:
        tracer_courbe(resultats, DOSSIER_SORTIE / "courbe.png")


if __name__ == "__main__":
    main()
