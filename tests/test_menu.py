"""Menu interactif : config, tutoriel, traitement des choix et saisies invalides.

Rien n'est écrit dans le vrai dossier personnel : le chemin de la config est
toujours donné en paramètre (tmp_path), et le clavier est remplacé par une liste.
"""

import sys
import types
from pathlib import Path

import pytest
from rich.console import Console

import filefinder.affichage as affichage
from filefinder import menu
from filefinder.index import stockage
from filefinder.menu import ecrire_config, lancer_menu, lire_config, traiter_choix


def clavier(*reponses):
    """Fausse fonction input() : renvoie les réponses dans l'ordre, puis simule Ctrl+D."""
    restantes = list(reponses)

    def lire(invite=""):
        if not restantes:
            raise EOFError
        return restantes.pop(0)

    return lire


@pytest.fixture
def sortie(monkeypatch):
    """Remplace la console Rich par une console qui enregistre ce qui est affiché."""
    console = Console(record=True, width=200)
    monkeypatch.setattr(affichage, "console", console)
    return console


@pytest.fixture
def config_vue(tmp_path):
    """Chemin d'une config où le tutoriel a déjà été vu (pour aller droit au menu)."""
    chemin = tmp_path / "config" / "config.json"
    ecrire_config(chemin, {"tutoriel_vu": True})
    return chemin


@pytest.fixture
def etat(tmp_path):
    """État du menu pour appeler traiter_choix directement."""
    dossier = tmp_path / "docs"
    (dossier / "archives").mkdir(parents=True)
    (dossier / "td_recursivite.txt").write_text("Exercice 1\nExercice 2\n", encoding="utf-8")
    (dossier / "cours_python.txt").write_text("Le langage Python\n", encoding="utf-8")
    (dossier / "archives" / "vieux.pdf").write_bytes(b"x" * 300)
    return {
        "dossier": dossier,
        "config": {},
        "chemin_config": tmp_path / "config.json",
        "continuer": True,
    }


# --- configuration ---------------------------------------------------------------


def test_config_aller_retour_et_creation_du_dossier(tmp_path):
    chemin = tmp_path / "a" / "b" / "config.json"

    ecrire_config(chemin, {"tutoriel_vu": True, "dernier_dossier": "exemples"})

    assert lire_config(chemin) == {"tutoriel_vu": True, "dernier_dossier": "exemples"}


@pytest.mark.parametrize(
    "contenu",
    [
        pytest.param("{pas du json", id="json-abime"),
        pytest.param("", id="fichier-vide"),
        pytest.param("[1, 2]", id="pas-un-dictionnaire"),
        pytest.param(None, id="absent"),
    ],
)
def test_config_absente_ou_abimee(tmp_path, contenu):
    chemin = tmp_path / "config.json"
    if contenu is not None:
        chemin.write_text(contenu, encoding="utf-8")

    assert lire_config(chemin) == {}


# --- boucle principale -----------------------------------------------------------


def test_premier_lancement_montre_le_tutoriel_puis_le_memorise(tmp_path, sortie):
    chemin = tmp_path / "config.json"

    lancer_menu(chemin, clavier("", "", "0"))
    texte = sortie.export_text()

    assert "Bienvenue dans FileFinder" in texte
    assert "étape 4/4" in texte
    assert lire_config(chemin)["tutoriel_vu"] is True


def test_tutoriel_pas_remontre_ensuite(config_vue, sortie):
    lancer_menu(config_vue, clavier("0"))

    assert "Bienvenue" not in sortie.export_text()


def test_tutoriel_peut_etre_passe(tmp_path, sortie):
    chemin = tmp_path / "config.json"

    lancer_menu(chemin, clavier("q", "0"))
    texte = sortie.export_text()

    assert "étape 1/4" in texte
    assert "étape 2/4" not in texte
    assert lire_config(chemin)["tutoriel_vu"] is True


def test_revoir_le_tutoriel(config_vue, sortie):
    lancer_menu(config_vue, clavier("12", "", "", "", "0"))

    assert "étape 4/4" in sortie.export_text()


def test_quitter_dit_au_revoir(config_vue, sortie):
    lancer_menu(config_vue, clavier("0"))

    assert "Au revoir" in sortie.export_text()


@pytest.mark.parametrize("saisie", ["abc", "", "99", "-1", " "])
def test_choix_invalide_redemande(config_vue, sortie, saisie):
    lancer_menu(config_vue, clavier(saisie, "0"))
    texte = sortie.export_text()

    assert "Choix invalide : tapez un nombre de 0 à 12." in texte
    assert "Au revoir" in texte


@pytest.mark.parametrize("erreur", [EOFError, KeyboardInterrupt])
def test_ctrl_d_et_ctrl_c_quittent_proprement(config_vue, sortie, erreur):
    def lire(invite=""):
        raise erreur

    lancer_menu(config_vue, lire)

    assert "Au revoir" in sortie.export_text()


def test_tutoriel_interrompu_n_est_pas_memorise(tmp_path, sortie):
    chemin = tmp_path / "config.json"

    lancer_menu(chemin, clavier())  # Ctrl+D dès la première question

    assert lire_config(chemin) == {}


def test_config_illisible_ne_fait_pas_planter(tmp_path, sortie):
    chemin = tmp_path / "config.json"
    chemin.write_text("{abîmé", encoding="utf-8")

    lancer_menu(chemin, clavier("q", "0"))

    assert "Bienvenue" in sortie.export_text()
    assert lire_config(chemin)["tutoriel_vu"] is True


