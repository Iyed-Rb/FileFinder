"""Suggestion (B5) : distance de Levenshtein et « Vouliez-vous dire »."""

import pytest

from filefinder.suggestions import Suggestion


@pytest.mark.parametrize(
    "mot1, mot2, distance",
    [
        pytest.param("chat", "chat", 0, id="identiques"),
        pytest.param("chat", "chats", 1, id="insertion"),
        pytest.param("chat", "chien", 3, id="plusieurs-changements"),
        pytest.param("pyhton", "python", 2, id="lettres-inversees"),
        pytest.param("pointeru", "pointeur", 2, id="lettres-inversees-a-la-fin"),
        pytest.param("niche", "chien", 4, id="anagramme"),
        pytest.param("", "abc", 3, id="mot-vide"),
        pytest.param("kitten", "sitting", 3, id="exemple-classique"),
    ],
)
def test_distance_levenshtein(mot1, mot2, distance):
    assert Suggestion().distance_levenshtein(mot1, mot2) == distance


VOCABULAIRE = ["chat", "chien", "liste", "pointeur", "python", "récursivité"]


@pytest.mark.parametrize(
    "mot, attendu",
    [
        pytest.param("pyhton", "python", id="faute-de-frappe"),
        pytest.param("PYHTON", "python", id="majuscules"),
        pytest.param("recursivte", "récursivité", id="sans-accents-renvoie-le-mot-d-origine"),
        pytest.param("cht", "chat", id="mot-court-seuil-1"),
        pytest.param("chta", None, id="mot-court-distance-2-trop-loin"),
        pytest.param("zzzzzz", None, id="rien-de-proche"),
        pytest.param("python", None, id="mot-deja-present"),
    ],
)
def test_suggerer(mot, attendu):
    assert Suggestion().suggerer(mot, VOCABULAIRE) == attendu
