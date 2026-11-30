"""LecteurPdf : une page avec du texte = un Fragment, numéros de page à partir de 1."""

from filefinder.lecteurs import LecteurPdf


def test_une_page(creer_pdf):
    chemin = creer_pdf("cours.pdf", ["Chapitre 1"])

    fragments = LecteurPdf().lire_fragments(chemin)

    assert len(fragments) == 1
    assert fragments[0].texte == "Chapitre 1"
    assert fragments[0].page == 1
    assert fragments[0].ligne is None


def test_plusieurs_pages(creer_pdf):
    chemin = creer_pdf("cours.pdf", ["Page un", "Page deux", "Page trois"])

    fragments = LecteurPdf().lire_fragments(chemin)

    assert [(f.page, f.texte) for f in fragments] == [
        (1, "Page un"),
        (2, "Page deux"),
        (3, "Page trois"),
    ]


def test_page_blanche_ignoree_sans_decaler_les_numeros(creer_pdf):
    chemin = creer_pdf("cours.pdf", ["Début", "", "Fin"])

    fragments = LecteurPdf().lire_fragments(chemin)

    assert [f.page for f in fragments] == [1, 3]


def test_pdf_sans_texte(creer_pdf):
    chemin = creer_pdf("vide.pdf", [""])

    assert LecteurPdf().lire_fragments(chemin) == []
