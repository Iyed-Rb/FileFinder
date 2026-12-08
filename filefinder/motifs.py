"""Recherche par motif : jokers dans les noms (B10) et expressions régulières (B8)."""

import re
from pathlib import Path

from filefinder.contenu import ERREURS_LECTURE, trouver_lecteur
from filefinder.lecteurs import Lecteur, LecteurDocx, LecteurExcel, LecteurPdf, LecteurTexte
from filefinder.modeles import Resultat


# --- B10 : jokers * et ? dans les noms ---------------------------------------


def correspond(nom: str, motif: str) -> bool:
    """Dit si le nom entier correspond au motif.

    "?" remplace exactement un caractère, "*" n'importe quelle suite (même vide).
    La casse compte : c'est à l'appelant de normaliser (FiltreNom le fait).
    Algorithme écrit à la main, sans fnmatch.
    """
    i = 0  # position dans le nom
    j = 0  # position dans le motif
    etoile = -1  # dernière étoile rencontrée dans le motif (-1 : aucune)
    reprise = 0  # position du nom où cette étoile a cessé d'avaler

    while i < len(nom):
        if j < len(motif) and motif[j] == "*":
            # On essaie d'abord de faire avaler 0 caractère à l'étoile.
            etoile = j
            reprise = i
            j += 1
        elif j < len(motif) and (motif[j] == "?" or motif[j] == nom[i]):
            i += 1
            j += 1
        elif etoile != -1:
            # Échec : la dernière étoile avale un caractère de plus et on repart de là.
            # On ne revient jamais sur les étoiles plus anciennes (elles ont déjà
            # donné le meilleur résultat possible), donc pas d'explosion du temps de
            # calcul avec des motifs comme "*a*a*a*b".
            reprise += 1
            i = reprise
            j = etoile + 1
        else:
            return False

    # Le nom est fini : il ne doit rester que des étoiles (qui avalent "").
    while j < len(motif) and motif[j] == "*":
        j += 1
    return j == len(motif)


# --- B8 : expressions régulières ---------------------------------------------

# Traduction des messages de Python (en anglais) les plus courants.
_MESSAGES_REGEX = (
    ("missing ), unterminated subpattern", "parenthèse non fermée"),
    ("unbalanced parenthesis", "parenthèse fermante sans parenthèse ouvrante"),
    ("nothing to repeat", "rien à répéter avant ce symbole (* + ? {})"),
    ("multiple repeat", "répétition multiple (par exemple « ** » ou « +* »)"),
    ("unterminated character set", "crochet « [ » non fermé"),
    ("bad escape", "séquence d'échappement inconnue après « \\ »"),
    ("bad character range", "intervalle de caractères invalide dans les crochets"),
    ("min repeat greater than max repeat", "dans « {a,b} », a dépasse b"),
    ("unterminated repeat", "accolade « { » non fermée"),
    ("unexpected end of pattern", "l'expression se termine trop tôt"),
    ("bad inline flags", "option « (?...) » invalide"),
    ("unknown extension", "construction « (?...) » inconnue"),
)


def compiler_regex(motif: str, ignorer_casse: bool = False) -> re.Pattern:
    """Compile la regex, ou lève ValueError avec un message clair en français.

    Le mode MULTILINE fait que ^ et $ désignent le début et la fin de chaque ligne,
    même quand le fragment lu est une page entière (PDF).
    """
    if not motif:
        raise ValueError("L'expression régulière ne peut pas être vide.")

    options = re.MULTILINE | (re.IGNORECASE if ignorer_casse else 0)
    try:
        return re.compile(motif, options)
    except re.error as erreur:
        raison = erreur.msg
        for anglais, francais in _MESSAGES_REGEX:
            if erreur.msg.startswith(anglais):
                raison = francais
                break
        position = f" (position {erreur.pos})" if erreur.pos is not None else ""
        raise ValueError(
            f"Expression régulière invalide « {motif} » : {raison}{position}."
        ) from None


def rechercher_regex(
    fichiers: list[Path],
    regex: re.Pattern,
    lecteurs: list[Lecteur] | None = None,
) -> list[Resultat]:
    """Cherche la regex dans le contenu des fichiers, comme rechercher_contenu.

    Un passage est un fragment (ligne, page...) où la regex apparaît quelque part
    (search, pas match). Résultats triés par nombre de passages décroissant.
    """
    if lecteurs is None:
        lecteurs = [LecteurTexte(), LecteurPdf(), LecteurDocx(), LecteurExcel()]

    resultats: list[Resultat] = []
    for fichier in fichiers:
        lecteur = trouver_lecteur(fichier, lecteurs)
        if lecteur is None:
            continue  # format non géré
        try:
            fragments = lecteur.lire_fragments(fichier)
        except ERREURS_LECTURE:
            # Fichier illisible (droits, PDF/Word/Excel abîmé...) : on l'ignore.
            continue
        passages = [f for f in fragments if regex.search(f.texte)]
        if passages:
            resultats.append(
                Resultat(chemin=fichier, passages=passages, score=float(len(passages)))
            )

    resultats.sort(key=lambda r: r.score, reverse=True)
    return resultats