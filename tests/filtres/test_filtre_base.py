"""Filtre est abstraite, et appliquer_filtres combine plusieurs filtres en gardant l'ordre."""

from pathlib import Path

import pytest

from filefinder.filtres import Filtre, FiltreExtension, FiltreNom, appliquer_filtres


def test_filtre_ne_peut_pas_etre_instancie():
    with pytest.raises(TypeError):
        Filtre()


def test_sous_classe_sans_accepte_refusee():
    class FiltreIncomplet(Filtre):
        pass

    with pytest.raises(TypeError):
        FiltreIncomplet()


def test_sans_filtre_tout_est_garde():
    fichiers = [Path("b.txt"), Path("a.pdf")]

    assert appliquer_filtres(fichiers, []) == fichiers


def test_plusieurs_filtres_doivent_tous_accepter():
    fichiers = [Path("cours.txt"), Path("cours.pdf"), Path("notes.txt")]

    resultat = appliquer_filtres(fichiers, [FiltreExtension([".txt"]), FiltreNom("cours")])

    assert resultat == [Path("cours.txt")]
