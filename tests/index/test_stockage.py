"""Stockage JSON : un aller-retour sauvegarde -> chargement ne change aucun résultat."""

import json
import os
import re
from datetime import date, datetime
from pathlib import Path

import pytest

from filefinder.index import MoteurIndex, stockage


@pytest.fixture(autouse=True)
def dossier_index_temporaire(tmp_path, monkeypatch):
    """Les index vont dans tmp_path/index, jamais dans le vrai index/ du projet."""
    dossier_index = tmp_path / "index"
    monkeypatch.setattr(stockage, "DOSSIER_INDEX", dossier_index)
    return dossier_index


@pytest.fixture
def dossier(tmp_path):
    """Dossier indexé, distinct du dossier des index : tailles, dates, extensions variées."""
    racine = tmp_path / "donnees"
    (racine / "archives").mkdir(parents=True)
    for nom, taille, jour in [
        ("cours.txt", 10, 1),
        ("NOTES.TXT", 50, 10),
        ("rapport.pdf", 50, 10),
        ("Résumé.PDF", 100, 20),
        ("LISEZMOI", 30, 15),
        ("archives/ancien.txt", 200, 1),
        ("archives/vieux.md", 0, 20),
    ]:
        chemin = racine / nom
        chemin.write_text("a" * taille)
        # Midi pour ne pas tomber sur un changement de jour selon le fuseau.
        horodatage = datetime(2026, 1, jour, 12).timestamp()
        os.utime(chemin, (horodatage, horodatage))
    return racine


def construire(dossier):
    moteur = MoteurIndex()
    moteur.construire(dossier.resolve())
    return moteur


@pytest.mark.parametrize(
    "criteres",
    [
        pytest.param({}, id="aucun-critere"),
        pytest.param({"extensions": [".txt"]}, id="extension"),
        pytest.param({"extensions": ["PDF", ".md"]}, id="plusieurs-extensions"),
        pytest.param({"extensions": [".docx"]}, id="extension-inconnue"),
        pytest.param({"taille_min": 50}, id="taille-min"),
        pytest.param({"taille_max": 30}, id="taille-max"),
        pytest.param({"taille_min": 0, "taille_max": 0}, id="taille-zero"),
        pytest.param({"apres": date(2026, 1, 10)}, id="apres"),
        pytest.param({"avant": date(2026, 1, 10)}, id="avant"),
        pytest.param(
            {"extensions": [".txt", ".pdf"], "taille_min": 10, "apres": date(2026, 1, 5)},
            id="combine",
        ),
    ],
)
def test_aller_retour_memes_resultats(dossier, criteres):
    moteur = construire(dossier)
    stockage.sauvegarder(moteur, dossier)

    recharge = stockage.charger(dossier)

    assert len(recharge.table) == len(moteur.table)
    assert recharge.rechercher(**criteres) == moteur.rechercher(**criteres)


def test_nom_du_fichier_index(dossier, dossier_index_temporaire):
    chemin = stockage.chemin_index(dossier)

    assert chemin.parent == dossier_index_temporaire
    assert re.fullmatch(r"donnees_[0-9a-f]{6}\.json", chemin.name)


def test_chemin_relatif_ou_absolu_meme_index(dossier, monkeypatch):
    monkeypatch.chdir(dossier.parent)

    assert stockage.chemin_index(dossier) == stockage.chemin_index(dossier.parent / "." / "donnees")
    assert stockage.chemin_index(dossier) == stockage.chemin_index(Path("donnees"))


def test_deux_dossiers_de_meme_nom(tmp_path):
    premier = tmp_path / "a" / "cours"
    second = tmp_path / "b" / "cours"

    assert stockage.chemin_index(premier) != stockage.chemin_index(second)


def test_format_du_json(dossier):
    avant_sauvegarde = set(dossier.rglob("*"))
    chemin = stockage.sauvegarder(construire(dossier), dossier)
    contenu = json.loads(chemin.read_text(encoding="utf-8"))

    assert contenu["version"] == 1
    assert contenu["dossier"] == str(dossier.resolve())
    assert len(contenu["fichiers"]) == 7
    for entree in contenu["fichiers"]:
        assert os.path.isabs(entree["chemin"])
        assert set(entree) == {"chemin", "taille", "date", "extension"}
    # Rien n'a été écrit dans le dossier indexé.
    assert set(dossier.rglob("*")) == avant_sauvegarde


def ecrire_index(dossier, texte):
    chemin = stockage.chemin_index(dossier)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(texte, encoding="utf-8")


@pytest.mark.parametrize(
    "contenu",
    [
        pytest.param("{ pas du json", id="json-corrompu"),
        pytest.param(json.dumps({"version": 99, "dossier": "x", "fichiers": []}), id="mauvaise-version"),
        pytest.param(json.dumps({"version": 1}), id="cle-manquante"),
    ],
)
def test_charger_index_illisible(dossier, contenu):
    ecrire_index(dossier, contenu)

    with pytest.raises(ValueError, match="Index illisible"):
        stockage.charger(dossier)


def test_charger_index_d_un_autre_dossier(dossier):
    ecrire_index(dossier, json.dumps({"version": 1, "dossier": "/ailleurs", "fichiers": []}))

    with pytest.raises(ValueError, match="autre dossier"):
        stockage.charger(dossier)


def test_charger_sans_index(dossier):
    with pytest.raises(ValueError, match="Index illisible"):
        stockage.charger(dossier)


def test_supprimer(dossier):
    stockage.supprimer(dossier)  # aucun index : pas d'erreur

    stockage.sauvegarder(construire(dossier), dossier)
    assert stockage.index_existe(dossier)

    stockage.supprimer(dossier)
    assert not stockage.index_existe(dossier)


# --- cache en mémoire (menu : un seul processus) -----------------------------


def test_deux_chargements_meme_moteur(dossier):
    stockage.sauvegarder(construire(dossier), dossier)

    assert stockage.charger(dossier) is stockage.charger(dossier)


def test_reindexer_recharge_le_moteur(dossier):
    from filefinder.cli import main

    stockage.sauvegarder(construire(dossier), dossier)
    avant = stockage.charger(dossier)

    main([str(dossier), "--reindexer"])
    apres = stockage.charger(dossier)

    assert apres is not avant
    assert stockage.charger(dossier) is apres  # et de nouveau en cache