def test_config_impossible_a_ecrire_ne_fait_pas_planter(tmp_path, sortie):
    bloque = tmp_path / "fichier"
    bloque.write_text("je suis un fichier, pas un dossier")

    lancer_menu(bloque / "config.json", clavier("q", "0"))

    assert "Au revoir" in sortie.export_text()


def test_le_menu_affiche_le_dossier_et_les_entrees(config_vue, sortie):
    lancer_menu(config_vue, clavier("0"))
    texte = sortie.export_text()

    assert "Dossier actuel" in texte
    assert "Mettre à jour l'index" in texte
    assert "(bientôt)" not in texte  # l'index et les stats existent maintenant


def test_dernier_dossier_est_repris(tmp_path, sortie):
    chemin = tmp_path / "config.json"
    ecrire_config(chemin, {"tutoriel_vu": True, "dernier_dossier": str(tmp_path)})

    lancer_menu(chemin, clavier("0"))

    assert str(tmp_path) in sortie.export_text()


# --- actions ---------------------------------------------------------------------


def test_recherche_par_nom_avec_jokers(etat, sortie):
    traiter_choix("1", etat, clavier("td_*.txt"))
    texte = sortie.export_text()

    assert "td_recursivite.txt" in texte
    assert "cours_python.txt" not in texte


def test_recherche_dans_le_contenu(etat, sortie):
    traiter_choix("2", etat, clavier("python"))
    texte = sortie.export_text()

    assert "cours_python.txt" in texte
    assert "td_recursivite.txt" not in texte


def test_recherche_par_regex(etat, sortie):
    traiter_choix("5", etat, clavier(r"Exercice \d"))
    texte = sortie.export_text()

    assert "td_recursivite.txt" in texte
    assert "2 passage(s)" in texte


def test_regex_invalide_affiche_un_message_sans_planter(etat, sortie):
    traiter_choix("5", etat, clavier("fact("))

    assert "parenthèse non fermée" in sortie.export_text()


@pytest.mark.parametrize("choix", ["1", "2", "5", "10"])
def test_saisie_vide_retourne_au_menu(etat, sortie, choix):
    traiter_choix(choix, etat, clavier("  "))

    assert "Saisie vide" in sortie.export_text()


def test_filtrer_par_extension_et_taille(etat, sortie):
    # extension, taille min, taille max, date après, date avant
    traiter_choix("6", etat, clavier(".pdf .txt", "100", "", "", ""))
    texte = sortie.export_text()

    assert "vieux.pdf" in texte
    assert "cours_python.txt" not in texte  # trop petit


def test_filtrer_redemande_les_saisies_invalides(etat, sortie):
    # extension, puis taille min (« abc » et « -5 » refusées, « 100 » acceptée), taille max,
    # date après (« 2026-13-01 » refusée, « 2000-01-01 » acceptée), date avant.
    traiter_choix("6", etat, clavier("", "abc", "-5", "100", "", "2026-13-01", "2000-01-01", ""))
    texte = sortie.export_text()

    assert "Taille invalide : abc" in texte
    assert "positive ou nulle" in texte
    assert "Date invalide : 2026-13-01" in texte
    assert "vieux.pdf" in texte


def test_filtrer_bornes_inversees(etat, sortie):
    traiter_choix("6", etat, clavier("", "100", "10", "", ""))

    assert "dépasse" in sortie.export_text()


def test_changer_de_dossier_memorise_le_choix(etat, sortie, tmp_path):
    nouveau = tmp_path / "docs" / "archives"

    traiter_choix("10", etat, clavier(str(tmp_path / "inexistant"), ))
    assert "Dossier introuvable" in sortie.export_text()
    assert etat["dossier"] == tmp_path / "docs"

    traiter_choix("10", etat, clavier(str(nouveau)))
    assert etat["dossier"] == nouveau
    assert lire_config(etat["chemin_config"])["dernier_dossier"] == str(nouveau)


def test_statistiques_bientot_tant_que_le_lot_1_est_absent(etat, sortie, monkeypatch):
    monkeypatch.setattr(menu, "_stats_disponibles", lambda: False)

    traiter_choix("8", etat, clavier())

    assert "arrivent bientôt" in sortie.export_text()


def test_statistiques_branchees_quand_elles_existent(etat, sortie, monkeypatch):
    appels = []
    faux = types.ModuleType("filefinder.stats")
    faux.calculer_stats = lambda fichiers: ("stats", len(fichiers))
    monkeypatch.setitem(sys.modules, "filefinder.stats", faux)
    monkeypatch.setattr(
        affichage, "afficher_stats", lambda stats, dossier=None: appels.append((stats, dossier)),
        raising=False,
    )

    traiter_choix("8", etat, clavier())

    assert appels == [(("stats", 3), etat["dossier"])]


def test_mettre_a_jour_l_index(etat, sortie, capsys, tmp_path, monkeypatch):
    # Entrée 11 = --reindexer ; l'index va dans tmp_path, pas dans le vrai index/.
    monkeypatch.setattr(stockage, "DOSSIER_INDEX", tmp_path / "index")

    traiter_choix("11", etat, clavier())

    assert "Index recréé : 3 fichiers" in capsys.readouterr().out
    assert stockage.index_existe(etat["dossier"])


def test_dossier_disparu_ne_fait_pas_planter(etat, sortie, monkeypatch):
    def en_panne(dossier):
        raise OSError("Permission refusée")

    monkeypatch.setattr(menu, "scanner_dossier", en_panne)

    traiter_choix("2", etat, clavier("python"))

    assert "Permission refusée" in sortie.export_text()