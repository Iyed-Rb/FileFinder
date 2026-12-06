"""TableFichiers : ids 1, 2, 3..., un seul stat(), fichiers illisibles ignorés."""

from filefinder.index import InfosFichier, TableFichiers


def test_ids_successifs(creer_fichier):
    table = TableFichiers()

    ids = [table.ajouter(creer_fichier(nom, 5)) for nom in ("a.txt", "b.txt", "c.txt")]

    assert ids == [1, 2, 3]
    assert len(table) == 3
    assert table.tous_les_ids() == {1, 2, 3}


def test_infos_lues(creer_fichier):
    chemin = creer_fichier("Rapport.PDF", 42)
    table = TableFichiers()

    identifiant = table.ajouter(chemin)

    assert table.obtenir(identifiant) == InfosFichier(
        chemin=chemin,
        taille=42,
        date=chemin.stat().st_mtime,
        extension=".pdf",
    )


def test_fichier_sans_extension(creer_fichier):
    table = TableFichiers()

    identifiant = table.ajouter(creer_fichier("LISEZMOI", 1))

    assert table.obtenir(identifiant).extension == ""


def test_fichier_inaccessible_ignore(tmp_path, creer_fichier):
    table = TableFichiers()

    assert table.ajouter(tmp_path / "absent.txt") is None
    assert len(table) == 0

    # L'échec n'a pas consommé d'id : le premier vrai fichier reçoit 1.
    assert table.ajouter(creer_fichier("present.txt", 1)) == 1


def test_table_vide():
    table = TableFichiers()

    assert len(table) == 0
    assert table.tous_les_ids() == set()
