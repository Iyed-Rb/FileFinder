"""Index du contenu avec SQLite FTS5 (module sqlite3 de Python, sans dépendance).

Une base index/<nom>_<md5 6>.db, à côté du JSON et avec le même nom.
Elle contient une ligne par fichier : son chemin absolu et tout son texte,
normalisé (sans majuscules ni accents).

L'index ne fait que trouver plus vite les fichiers CANDIDATS ; ensuite on
relit seulement ces fichiers avec la même fonction que sans index.
Le résultat et l'affichage sont donc identiques, seulement plus rapides.
"""

import sqlite3
from collections.abc import Callable
from pathlib import Path

from filefinder.contenu import decouper_mots, lecteurs_par_defaut, lire_texte, normalisateur
from filefinder.index import stockage

# Au-delà, un mot (ex. « e ») trouve presque tous les termes : la requête FTS5
# deviendrait énorme et lente. On ne filtre alors pas sur ce mot.
LIMITE_TERMES = 500

CREATION = [
    # chemin UNINDEXED : stocké mais pas découpé en mots.
    # remove_diacritics 2 : FTS5 enlève aussi les accents (é -> e).
    """CREATE VIRTUAL TABLE contenu USING fts5(
        chemin UNINDEXED, texte, tokenize="unicode61 remove_diacritics 2")""",
    # fts5vocab : la liste de tous les mots (termes) de la table contenu.
    "CREATE VIRTUAL TABLE vocabulaire USING fts5vocab(contenu, 'row')",
]


def chemin_base(dossier: Path) -> Path:
    """Même nom que le JSON de l'index, avec l'extension .db."""
    return stockage.chemin_index(dossier).with_suffix(".db")


def base_existe(dossier: Path) -> bool:
    return chemin_base(dossier).is_file()


def supprimer_base(dossier: Path) -> None:
    chemin_base(dossier).unlink(missing_ok=True)


def verifier_fts5() -> None:
    """Lève RuntimeError si le SQLite de ce Python n'a pas FTS5."""
    try:
        connexion = sqlite3.connect(":memory:")
        connexion.execute("CREATE VIRTUAL TABLE essai USING fts5(texte)")
        connexion.close()
    except sqlite3.Error:
        raise RuntimeError(
            "Ce Python n'a pas SQLite FTS5 : l'index du contenu est impossible."
        ) from None


def construire_base(
    dossier: Path, chemins: list[Path], avancer: Callable[[], None] | None = None
) -> int:
    """Lit chaque fichier et range son texte dans la base ; renvoie le nombre indexé.

    chemins : chemins absolus. avancer() est appelé après chaque fichier
    (barre de progression). Formats non gérés et fichiers illisibles : ignorés.
    """
    supprimer_base(dossier)
    chemin_base(dossier).parent.mkdir(parents=True, exist_ok=True)
    lecteurs = lecteurs_par_defaut()
    nombre = 0
    connexion = sqlite3.connect(chemin_base(dossier))
    try:
        for creation in CREATION:
            connexion.execute(creation)
        for chemin in chemins:
            texte = lire_texte(chemin, lecteurs)
            if texte is not None:
                # Texte normalisé : FTS5 voit les mêmes mots que la recherche sans index.
                connexion.execute(
                    "INSERT INTO contenu (chemin, texte) VALUES (?, ?)",
                    (str(chemin), normalisateur.normaliser(texte)),
                )
                nombre += 1
            if avancer is not None:
                avancer()
        connexion.commit()
    finally:
        connexion.close()
    return nombre


def _chercher(dossier: Path, requete_fts: str) -> list[Path]:
    """Lance un MATCH FTS5 ; renvoie les chemins absolus, les plus pertinents d'abord."""
    connexion = sqlite3.connect(chemin_base(dossier))
    try:
        lignes = connexion.execute(
            "SELECT chemin FROM contenu WHERE contenu MATCH ? ORDER BY rank",
            (requete_fts,),
        ).fetchall()
    finally:
        connexion.close()
    return [Path(chemin) for (chemin,) in lignes]


def candidats(dossier: Path, texte: str) -> list[Path] | None:
    """Fichiers qui PEUVENT contenir le texte (sous-chaîne, comme sans index).

    Pour chaque mot du texte, on prend les termes du vocabulaire qui le
    contiennent (LIKE '%mot%'), puis : (termes du mot 1 en OU) ET (mot 2...).
    Un mot qui donne plus de LIMITE_TERMES termes ne filtre pas (on garde
    plus de candidats, jamais moins). None si aucun mot ne peut filtrer
    (ex. « !! ») : l'index ne peut pas aider.
    """
    mots = decouper_mots(texte)
    if not mots:
        return None
    groupes = []
    connexion = sqlite3.connect(chemin_base(dossier))
    try:
        for mot in mots:
            # Un mot ne contient que des lettres et des chiffres : ni % ni _ à échapper.
            termes = connexion.execute(
                "SELECT term FROM vocabulaire WHERE term LIKE ?", (f"%{mot}%",)
            ).fetchall()
            if not termes:
                return []  # ce mot n'apparaît dans aucun fichier
            if len(termes) > LIMITE_TERMES:
                continue  # mot trop court ou trop courant : il ne filtre pas
            groupes.append("(" + " OR ".join(f'"{terme}"' for (terme,) in termes) + ")")
    finally:
        connexion.close()
    if not groupes:
        return None
    return _chercher(dossier, " AND ".join(groupes))


def chercher_phrase(dossier: Path, phrase: str) -> list[Path]:
    """Fichiers où les mots de la phrase se suivent, dans l'ordre ("..." en FTS5)."""
    mots = decouper_mots(phrase)
    if not mots:
        return []
    return _chercher(dossier, '"' + " ".join(mots) + '"')
