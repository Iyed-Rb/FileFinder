# FileFinder - L2 Python Project

## 1. FileFinder

FileFinder is a file search engine that runs in the terminal.
You pick a folder, and the program finds files by their **name**
(with `*` and `?` wildcards), their **extension**, their **size**, their modification **date**
or their **content** (`.txt`, `.pdf`, `.docx` and `.xlsx` files), with the matching passages highlighted.
An **index** can be built to speed up searches: it never changes
the results, it only makes them faster.
It was built as a university project for the Object-Oriented Programming module.

## 2. Installation

You need **Python 3.10 or newer**. From the project folder:

```bash
python -m venv .venv                 # optional: an isolated environment
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e .
```

`pip install -e .` installs the dependencies listed in `pyproject.toml`:

- `pymupdf`: reads the text of PDF files;
- `rich`: colored output in the terminal (tables, panels, highlighting);
- `python-docx`: reads Word files (`.docx`);
- `openpyxl`: reads Excel files (`.xlsx`);
- `matplotlib`: draws the benchmark charts.

The program works on Linux, Windows and macOS: paths are handled with
`pathlib`, and the content index uses `sqlite3`, which ships with Python.

## 3. Usage

### a. Interactive menu

Running the program **without arguments** opens a menu, handy when you don't know the options:

```bash
python scanner.py
```

On the first run, a short tutorial is shown. The menu header shows the current
folder and the state of its index (« Index : oui (contenu : oui) » or « Index : non »).
The entries:

| No. | Entry |
|---|---|
| 1 | Search by name (`*` and `?` wildcards) |
| 2 | Search in content |
| 3 | Exact phrase |
| 4 | Query (ET / OU / NON, i.e. AND / OR / NOT) |
| 5 | Search with a regex |
| 6 | Filter (extension, size, date) |
| 7 | Find duplicates |
| 8 | Folder statistics |
| 9 | Free mode (type options as on the command line) |
| 10 | Change folder |
| 11 | Update the index |
| 12 | Show the tutorial again |
| 0 | Quit |

The last folder used is remembered in `~/.filefinder/config.json`.

### b. Command line

```bash
python scanner.py DOSSIER [options]
```

| Option | Purpose | Example |
|---|---|---|
| `DOSSIER` | Folder to scan (subfolders included) | `python scanner.py exemples` |
| `-h`, `--help` | Show the help | `python scanner.py --help` |
| `--extension EXT [EXT ...]` | Keep one or more extensions | `--extension .txt .pdf` |
| `--nom TEXTE` | Text in the file name; `*` and `?` wildcards accepted | `--nom "td_*"` |
| `--exact` | With `--nom`: full name, extension included | `--nom cours.txt --exact` |
| `--taille-min N` | Minimum size in bytes (inclusive) | `--taille-min 500` |
| `--taille-max N` | Maximum size in bytes (inclusive) | `--taille-max 2000` |
| `--apres AAAA-MM-JJ` | Modified on that day or later | `--apres 2026-11-01` |
| `--avant AAAA-MM-JJ` | Modified on that day or earlier | `--avant 2026-12-31` |
| `--contenu TEXTE` | Text to search for inside the files | `--contenu pointeur` |
| `--phrase TEXTE` | Words that follow each other, in this order | `--phrase "liste chaînée"` |
| `--requete EXPR` | Query with `ET`, `OU`, `NON` (AND, OR, NOT) and parentheses | `--requete "python ET NON pointeur"` |
| `--regex EXPR` | Regular expression in the content (case-sensitive) | `--regex "TD \d+"` |
| `--doublons` | Files with exactly identical content | `--doublons` |
| `--stats` | File statistics (count, sizes, extensions) | `--stats` |
| `--indexer` | Build the folder's index | `--indexer` |
| `--reindexer` | Delete the folder's index and rebuild it | `--reindexer` |

A few rules:
- Filters (`--extension`, `--nom`, sizes, dates) can be combined with each other and with a search mode.
- `--contenu`, `--phrase`, `--requete`, `--regex`, `--doublons` and `--stats` are mutually exclusive: only one at a time.
- Text search ignores case and accents: `eleve` finds « Élève ».
  It also searches inside words: `ointe` finds « pointeur ».
