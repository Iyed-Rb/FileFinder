# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

FileFinder is a terminal file search engine (L2 university Python project, team of four). Code, identifiers, docstrings, comments, CLI help text and the README are all in **French**; keep new code consistent with that (e.g. `fichiers`, `dossier`, `lire_fragments`, `filtrer_*`).

## Commands

Requires Python ≥ 3.10 (uses `int | None` syntax). A `.venv` exists at the repo root.

```bash
pip install -e ".[dev]"                     # install (runtime dep: pymupdf; dev: pytest)
python scanner.py DOSSIER [--extension .txt] [--nom texte] [--exact]
python scanner.py exemples --extension .txt # sample data lives in exemples/
python -m pytest                            # all tests
python -m pytest tests/filtres/test_filtre_nom.py                # one file
python -m pytest "tests/filtres/test_filtre_nom.py::test_filtre_nom[exact]"   # one parametrized case
```

No linter or formatter is configured.

## Architecture

Pipeline: `scanner.py` → `cli.main()` parses args and builds a list of `Filtre` objects → `parcours.scanner_dossier()` returns a flat list of `Path` (recursive `rglob`, files only) → `filtres.appliquer_filtres(fichiers, filtres)` keeps files accepted by every filter, preserving order.

- **Filters** (`filtres.py`): abstract `Filtre` with `accepte(chemin) -> bool`; subclasses `FiltreExtension`, `FiltreNom`, `FiltreTaille`, `FiltreDate` take their parameters in `__init__`, where invalid bounds raise `ValueError`. Extension and name matching are case-insensitive (name uses `casefold`; `exact=True` compares the full filename including extension). `FiltreTaille` and `FiltreDate` are tested but **not yet wired into the CLI**.
- **Readers** (`lecteurs/`): abstract `Lecteur` in `base.py` with class attribute `extensions` and abstract `lire_fragments(chemin: Path) -> list[Fragment]`; `LecteurTexte` (`.txt`) and `LecteurPdf` (`.pdf`), one module per format. A reader only reads — it never searches or prints. Text reader yields one `Fragment` per line (`ligne`, 1-based); PDF reader (PyMuPDF) yields one per non-empty page (`page`, 1-based). Empty input → `[]`.
- **`Fragment`** (`modeles.py`): frozen dataclass with `texte` plus optional position fields (`ligne`, `page`, `feuille`, `cellule`); fields not applicable to a format stay `None`. This abstraction lets content search stay format-agnostic while reporting exact result locations. New formats (e.g. spreadsheets, which `feuille`/`cellule` anticipate) should follow the same contract.
- **`Resultat`** (`modeles.py`): first draft of a search hit — `chemin`, `passages: list[Fragment]`, `score` — expected to evolve with content search.
- **Tests** mirror the package layout (`tests/filtres/`, `tests/lecteurs/`, no `__init__.py`, so test basenames must stay unique). `tests/conftest.py` builds all inputs in `tmp_path` (sample tree, `.txt`, PDFs generated with pymupdf via the `creer_pdf` factory); tests don't rely on `exemples/`. CLI tests monkeypatch `sys.argv` and compare output as sets since `rglob` order isn't guaranteed.
- **`contenu.py`**: placeholder for content search — intended to pick the right reader per file, search fragments, and keep their positions.

## Status / planned work (from README, v1.0)

Not done yet: remaining CLI options, content search, other file formats, error handling (permissions, unreadable files), and an index for faster search compared against direct search. Open design questions: final format list, option syntax, accent handling, index storage, and matching phrases split across fragments. `Fragment` and filter signatures may still change.
