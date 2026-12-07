"""Sauvegarde et chargement de l'index en JSON.

Les index sont rangés dans le dossier index/ à la racine du projet,
un fichier par dossier indexé : <nom du dossier>_<6 caractères du md5>.json.

On ne sauvegarde que la table des fichiers (chemin, taille, date, extension).
Les index (extension, taille, date) se déduisent de la table : on les
reconstruit au chargement, ce qui ne coûte qu'un tri.
"""

import hashlib
import json
from pathlib import Path

from filefinder.index.moteur_index import MoteurIndex
from filefinder.index.table_fichiers import InfosFichier

VERSION_FORMAT = 1

# stockage.py -> filefinder/index/ -> filefinder/ -> racine du projet.
DOSSIER_INDEX = Path(__file__).resolve().parents[2] / "index"


def chemin_index(dossier: Path) -> Path:
    """Fichier d'index d'un dossier, par exemple index/exemples_3fa9c1.json.

    Le md5 du chemin absolu distingue deux dossiers de même nom
    (~/cours et ~/archives/cours) ; ce n'est pas de la sécurité.
    """
    absolu = dossier.resolve()
    empreinte = hashlib.md5(str(absolu).encode("utf-8")).hexdigest()[:6]
    # DOSSIER_INDEX est lu ici, au moment de l'appel : les tests peuvent le changer.
    return DOSSIER_INDEX / f"{absolu.name}_{empreinte}.json"


def index_existe(dossier: Path) -> bool:
    return chemin_index(dossier).exists()


def sauvegarder(moteur: MoteurIndex, dossier: Path) -> Path:
    """Écrit la table du moteur en JSON et renvoie le chemin du fichier écrit."""
    fichiers = []
    for identifiant in sorted(moteur.table.tous_les_ids()):
        infos = moteur.table.obtenir(identifiant)
        fichiers.append(
            {
                # absolute() et non resolve() : un lien symbolique garde son
                # propre chemin, dans le dossier, au lieu de celui de sa cible.
                "chemin": str(infos.chemin.absolute()),
                "taille": infos.taille,
                "date": infos.date,  # st_mtime brut, en secondes
                "extension": infos.extension,
            }
        )

    contenu = {
        "version": VERSION_FORMAT,
        "dossier": str(dossier.resolve()),
        "fichiers": fichiers,
    }

    chemin = chemin_index(dossier)
    chemin.parent.mkdir(parents=True, exist_ok=True)  # crée index/ si besoin
    with open(chemin, "w", encoding="utf-8") as fichier:
        # ensure_ascii=False garde les accents lisibles dans le fichier.
        json.dump(contenu, fichier, ensure_ascii=False, indent=1)
    return chemin


def charger(dossier: Path) -> MoteurIndex:
    """Relit l'index d'un dossier et reconstruit un MoteurIndex prêt à chercher.

    Toute erreur (fichier absent ou abîmé, autre format) devient une ValueError.
    """
    chemin = chemin_index(dossier)
    try:
        with open(chemin, encoding="utf-8") as fichier:
            contenu = json.load(fichier)

        if contenu["version"] != VERSION_FORMAT:
            raise ValueError(f"version {contenu['version']} inconnue")
        # Deux dossiers peuvent avoir le même nom et le même début de md5.
        if contenu["dossier"] != str(dossier.resolve()):
            raise ValueError(f"cet index décrit un autre dossier ({contenu['dossier']})")

        moteur = MoteurIndex()
        for entree in contenu["fichiers"]:
            infos = InfosFichier(
                chemin=Path(entree["chemin"]),
                taille=entree["taille"],
                date=entree["date"],
                extension=entree["extension"],
            )
            # Même chemin que construire() : table, puis les trois index.
            identifiant = moteur.table.ajouter_infos(infos)
            moteur.indexer(identifiant)
        moteur.finaliser()

    # JSONDecodeError est une ValueError ; KeyError/TypeError = contenu mal formé.
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        raise ValueError(
            f"Index illisible : {chemin} ({erreur}). Relancer avec --reindexer."
        ) from None

    return moteur


def supprimer(dossier: Path) -> None:
    """Supprime l'index du dossier ; ne fait rien s'il n'existe pas."""
    chemin_index(dossier).unlink(missing_ok=True)