- In a terminal, results are shown in color (tables, highlighted passages with their line,
  page or cell). When redirected to a file or another program, they are written one path per line.
- The last line gives the number of files, the method and the time,
  for example `3 fichier(s) trouvé(s) (via l'index, 0,00 s)`.

Examples on the provided `exemples/` folder:

```bash
# Name with wildcards: the WHOLE name must match the pattern
python scanner.py exemples --nom "td_*"
#   -> exemples/td_recursivite.pdf

# Name + extension
python scanner.py exemples --nom "cours_*" --extension .txt
#   -> cours_algo.txt, cours_langage_c.txt, cours_python.txt

# Size and date
python scanner.py exemples --taille-min 500 --apres 2026-11-01
#   -> files of at least 500 bytes modified since November 1, 2026

# Content, ignoring accents and case
python scanner.py exemples --contenu eleve
#   -> exemples/archives/notes_eleves_latin1.txt (which contains « élève »)

# Typo: a suggestion is offered
python scanner.py exemples --contenu pyhton
#   -> 0 files, then: Vouliez-vous dire : « Python » ? (Did you mean "Python"?)

# Exact phrase: the words must follow each other, in this order
python scanner.py exemples --phrase "liste chaînée"
#   -> 4 files, including td_recursivite.pdf (page 3)

# Logical query
python scanner.py exemples --requete "python ET (liste OU pointeur)"
#   -> notes_eleves_latin1.txt, cours_python.txt, resume_python.pdf

# Regular expression
python scanner.py exemples --regex "Exercice \d"
#   -> exemples/td_recursivite.pdf, with its 3 exercises highlighted

# Duplicates and statistics
python scanner.py exemples --doublons
#   -> one group of 4 identical files (here, empty files)
python scanner.py exemples --stats
#   -> 11 files, 3 extensions (.txt, .pdf, .md), 4 empty files

# Index
python scanner.py exemples --indexer      # -> Index créé : 11 fichiers
python scanner.py exemples --reindexer    # -> Index recréé : 11 fichiers
```

### c. The index

Without an index, every search walks the whole folder again, and rereads every file
for a content search. The index does this work **only once**:

- `--indexer` (or menu entry 11) walks the folder and stores the information
  in the `index/` folder at the root of the project (never inside the indexed folder):
  - `index/<folder name>_<6 characters>.json`: path, size, date and extension
    of each file;
  - `index/<folder name>_<6 characters>.db`: a **SQLite FTS5** database holding
    the text of each file, to find the files containing a word very quickly.
- After that, the index is used **automatically** if it exists: the last line
  then shows « via l'index » instead of « sans index ».
- Results are **identical** with or without the index. For content, the index
  only provides the list of candidate files, which are then reread exactly as
  without the index, hence the same highlighted passages.
- In the menu, the loaded index stays in memory between two searches.
- If files have been added, modified or deleted, run `--reindexer` again.
- `--regex` always rereads the files, without the index.

## 4. Project structure

