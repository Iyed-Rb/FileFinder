"""Normalisation du texte (B3) : minuscules et sans accents, pour comparer « Élève » et « eleve »."""

import unicodedata


class Normalisateur:

    def normaliser(self, texte: str) -> str:
        """
        Normalise un texte en supprimant les accents
        et les majuscules.
        """

        # Transformer les majuscules en minuscules
        texte = texte.casefold()

        # Décomposer les caractères accentués
        texte = unicodedata.normalize("NFD", texte)

        # Supprimer les accents
        texte_normalise = "".join(
            caractere
            for caractere in texte
            if unicodedata.category(caractere) != "Mn"
        )

        return texte_normalise

