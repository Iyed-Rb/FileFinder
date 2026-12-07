# Résultats du benchmark de l'index

- Date : 2026-12-07 15:36
- Python : 3.14.4
- Données : faux fichiers (random.seed(42)), N = [1000, 10000, 50000]
- Répétitions : 5 (on garde la médiane des temps)

Scénarios : **A** = une recherche par taille ; **B** = une recherche taille + date + extension ; **C** = 10 recherches différentes.

## N = 1 000 fichiers

| Scénario | Sans index (s) | Construction (s) | Recherche(s) (s) | stat() sans | stat() avec | Gain total | Gain recherche | Trouvés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A (1 rech.) | 0.0068 | 0.0107 | 0.0009 | 1000 | 1000 | × 0.6 | × 8.0 | 910 |
| B (1 rech.) | 0.0083 | 0.0118 | 0.0001 | 230 | 1000 | × 0.7 | × 59.0 | 59 |
| C (10 rech.) | 0.0659 | 0.0119 | 0.0022 | 5734 | 1000 | × 4.7 | × 30.3 | 1912 |

## N = 10 000 fichiers

| Scénario | Sans index (s) | Construction (s) | Recherche(s) (s) | stat() sans | stat() avec | Gain total | Gain recherche | Trouvés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A (1 rech.) | 0.0971 | 0.1435 | 0.0067 | 10000 | 10000 | × 0.6 | × 14.4 | 9022 |
| B (1 rech.) | 0.0831 | 0.1396 | 0.0026 | 2263 | 10000 | × 0.6 | × 31.5 | 528 |
| C (10 rech.) | 0.9043 | 0.1555 | 0.0305 | 57535 | 10000 | × 4.9 | × 29.7 | 18971 |

## N = 50 000 fichiers

| Scénario | Sans index (s) | Construction (s) | Recherche(s) (s) | stat() sans | stat() avec | Gain total | Gain recherche | Trouvés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A (1 rech.) | 0.5229 | 0.7929 | 0.0436 | 50000 | 50000 | × 0.6 | × 12.0 | 45190 |
| B (1 rech.) | 0.4596 | 0.7696 | 0.0180 | 11983 | 50000 | × 0.6 | × 25.6 | 2834 |
| C (10 rech.) | 5.0749 | 0.9565 | 0.1998 | 287509 | 50000 | × 4.4 | × 25.4 | 94862 |

## Comment lire ces chiffres

- **Sans index** : pour chaque recherche, `scanner_dossier` + `appliquer_filtres`.
- **Avec index** : `MoteurIndex.construire` une fois, puis `MoteurIndex.rechercher`.
- **Gain total** = sans index / (construction + recherches) : construction comprise.
- **Gain recherche** = sans index / recherches seules : une fois l'index construit.
- **stat()** : appels à `Path.stat` (filtres de taille/date, `TableFichiers.ajouter`).
  Le `os.stat` fait par `Path.is_file()` pendant le parcours n'est pas compté :
  depuis Python 3.14 il ne passe plus par `Path.stat`. Il coûte un appel par
  fichier et par parcours, pour les deux méthodes.
- Les deux méthodes ont été vérifiées : elles trouvent exactement les mêmes fichiers.