```
FileFinder/
├── scanner.py                  entry point: python scanner.py
├── pyproject.toml              project name, Python version, dependencies
├── filefinder/
│   ├── __init__.py             the package
│   ├── cli.py                  command-line options, choice with or without index
│   ├── menu.py                 interactive menu and tutorial
│   ├── parcours.py             lists the files of a folder and its subfolders
│   ├── filtres.py              extension, name, size, date filters (abstract class Filtre)
│   ├── motifs.py               * and ? wildcards in names, regular expressions
│   ├── contenu.py              text and phrase search in file content
│   ├── requetes.py             ET / OU / NON queries with parentheses
│   ├── doublons.py             files with identical content
│   ├── stats.py                statistics (count, sizes, extensions, largest files)
│   ├── normalisation.py        text without case or accents
│   ├── suggestions.py          "Did you mean" (Levenshtein distance)
│   ├── modeles.py              Fragment (piece of text + position) and Resultat classes
│   ├── affichage.py            colored output with Rich, passage highlighting
│   ├── lecteurs/
│   │   ├── __init__.py         gathers the readers
│   │   ├── base.py             abstract class Lecteur
│   │   ├── texte.py            .txt files (one line = one fragment)
│   │   ├── pdf.py              .pdf files (one page = one fragment)
│   │   ├── docx.py             Word .docx files (one paragraph = one fragment)
│   │   └── excel.py            Excel .xlsx files (one cell = one fragment)
│   └── index/
│       ├── __init__.py         gathers the index classes
│       ├── table_fichiers.py   file table: one number per file
│       ├── index_extension.py  extension -> file numbers
│       ├── index_ordonne.py    sorted lists (size, date) and range search (bisect)
│       ├── moteur_index.py     builds the index and combines the search criteria
│       ├── stockage.py         JSON save and load, in-memory cache
│       └── index_contenu.py    content index with SQLite FTS5
├── benchmark/
│   ├── __init__.py             the benchmark package
│   ├── benchmark.py            measures times with and without index, draws the charts
│   ├── filtres.png             chart: 10 filter searches
│   └── contenu.png             chart: cumulative time of --contenu
└── exemples/                   small demo folder (see section 6)
```

## 5. Benchmark

```bash
python -m benchmark.benchmark
```

The script creates fake `.txt` files in a temporary folder, with varied sizes,
dates and texts (always the same ones thanks to `random.seed(42)`).
It then compares the method without index and the method with index, checking
that they find exactly the same files. Everything is deleted at the end.
It takes about 15 seconds.

- **Filters**: 10 searches by extension, size and date, on 1,000, 10,000 and 50,000 files.
  Without index: one walk of the folder per search. With index: a single walk
  to build the index, then 10 in-memory searches.
- **Content**: searching for a rare word in 10,000 files. Without index, every file
  is reread on each search. With index, the FTS5 database is built first, then only
  the candidate files are reread.

![10 filter searches](benchmark/filtres.png)

![Cumulative time of --contenu](benchmark/contenu.png)

Measured figures (they vary slightly between machines and runs):

| Measurement | Without index | With index | Speedup |
|---|---:|---:|---:|
| 10 filter searches, 50,000 files (build included) | 4.05 s | 0.94 s | × 4.3 |
| 1 content search, 10,000 files | 0.68 s | 0.020 s | × 35 |
| Building the content index, 10,000 files | | 0.77 s | |

The content index **pays off from 2 searches on**: its build time is quickly recovered.

## 6. Example data

The `exemples/` folder is there to try every kind of search:

| File | Content and purpose |
|---|---|
| `cours_algo.txt` | algorithms course (recursion, linked lists) |
| `cours_langage_c.txt` | C course on pointers |
| `cours_python.txt` | Python course |
| `resume_python.pdf` | 2-page Python summary: search inside a PDF |
| `td_recursivite.pdf` | 3-page exercise sheet with 3 exercises: positions by page, regex « Exercice \d » |
| `rapport_casse.pdf` | damaged PDF: it is skipped without crashing the program |
| `cours.txt`, `notes.md` | empty files: statistics, duplicates |
| `archives/notes_eleves_latin1.txt` | student notes encoded in Latin-1 (not UTF-8): accents read correctly |
| `archives/ancien.txt`, `archives/ancien_rapport.txt` | empty files in a subfolder: recursive search, duplicates |

## 7. Limitations and possible improvements

Current limitations, and ideas for future improvements:

- **Automatic index update**: today, if files are added, modified or
  deleted, you have to run `--reindexer` again (or menu entry 11).
  Idea: compare modification dates and reread only the changed files.
- **Windows paths**: under WSL, a path like `C:\Users\...` is not
  converted automatically; you have to write `/mnt/c/Users/...`.
  Idea: convert these paths automatically.
- **Default folder**: the command line always requires a folder;
  on the first run, the menu uses the current folder, then it reuses
  the last folder used.
- **Regex**: `--regex` does not use the index and always rereads the
  files, because the index stores whole words and a regex can
  describe any pattern.
- **Formats**: only .txt, .pdf, .docx and .xlsx are read; other files
  are found by name, extension, size and date only.
