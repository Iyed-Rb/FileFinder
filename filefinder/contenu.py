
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
         lecteurs = [LecteurTexte(), LecteurPdf(), LecteurDocx(), LecteurExcel()]
    resultats : list[Resultat]=[]
    for fichier in fichiers:
        recherche = rechercher_dans_fichier(fichier , texte_cherche,lecteurs)
        if recherche is not None:
            resultats.append(recherche)
    resultats.sort(key=lambda r : r.score , reverse=True)
    return resultats


def vocabulaire(fichiers: list[Path], lecteurs: list[Lecteur] | None = None) -> list[str]:
    """Mots présents dans les fichiers, triés et sans doublons (pour « Vouliez-vous dire »).

    TEMPORAIRE : on relit les fichiers ; l'index FTS5 fournira ce vocabulaire.
    Trié pour que la suggestion soit toujours la même d'un lancement à l'autre.
    """
    if lecteurs is None:
        lecteurs = [LecteurTexte(), LecteurPdf(), LecteurDocx(), LecteurExcel()]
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
