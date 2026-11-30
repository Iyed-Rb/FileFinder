"""Lecteur est abstraite : on ne peut l'instancier que via une sous-classe complète."""

import pytest

from filefinder.lecteurs import Lecteur, LecteurPdf, LecteurTexte


def test_lecteur_ne_peut_pas_etre_instancie():
    with pytest.raises(TypeError):
        Lecteur()


def test_sous_classe_sans_lire_fragments_refusee():
    class LecteurIncomplet(Lecteur):
        pass

    with pytest.raises(TypeError):
        LecteurIncomplet()


@pytest.mark.parametrize(
    "classe, extension",
    [(LecteurTexte, ".txt"), (LecteurPdf, ".pdf")],
)
def test_lecteurs_concrets(classe, extension):
    lecteur = classe()

    assert isinstance(lecteur, Lecteur)
    assert extension in lecteur.extensions
