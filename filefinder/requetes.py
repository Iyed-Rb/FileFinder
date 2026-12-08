"""Requêtes logiques sur le contenu : ET, OU, NON et parenthèses.

La requête est découpée en jetons, puis lue en arbre (un nœud par opérateur),
puis évaluée en ensembles de fichiers. Priorité : NON, puis ET, puis OU.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Mot:
    """Feuille de l'arbre : un mot à chercher."""

    texte: str


@dataclass(frozen=True)
class Non:
    """NON enfant : les fichiers qui ne correspondent pas à l'enfant."""

    enfant: Noeud


@dataclass(frozen=True)
class Et:
    """gauche ET droite : intersection."""

    gauche: Noeud
    droite: Noeud


@dataclass(frozen=True)
class Ou:
    """gauche OU droite : union."""

    gauche: Noeud
    droite: Noeud


Noeud = Mot | Non | Et | Ou


def decouper_requete(requete: str) -> list[str]:
    """Découpe la requête en jetons ; les parenthèses deviennent des jetons à part."""
    texte_prepare = requete.replace("(", " ( ").replace(")", " ) ")
    jetons = texte_prepare.split()
    if not jetons:
        raise ValueError("La requête ne peut pas être vide.")
    return jetons


def lire_ou(jetons: list[str], pos: int) -> tuple[Noeud, int]:
    """Lit une suite de termes séparés par OU (priorité la plus faible)."""
    noeud, pos = lire_et(jetons, pos)
    while pos < len(jetons) and jetons[pos] == "OU":
        pos += 1
        droite, pos = lire_et(jetons, pos)
        noeud = Ou(gauche=noeud, droite=droite)
    return noeud, pos


def lire_et(jetons: list[str], pos: int) -> tuple[Noeud, int]:
    """Lit une suite de termes séparés par ET."""
    noeud, pos = lire_non(jetons, pos)
    while pos < len(jetons) and jetons[pos] == "ET":
        pos += 1
        droite, pos = lire_non(jetons, pos)
        noeud = Et(gauche=noeud, droite=droite)
    return noeud, pos


def lire_non(jetons: list[str], pos: int) -> tuple[Noeud, int]:
    """Lit un NON (éventuellement répété) devant un terme."""
    if pos < len(jetons) and jetons[pos] == "NON":
        pos += 1
        enfant, pos = lire_non(jetons, pos)
        return Non(enfant=enfant), pos
    return lire_base(jetons, pos)


def lire_base(jetons: list[str], pos: int) -> tuple[Noeud, int]:
    """Lit un mot ou une expression entre parenthèses."""
    if pos >= len(jetons):
        raise ValueError("Requête incomplète : un mot ou une expression était attendu.")
    jeton = jetons[pos]
    if jeton == "(":
        pos += 1
        sous_noeud, pos = lire_ou(jetons, pos)
        if pos >= len(jetons) or jetons[pos] != ")":
            raise ValueError("Parenthèse fermante ')' manquante.")
        pos += 1
        return sous_noeud, pos

    if jeton in {"ET", "OU", ")"}:
        raise ValueError(f"Jeton inattendu : '{jeton}'.")

    pos += 1
    return Mot(texte=jeton), pos


def evaluer(
    noeud: Noeud,
    tous_fichiers: set[Path],
    chercher_mot: Callable[[str], set[Path]],
) -> set[Path]:
    """Calcule l'ensemble des fichiers qui correspondent au nœud."""
    if isinstance(noeud, Mot):
        return chercher_mot(noeud.texte)

    if isinstance(noeud, Non):
        return tous_fichiers - evaluer(noeud.enfant, tous_fichiers, chercher_mot)

    if isinstance(noeud, Et):
        gauche = evaluer(noeud.gauche, tous_fichiers, chercher_mot)
        droite = evaluer(noeud.droite, tous_fichiers, chercher_mot)
        return gauche & droite

    if isinstance(noeud, Ou):
        gauche = evaluer(noeud.gauche, tous_fichiers, chercher_mot)
        droite = evaluer(noeud.droite, tous_fichiers, chercher_mot)
        return gauche | droite

    raise ValueError("Type de nœud inconnu dans l'arbre de requête.")


def executer_requete(
    requete: str,
    fichiers: list[Path],
    chercher_mot: Callable[[str], set[Path]],
) -> set[Path]:
    """Lit la requête, vérifie qu'elle est complète, puis l'évalue sur les fichiers."""
    jetons = decouper_requete(requete)
    arbre, pos = lire_ou(jetons, 0)
    if pos != len(jetons):
        raise ValueError(f"Requête invalide : jeton inattendu '{jetons[pos]}' à la fin.")
    return evaluer(arbre, set(fichiers), chercher_mot)
