"""Doublons : même taille ne suffit pas, il faut le même contenu."""

from pathlib import Path

from filefinder.doublons import calculer_hash, trouver_doublons


def test_calculer_hash_fichiers_identiques(tmp_path: Path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("bonjour", encoding="utf-8")
    f2.write_text("bonjour", encoding="utf-8")

    assert calculer_hash(f1) == calculer_hash(f2)


def test_trouver_doublons_meme_taille_mais_contenu_different(tmp_path: Path):
    dup1 = tmp_path / "copie1.txt"
    dup2 = tmp_path / "copie2.txt"
    abc = tmp_path / "abc.txt"
    abd = tmp_path / "abd.txt"
    seul = tmp_path / "unique.txt"

    dup1.write_text("identique", encoding="utf-8")
    dup2.write_text("identique", encoding="utf-8")
    abc.write_text("abc", encoding="utf-8")
    abd.write_text("abd", encoding="utf-8")
    seul.write_text("autre", encoding="utf-8")

    groupes = trouver_doublons([dup1, dup2, abc, abd, seul])

    assert len(groupes) == 1
    assert set(groupes[0]) == {dup1, dup2}


def test_trouver_doublons_fichiers_vides(tmp_path: Path):
    vide1 = tmp_path / "vide1.txt"
    vide2 = tmp_path / "vide2.txt"
    vide1.write_bytes(b"")
    vide2.write_bytes(b"")

    groupes = trouver_doublons([vide1, vide2])

    assert len(groupes) == 1
    assert set(groupes[0]) == {vide1, vide2}


def test_trouver_doublons_aucun_doublon(tmp_path: Path):
    f1 = tmp_path / "un.txt"
    f2 = tmp_path / "deux.txt"
    f1.write_text("111", encoding="utf-8")
    f2.write_text("222", encoding="utf-8")

    assert trouver_doublons([f1, f2]) == []
