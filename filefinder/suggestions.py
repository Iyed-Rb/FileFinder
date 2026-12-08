"""Suggestions « Vouliez-vous dire » (B5) : le mot le plus proche par distance de Levenshtein."""

from filefinder.normalisation import Normalisateur

# Créé une fois : sert à comparer les mots sans majuscules ni accents.
normalisateur = Normalisateur()


class Suggestion:

    def __init__(self):
        self.seuil_court = 1
        self.seuil_long = 2

    def distance_levenshtein(self, mot1, mot2):
        """Calcule la distance entre deux mots."""

        n = len(mot1)
        m = len(mot2)

        tableau = [[0] * (m + 1) for _ in range(n + 1)]

        for i in range(n + 1):
            tableau[i][0] = i

        for j in range(m + 1):
            tableau[0][j] = j

        for i in range(1, n + 1):
            for j in range(1, m + 1):

                if mot1[i - 1] == mot2[j - 1]:
                    cout = 0
                else:
                    cout = 1

                suppression = tableau[i - 1][j] + 1
                insertion = tableau[i][j - 1] + 1
                substitution = tableau[i - 1][j - 1] + cout

                tableau[i][j] = min(
                    suppression,
                    insertion,
                    substitution
                )

        return tableau[n][m]

    def suggerer(self, mot, vocabulaire):
        """Cherche le mot le plus proche dans le vocabulaire."""

        mot = normalisateur.normaliser(mot)

        if len(mot) <= 4:
            seuil = self.seuil_court
        else:
            seuil = self.seuil_long

        meilleure_suggestion = None
        meilleure_distance = seuil + 1

        for candidat in vocabulaire:

            candidat_normalise = normalisateur.normaliser(candidat)

            if candidat_normalise == mot:
                continue

            distance = self.distance_levenshtein(
                mot, candidat_normalise
            )

            if distance <= seuil and distance < meilleure_distance:
                meilleure_distance = distance
                meilleure_suggestion = candidat

        return meilleure_suggestion

