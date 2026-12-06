"""MoteurIndex : mêmes résultats que scanner_dossier + appliquer_filtres."""

import os
from datetime import date, datetime

import pytest

from filefinder.filtres import FiltreDate, FiltreExtension, FiltreTaille, appliquer_filtres
from filefinder.index import MoteurIndex
from filefinder.parcours import scanner_dossier


@pytest.fixture
def dossier_compare(tmp_path):
    """Arborescence variée : extensions, tailles (avec doublons) et dates fixées."""
    (tmp_path / "archives").mkdir()
    # nom, taille en octets, jour de modification (janvier 2026)
    fichiers = [
        ("cours.txt", 10, 1),
        ("NOTES.TXT", 50, 10),
        ("rapport.pdf", 50, 10),  # même taille et même jour que NOTES.TXT
        ("Resume.PDF", 100, 20),
        ("lisez.md", 0, 5),
        ("LISEZMOI", 30, 15),  # sans extension
        ("archives/ancien.txt", 200, 1),
        ("archives/vieux.pdf", 10, 20),
    ]
    for nom, taille, jour in fichiers:
        chemin = tmp_path / nom
        chemin.write_text("a" * taille)
        # Midi pour ne pas tomber sur un changement de jour selon le fuseau.
        horodatage = datetime(2026, 1, jour, 12).timestamp()
        os.utime(chemin, (horodatage, horodatage))
    return tmp_path


@pytest.fixture
def moteur(dossier_compare):
    moteur = MoteurIndex()
    moteur.construire(dossier_compare)
    return moteur


def test_sans_critere_tous_les_fichiers(moteur, dossier_compare):
    assert set(moteur.rechercher()) == set(scanner_dossier(dossier_compare))
    assert len(moteur.table) == 8


def test_resultat_trie(moteur):
    resultat = moteur.rechercher(extensions=[".txt"])

    assert resultat == sorted(resultat)


def test_intersection_extension_et_taille(moteur, dossier_compare):
    resultat = moteur.rechercher(extensions=[".txt"], taille_max=50)

    assert resultat == sorted([dossier_compare / "NOTES.TXT", dossier_compare / "cours.txt"])


def test_dossier_vide(tmp_path):
    moteur = MoteurIndex()
    moteur.construire(tmp_path)

    assert moteur.rechercher() == []
    assert moteur.rechercher(taille_min=0) == []


def filtres_equivalents(extensions=None, taille_min=None, taille_max=None, apres=None, avant=None):
    """Construit les filtres comme cli.py, seulement pour les critères donnés."""
    filtres = []
    if extensions is not None:
        filtres.append(FiltreExtension(extensions))
    if taille_min is not None or taille_max is not None:
        filtres.append(FiltreTaille(taille_min, taille_max))
    if apres is not None or avant is not None:
        filtres.append(FiltreDate(apres, avant))
    return filtres


@pytest.mark.parametrize(
    "criteres",
    [
        pytest.param({}, id="aucun-critere"),
        pytest.param({"extensions": [".txt"]}, id="extension"),
        pytest.param({"extensions": ["PDF", ".Txt"]}, id="extensions-casse-mixte"),
        pytest.param({"extensions": [".docx"]}, id="extension-inconnue"),
        pytest.param({"extensions": []}, id="liste-extensions-vide"),
        pytest.param({"taille_min": 50}, id="taille-min-egale-doublon"),
        pytest.param({"taille_max": 30}, id="taille-max"),
        pytest.param({"taille_min": 0, "taille_max": 0}, id="taille-zero"),
        pytest.param({"taille_min": 11, "taille_max": 29}, id="taille-intervalle-vide"),
        pytest.param({"apres": date(2026, 1, 10)}, id="apres-borne-incluse"),
        pytest.param({"avant": date(2026, 1, 10)}, id="avant-borne-incluse"),
        pytest.param({"apres": date(2026, 1, 10), "avant": date(2026, 1, 10)}, id="un-seul-jour"),
        pytest.param({"apres": date(2026, 1, 2), "avant": date(2026, 1, 4)}, id="dates-sans-fichier"),
        pytest.param(
            {"extensions": [".txt", ".pdf"], "taille_min": 10, "taille_max": 100,
             "apres": date(2026, 1, 5), "avant": date(2026, 1, 20)},
            id="tout-combine",
        ),
    ],
)
def test_meme_resultat_que_les_filtres(moteur, dossier_compare, criteres):
    attendu = appliquer_filtres(scanner_dossier(dossier_compare), filtres_equivalents(**criteres))

    assert set(moteur.rechercher(**criteres)) == set(attendu)
