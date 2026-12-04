"""FiltreDate : date de modification avant, après ou entre deux dates, bornes incluses."""

import os
from datetime import date, datetime

import pytest

from filefinder.filtres import FiltreDate, appliquer_filtres


@pytest.fixture
def fichiers_dates(tmp_path):
    """Trois fichiers modifiés le 1er, le 10 et le 20 janvier 2026."""
    fichiers = []
    for jour in (1, 10, 20):
        chemin = tmp_path / f"fichier_{jour}.txt"
        chemin.write_text("x")
        # Midi pour ne pas tomber sur un changement de jour selon le fuseau.
        horodatage = datetime(2026, 1, jour, 12).timestamp()
        os.utime(chemin, (horodatage, horodatage))
        fichiers.append(chemin)
    return fichiers


@pytest.mark.parametrize(
    "date_min, date_max, jours_attendus",
    [
        pytest.param(date(2026, 1, 10), None, [10, 20], id="apres-borne-incluse"),
        pytest.param(None, date(2026, 1, 10), [1, 10], id="avant-borne-incluse"),
        pytest.param(date(2026, 1, 1), date(2026, 1, 10), [1, 10], id="entre-deux-dates"),
        pytest.param(date(2026, 1, 10), date(2026, 1, 10), [10], id="un-seul-jour"),
        pytest.param(date(2026, 1, 2), date(2026, 1, 9), [], id="aucun-resultat"),
        pytest.param(None, None, [1, 10, 20], id="sans-borne"),
    ],
)
def test_filtre_date(fichiers_dates, date_min, date_max, jours_attendus):
    resultat = appliquer_filtres(fichiers_dates, [FiltreDate(date_min, date_max)])

    attendu = [f for f in fichiers_dates if int(f.stem.split("_")[1]) in jours_attendus]
    assert resultat == attendu


def test_bornes_inversees():
    with pytest.raises(ValueError):
        FiltreDate(date_min=date(2026, 2, 1), date_max=date(2026, 1, 1))


def test_fichier_absent_refuse(tmp_path):
    assert FiltreDate(date_min=date(2026, 1, 1)).accepte(tmp_path / "absent.txt") is False
