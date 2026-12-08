"""Statistiques : comptes par extension, tailles, fichiers vides."""

from pathlib import Path

from filefinder.stats import calculer_stats


def test_calculer_stats_extensions_et_tailles(tmp_path: Path):
    f1 = tmp_path / "cours.pdf"
    f2 = tmp_path / "annales.PDF"
    f3 = tmp_path / "notes.txt"
    f4 = tmp_path / "README"
    f5 = tmp_path / "vide.txt"

    f1.write_bytes(b"a" * 100)
    f2.write_bytes(b"b" * 200)
    f3.write_text("bonjour", encoding="utf-8")
    f4.write_text("readme", encoding="utf-8")
    f5.write_bytes(b"")

    stats = calculer_stats([f1, f2, f3, f4, f5])

    assert stats.nombre_fichiers == 5
    assert stats.par_extension[".pdf"] == 2
    assert stats.par_extension[".txt"] == 2
    assert stats.par_extension["(sans extension)"] == 1
    assert stats.fichiers_vides == 1
    assert stats.taille_totale == 100 + 200 + len("bonjour") + len("readme")
    assert stats.plus_gros[0] == (f2, 200)


def test_calculer_stats_liste_vide():
    stats = calculer_stats([])

    assert stats.nombre_fichiers == 0
    assert stats.taille_totale == 0
    assert stats.fichiers_vides == 0
    assert stats.plus_gros == []
    assert stats.plus_recent is None
