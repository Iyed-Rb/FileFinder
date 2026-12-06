"""Index ordonné : retrouve vite les ids dont la valeur est dans un intervalle.

Sert deux fois dans MoteurIndex : pour la taille et pour la date.
Principe : on remplit une liste de couples (valeur, id), on la trie une seule
fois, puis on cherche les bornes par dichotomie (module bisect).
"""

from bisect import bisect_left, bisect_right


def valeur_du_couple(couple: tuple) -> object:
    """Renvoie la valeur d'un couple (valeur, id) : bisect ne compare que ça."""
    return couple[0]


class IndexOrdonne:
    def __init__(self):
        self.couples: list[tuple] = []
        self.trie = False

    def ajouter(self, valeur, identifiant: int) -> None:
        """Ajoute à la fin, sans trier (le tri se fait une fois dans finaliser)."""
        self.couples.append((valeur, identifiant))
        # La liste n'est plus forcément triée.
        self.trie = False

    def finaliser(self) -> None:
        """Trie la liste par valeur (puis par id) : à appeler avant de chercher."""
        self.couples.sort()
        self.trie = True

    def chercher_intervalle(self, minimum=None, maximum=None) -> set[int]:
        """Ids dont la valeur v vérifie minimum <= v <= maximum (bornes incluses).

        None veut dire « pas de borne » de ce côté.
        """
        if not self.trie:
            raise RuntimeError(
                "Index non finalisé : appeler finaliser() avant de chercher."
            )

        if minimum is None:
            debut = 0
        else:
            # bisect_left : première position où valeur >= minimum.
            # Les valeurs égales au minimum sont donc gardées (borne incluse).
            debut = bisect_left(self.couples, minimum, key=valeur_du_couple)

        if maximum is None:
            fin = len(self.couples)
        else:
            # bisect_right : position juste après la dernière valeur <= maximum.
            # Les valeurs égales au maximum, même en double, sont gardées.
            fin = bisect_right(self.couples, maximum, key=valeur_du_couple)

        # Si minimum > maximum, debut >= fin et la tranche est vide.
        return {identifiant for _, identifiant in self.couples[debut:fin]}
