
"""Recherche d'un texte à l'intérieur des fichiers."""
from pathlib import Path
from filefinder.lecteurs import Lecteur, LecteurPdf,LecteurTexte
from filefinder.modeles import Fragment , Resultat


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
    except (OSError, RuntimeError):
        # Fichier illisible (droits, PDF corrompu...) : on l'ignore.
        return None
    mot = texte_cherche.casefold()
    passages_trouves : list[Fragment]=[]
    for fragment in fragments:
        if mot in fragment.texte.casefold():
            passages_trouves.append(fragment)
    if not passages_trouves:
        return None        
    return Resultat(chemin = chemin , passages=passages_trouves,score=float(len(passages_trouves)))


def rechercher_contenu(fichiers :list[Path] , texte_cherche : str , lecteurs:list[Lecteur]|None = None)->list[Resultat]:
    if lecteurs is None:
         lecteurs = [LecteurTexte(), LecteurPdf()]
    resultats : list[Resultat]=[]
    for fichier in fichiers:
        recherche = rechercher_dans_fichier(fichier , texte_cherche,lecteurs)
        if recherche is not None:
            resultats.append(recherche)
    resultats.sort(key=lambda r : r.score , reverse=True)
    return resultats              