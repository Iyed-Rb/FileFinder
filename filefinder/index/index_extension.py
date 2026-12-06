"""Index des extensions : pour chaque extension, l'ensemble des ids des fichiers."""


def normaliser_extension(extension: str) -> str:
    """Même règle que FiltreExtension : "TXT", ".txt", "..Txt" donnent ".txt"."""
    return "." + extension.lower().lstrip(".")


class IndexExtension:
    """Dictionnaire extension -> ensemble d'ids, par exemple {".txt": {1, 4}}."""

    def __init__(self):
        self.ids_par_extension: dict[str, set[int]] = {}

    def ajouter(self, extension: str, identifiant: int) -> None:
        """Range l'id sous son extension (déjà sous la forme ".pdf", ou "")."""
        # setdefault crée l'ensemble vide la première fois qu'on voit l'extension.
        self.ids_par_extension.setdefault(extension.lower(), set()).add(identifiant)

    def chercher(self, extensions: list[str]) -> set[int]:
        """Ids des fichiers ayant l'une des extensions (union).

        Insensible à la casse ; une extension inconnue ne donne rien.
        Avec une liste vide, aucun fichier, comme FiltreExtension([]).
        """
        resultat = set()
        for extension in extensions:
            cle = normaliser_extension(extension)
            # get(..., set()) : extension jamais vue -> ensemble vide.
            resultat |= self.ids_par_extension.get(cle, set())
        return resultat
