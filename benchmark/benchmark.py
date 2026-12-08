"""Benchmark : la recherche avec et sans index. Lancement : python -m benchmark.benchmark"""

import os
import random
import tempfile
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt

from filefinder.cli import fichiers_a_lire, lire_date as D  # D("AAAA-MM-JJ") -> date
from filefinder.contenu import rechercher_contenu
from filefinder.filtres import FiltreDate, FiltreExtension, FiltreTaille, appliquer_filtres
from filefinder.index import MoteurIndex, index_contenu, stockage
from filefinder.parcours import scanner_dossier

SORTIE = Path(__file__).parent  # les PNG vont à côté de ce script
MOTS = "python liste arbre pile file fonction classe boucle texte cours projet note".split()
MOT_RARE = "ornithorynque"  # présent dans environ 1 % des fichiers
DEBUT_2024 = 1704067200  # 1er janvier 2024, en secondes (format de os.utime)
RECHERCHES = [  # 10 recherches par filtres (mêmes noms que MoteurIndex.rechercher)
    {"extensions": [".txt"]}, {"taille_min": 800}, {"taille_max": 200},
    {"taille_min": 300, "taille_max": 600}, {"apres": D("2025-06-01")},
    {"avant": D("2024-03-01")}, {"apres": D("2024-06-01"), "avant": D("2024-12-31")},
    {"extensions": [".txt"], "taille_min": 1000}, {"taille_max": 500, "apres": D("2025-01-01")},
    {"extensions": [".txt"], "taille_min": 100, "avant": D("2025-01-01")},
]


def creer_fichiers(dossier: Path, n: int) -> None:
    """n fichiers .txt dans 5 sous-dossiers : tailles, dates et textes au hasard."""
    random.seed(42)  # même hasard à chaque lancement
    for i in range(n):
        chemin = dossier / f"sous_dossier_{i % 5}" / f"fichier_{i}.txt"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        mots = random.choices(MOTS, k=random.randint(5, 200))  # taille variée
        if random.random() < 0.01:
            mots.append(MOT_RARE)
        chemin.write_text(" ".join(mots), encoding="utf-8")
        date = DEBUT_2024 + random.uniform(0, 2 * 365 * 24 * 3600)  # en 2024 ou 2025
        os.utime(chemin, (date, date))  # (date d'accès, date de modification)


def chrono(fonction):
    """Lance fonction() ; renvoie (son résultat, sa durée en secondes)."""
    debut = perf_counter()
    resultat = fonction()
    return resultat, perf_counter() - debut


def filtres_pour(c: dict) -> list:
    """Les filtres existants correspondant à une recherche, comme dans cli.py."""
    filtres = [FiltreExtension(c["extensions"])] if "extensions" in c else []
    if "taille_min" in c or "taille_max" in c:
        filtres.append(FiltreTaille(c.get("taille_min"), c.get("taille_max")))
    if "apres" in c or "avant" in c:
        filtres.append(FiltreDate(c.get("apres"), c.get("avant")))
    return filtres


def sans_index(dossier: Path) -> list[set]:
    """Sans index : un parcours complet du disque pour CHAQUE recherche."""
    return [set(appliquer_filtres(scanner_dossier(dossier), filtres_pour(c))) for c in RECHERCHES]


def avec_index(dossier: Path) -> list[set]:
    """Avec index : un seul parcours (construction), puis 10 recherches en mémoire."""
    moteur = MoteurIndex()
    moteur.construire(dossier)
    return [set(moteur.rechercher(**c)) for c in RECHERCHES]


def tracer(x, sans, avec, titre, legende_x, fichier, rentable=None) -> None:
    """Deux courbes (sans / avec index) enregistrées dans benchmark/<fichier>."""
    plt.figure(figsize=(9, 5.5))
    plt.rcParams["font.size"] = 13  # lisible sur une diapo
    plt.plot(x, sans, "o-", color="tab:red", linewidth=3, label="Sans index")
    plt.plot(x, avec, "o-", color="tab:green", linewidth=3, label="Avec index (construction comprise)")
    if rentable is not None:  # le croisement des deux courbes
        y = avec[x.index(rentable)]
        plt.annotate(f"rentable dès {rentable} recherches", (rentable, y), xytext=(rentable + 2, y / 3),
                     arrowprops={"arrowstyle": "->"}, fontweight="bold")
    plt.gca().set(title=titre, xlabel=legende_x, ylabel="Temps (s)")
    plt.xticks(x)  # une graduation par point mesuré (pas de « 2,5 recherches »)
    plt.legend()
    plt.grid(alpha=0.3)
    plt.savefig(SORTIE / fichier, dpi=120)
    plt.close()


def mesurer_contenu(dossier: Path) -> tuple[float, float, float]:
    """Une recherche de MOT_RARE sans index, construction de la base FTS5, puis avec index."""
    fichiers = sorted(scanner_dossier(dossier))
    res_sans, sans = chrono(lambda: rechercher_contenu(fichiers, MOT_RARE))
    _, construction = chrono(lambda: index_contenu.construire_base(dossier, fichiers))
    # Avec index : candidats FTS5, puis relecture de ces seuls fichiers, comme cli.py.
    res_avec, avec = chrono(lambda: rechercher_contenu(
        fichiers_a_lire(MOT_RARE, fichiers, dossier, True), MOT_RARE))
    assert {r.chemin for r in res_sans} == {r.chemin for r in res_avec}, "contenu : différent"
    return sans, avec, construction


def main() -> None:
    tailles, t_sans, t_avec = [1_000, 10_000, 50_000], [], []
    with tempfile.TemporaryDirectory() as temporaire:
        stockage.DOSSIER_INDEX = Path(temporaire) / "index"  # rien dans index/ du projet
        for n in tailles:
            dossier = Path(temporaire) / f"donnees_{n}"
            creer_fichiers(dossier, n)
            trouves_sans, duree = chrono(lambda: sans_index(dossier))
            t_sans.append(duree)
            trouves_avec, duree = chrono(lambda: avec_index(dossier))
            t_avec.append(duree)
            assert trouves_sans == trouves_avec, "filtres : résultats différents"
            if n == 10_000:  # le contenu est mesuré sur 10 000 fichiers
                c_sans, c_avec, construction = mesurer_contenu(dossier)

    tracer(tailles, t_sans, t_avec, "10 recherches par filtres", "Nombre de fichiers", "filtres.png")
    k = list(range(1, 21))  # de 1 à 20 recherches ; la construction est payée au départ
    cumul_sans, cumul_avec = [i * c_sans for i in k], [construction + i * c_avec for i in k]
    rentable = next(i for i in k if cumul_avec[i - 1] < cumul_sans[i - 1])
    tracer(k, cumul_sans, cumul_avec, f"--contenu {MOT_RARE} sur 10 000 fichiers (temps cumulé)",
           "Nombre de recherches", "contenu.png", rentable)
    print(f"Filtres, 50 000 fichiers, 10 recherches : sans index {t_sans[-1]:.2f} s, "
          f"avec index {t_avec[-1]:.2f} s, gain x{t_sans[-1] / t_avec[-1]:.1f}")
    print(f"Contenu, 10 000 fichiers, 1 recherche : sans index {c_sans:.2f} s, "
          f"avec index {c_avec:.3f} s, gain x{c_sans / c_avec:.0f}")
    print(f"Construction de l'index du contenu (10 000 fichiers) : {construction:.2f} s")
    print(f"Index du contenu rentable dès {rentable} recherches")


if __name__ == "__main__":
    main()
