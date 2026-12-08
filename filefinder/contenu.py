
"""Recherche d'un texte à l'intérieur des fichiers."""
import re
import zipfile
from pathlib import Path

from docx.opc.exceptions import PackageNotFoundError

from filefinder.lecteurs import Lecteur, LecteurDocx, LecteurExcel, LecteurPdf, LecteurTexte
from filefinder.modeles import Fragment , Resultat
from filefinder.normalisation import Normalisateur

# Erreurs possibles en lisant un fichier abîmé ou illisible : on ignore le fichier.
# - OSError : droits, fichier disparu ;  RuntimeError : PDF corrompu (PyMuPDF) ;
# - ValueError : Excel abîmé (LecteurExcel convertit ses erreurs en ValueError) ;
# - BadZipFile, KeyError : Word abîmé (un .docx est un zip) ;
# - PackageNotFoundError : Word abîmé, selon la version de python-docx.
ERREURS_LECTURE = (
    OSError,
    RuntimeError,
    ValueError,
    KeyError,
    zipfile.BadZipFile,
    PackageNotFoundError,
)

# Créé une fois : « ete » trouve « Été » (sans majuscules ni accents).
normalisateur = Normalisateur()


def lecteurs_par_defaut() -> list[Lecteur]:
    """Les lecteurs utilisés par défaut : txt, pdf, docx, xlsx (aussi pour l'index)."""
    return [LecteurTexte(), LecteurPdf(), LecteurDocx(), LecteurExcel()]


def trouver_lecteur(chemin:Path , lecteurs:list[Lecteur]) ->Lecteur| None :
    extension = chemin.suffix.lower()
    for lecteur in lecteurs:
        if extension in  lecteur.extensions :
            return lecteur
    return None

def rechercher_dans_fichier(chemin:Path , texte_cherche:str , lecteurs:list[Lecteur])->Resultat|None:
    lecteur = trouver_lecteur(chemin , lecteurs)
    if lecteur is None :
        return None # format non implemente
    try:
        fragments = lecteur.lire_fragments(chemin)
    except ERREURS_LECTURE:
        # Fichier illisible (droits, PDF/Word/Excel abîmé...) : on l'ignore.
        return None
    mot = normalisateur.normaliser(texte_cherche)
    passages_trouves : list[Fragment]=[]
    for fragment in fragments:
        if mot in normalisateur.normaliser(fragment.texte):
            passages_trouves.append(fragment)
    if not passages_trouves:
        return None        
    return Resultat(chemin = chemin , passages=passages_trouves,score=float(len(passages_trouves)))


def rechercher_contenu(fichiers :list[Path] , texte_cherche : str , lecteurs:list[Lecteur]|None = None)->list[Resultat]:
    if lecteurs is None:
         lecteurs = lecteurs_par_defaut()
    resultats : list[Resultat]=[]
    for fichier in fichiers:
        recherche = rechercher_dans_fichier(fichier , texte_cherche,lecteurs)
        if recherche is not None:
            resultats.append(recherche)
    resultats.sort(key=lambda r : r.score , reverse=True)
    return resultats


def vocabulaire(fichiers: list[Path], lecteurs: list[Lecteur] | None = None) -> list[str]:
    """Mots présents dans les fichiers, triés et sans doublons (pour « Vouliez-vous dire »).

    On relit toujours les fichiers, avec ou sans index : les mots gardent
    leurs accents, et la suggestion est la même dans les deux cas.
    Trié pour que la suggestion soit toujours la même d'un lancement à l'autre.
    """
    if lecteurs is None:
        lecteurs = lecteurs_par_defaut()
    mots: set[str] = set()
    for fichier in fichiers:
        lecteur = trouver_lecteur(fichier, lecteurs)
        if lecteur is None:
            continue  # format non géré
        try:
            fragments = lecteur.lire_fragments(fichier)
        except ERREURS_LECTURE:
            continue  # fichier illisible : ignoré
        for fragment in fragments:
            mots.update(re.findall(r"\w+", fragment.texte))
    return sorted(mots)


def rechercher_mots(
    fichiers: list[Path], mots: list[str], lecteurs: list[Lecteur] | None = None
) -> list[Resultat]:
    """Passages qui contiennent au moins un des mots (affichage de --requete).

    Un fichier sans aucun passage est gardé (passages vides) : il a été trouvé
    par la requête, par exemple grâce à un NON.
    """
    if lecteurs is None:
        lecteurs = lecteurs_par_defaut()
    cherches = [normalisateur.normaliser(mot) for mot in mots]
    resultats: list[Resultat] = []
    for fichier in fichiers:
        passages: list[Fragment] = []
        lecteur = trouver_lecteur(fichier, lecteurs)
        if lecteur is not None:
            try:
                fragments = lecteur.lire_fragments(fichier)
            except ERREURS_LECTURE:
                fragments = []  # fichier illisible : aucun passage
            for fragment in fragments:
                ligne = normalisateur.normaliser(fragment.texte)
                if any(mot in ligne for mot in cherches):
                    passages.append(fragment)
        resultats.append(Resultat(chemin=fichier, passages=passages, score=float(len(passages))))
    resultats.sort(key=lambda r: r.score, reverse=True)
    return resultats


def decouper_mots(texte: str) -> list[str]:
    """Texte normalisé puis découpé en mots (lettres et chiffres, sans « _ »).

    Mêmes séparateurs que le tokenizer unicode61 de l'index FTS5.
    """
    return re.findall(r"[^\W_]+", normalisateur.normaliser(texte))


def lire_texte(chemin: Path, lecteurs: list[Lecteur] | None = None) -> str | None:
    """Tout le texte du fichier (fragments joints par des retours à la ligne).

    None si le format n'est pas géré ou si le fichier est illisible.
    """
    if lecteurs is None:
        lecteurs = lecteurs_par_defaut()
    lecteur = trouver_lecteur(chemin, lecteurs)
    if lecteur is None:
        return None
    try:
        fragments = lecteur.lire_fragments(chemin)
    except ERREURS_LECTURE:
        return None
    return "\n".join(fragment.texte for fragment in fragments)


def contient_phrase(chemin: Path, phrase: str, lecteurs: list[Lecteur] | None = None) -> bool:
    """Vrai si les mots de la phrase se suivent, dans l'ordre, dans le fichier.

    Les mots peuvent être séparés par n'importe quels espaces ou signes,
    même par un retour à la ligne.
    """
    mots_phrase = decouper_mots(phrase)
    texte = lire_texte(chemin, lecteurs)
    if not mots_phrase or texte is None:
        return False
    mots = decouper_mots(texte)
    n = len(mots_phrase)
    for i in range(len(mots) - n + 1):
        if mots[i : i + n] == mots_phrase:
            return True
    return False


def rechercher_phrase(
    fichiers: list[Path], phrase: str, lecteurs: list[Lecteur] | None = None
) -> list[Path]:
    """--phrase sans index : les fichiers qui contiennent la phrase, triés par chemin."""
    if lecteurs is None:
        lecteurs = lecteurs_par_defaut()
    return sorted(f for f in fichiers if contient_phrase(f, phrase, lecteurs))
