"""Entrées ajoutées au menu : phrase, requête, doublons, mode libre, état de l'index.

Elles appellent main() de cli.py ; hors terminal (tests), main affiche
un chemin par ligne sur stdout et ses erreurs sur stderr.
"""

import pytest
from rich.console import Console

import filefinder.affichage as affichage
from filefinder.index import stockage
from filefinder.menu import ecrire_config, lancer_menu, traiter_choix


def clavier(*reponses):
    """Fausse fonction input() : renvoie les réponses dans l'ordre, puis simule Ctrl+D."""
    restantes = list(reponses)

    def lire(invite=""):
        if not restantes:
            raise EOFError
        return restantes.pop(0)

    return lire


@pytest.fixture(autouse=True)
def dossier_index_temporaire(tmp_path, monkeypatch):
    """Les index vont dans tmp_path/index, jamais dans le vrai index/ du projet."""
    monkeypatch.setattr(stockage, "DOSSIER_INDEX", tmp_path / "index")


@pytest.fixture
def sortie(monkeypatch):
    console = Console(record=True, width=200)
    monkeypatch.setattr(affichage, "console", console)
    return console


@pytest.fixture
def etat(tmp_path):
    dossier = tmp_path / "docs"
    (dossier / "archives").mkdir(parents=True)
    (dossier / "td_recursivite.txt").write_text("Une liste chaînée\nExercice 1\n", encoding="utf-8")
    (dossier / "cours_python.txt").write_text("Le langage Python\n", encoding="utf-8")
    (dossier / "archives" / "copie.txt").write_text("Le langage Python\n", encoding="utf-8")
    return {
        "dossier": dossier,
        "config": {},
        "chemin_config": tmp_path / "config.json",
        "continuer": True,
    }


def noms(texte):
    return {ligne.rsplit("/", 1)[-1] for ligne in texte.splitlines() if "/" in ligne}


def test_phrase_exacte(etat, sortie, capsys):
    traiter_choix("3", etat, clavier("liste chaînée"))

    assert noms(capsys.readouterr().out) == {"td_recursivite.txt"}


def test_requete(etat, sortie, capsys):
    traiter_choix("4", etat, clavier("python ET NON exercice"))

    assert noms(capsys.readouterr().out) == {"cours_python.txt", "copie.txt"}


def test_requete_invalide_revient_au_menu(etat, sortie, capsys, tmp_path):
    chemin = tmp_path / "config.json"
    ecrire_config(chemin, {"tutoriel_vu": True, "dernier_dossier": str(etat["dossier"])})

    lancer_menu(chemin, clavier("4", "python ET", "0"))

    assert "Requête incomplète" in capsys.readouterr().err
    assert "Au revoir" in sortie.export_text()


def test_doublons(etat, sortie, capsys):
    traiter_choix("7", etat, clavier())

    assert noms(capsys.readouterr().out) == {"cours_python.txt", "copie.txt"}


def test_mode_libre(etat, sortie, capsys):
    traiter_choix("9", etat, clavier('--nom "td_*" --extension .txt'))

    assert noms(capsys.readouterr().out) == {"td_recursivite.txt"}


def test_mode_libre_erreur_revient_au_menu(etat, sortie, capsys, tmp_path):
    chemin = tmp_path / "config.json"
    ecrire_config(chemin, {"tutoriel_vu": True, "dernier_dossier": str(etat["dossier"])})

    lancer_menu(chemin, clavier("9", "--taille-min abc", "", "9", "--help", "", "0"))

    sorties = capsys.readouterr()
    assert "--taille-min" in sorties.err  # message d'argparse
    assert "usage:" in sorties.out  # --help n'a pas fait quitter non plus
    assert "Au revoir" in sortie.export_text()


@pytest.mark.parametrize(
    "ligne, message",
    [('--nom "td', "Guillemet non fermé"), ("   ", "")],
)
def test_mode_libre_guillemet_ou_ligne_vide(etat, sortie, capsys, ligne, message):
    traiter_choix("9", etat, clavier(ligne))

    assert message in sortie.export_text()
    assert noms(capsys.readouterr().out) == set()  # rien n'a été lancé


def test_en_tete_etat_de_l_index(etat, sortie, capsys, tmp_path):
    chemin = tmp_path / "config.json"
    ecrire_config(chemin, {"tutoriel_vu": True, "dernier_dossier": str(etat["dossier"])})

    lancer_menu(chemin, clavier("11", "0"))  # 11 = mettre à jour l'index
    texte = sortie.export_text()

    assert "Index : non (lancez l'entrée Mettre à jour l'index)" in texte
    assert "Index : oui (contenu : oui)" in texte
