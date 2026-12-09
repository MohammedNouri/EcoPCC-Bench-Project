# EcoPCC-Bench

Banc d'essai de la compression de nuages de points colorés : **G-PCC** (TMC13), **V-PCC** (TMC2) et **Draco**, comparés à **qualité géométrique égale (D1)** sur quatre grandeurs : débit, qualité, temps et **énergie** d'encodage (compteur RAPL, un seul cœur).

Auteurs : Mohammed Yassine Nouri, Ousman Djamal — Département Informatique, Faculté des sciences de Safi, Maroc.

## Résultats principaux (voir `paper/`)
- V-PCC : ×0,35 les bits de G-PCC sur les corps 8i, ×0,15 sur Owlii, mais 16 à 31 fois son énergie d'encodage.
- Draco : 0,2 à 0,65 fois l'énergie de G-PCC, mais 10 à 88 fois ses bits.
- Aucun codec ne bat G-PCC à la fois en bits et en énergie.
- Énergie = puissance (11–12 W, quasi constante) × temps ; plafonner la fréquence à 2,0 GHz divise l'énergie brute par environ deux.

## Structure du dépôt
| Dossier | Contenu |
|---|---|
| `src/` | Scripts de campagne et de mesure (codecs, lecture RAPL, `make_docs.py`) |
| `src/analyses_article/` | Scripts d'analyse et de figures de l'article (plans factoriels, options, étapes, fréquence) |
| `docs/` | `DATASETS.md` (contenus, origines, licences), protocole |
| `env/` | `versions.lock` (versions des codecs, commits, système) |
| `results_all/final/` | Tableaux de synthèse (`levels_static.csv`, `levels_dyn.csv`, `factor_amplitudes.csv`, `bd_check.csv`) et figures |
| `paper/` | Article (LaTeX) et ses figures ; `make` pour compiler |
| `data/` | **Non versionné** : à remplir par l'utilisateur (voir ci-dessous) |

## Données
Les nuages de points ne sont **pas** dans le dépôt (licences). Voir `docs/DATASETS.md` pour la liste, les frames utilisées et les liens de provenance.
- 8iVFB v2 et Owlii : licences de recherche non commerciale, à télécharger depuis leurs sources.
- Scans des CTC MPEG (Shiva, Facade, Arco, Unicorn, House) : **origine et licence à vérifier avant toute redistribution.**

## Reproduire
1. Installer les codecs aux versions de `env/versions.lock` (G-PCC `a3d15c5`, V-PCC `f891c01`, pc_error `bd6df59`, Draco `d6c1acf`).
2. Placer les données dans `data/` selon `docs/DATASETS.md`.
3. Fixer la plateforme : un cœur (`taskset`), gouverneur `performance`, machine au repos ; lecture RAPL (`/sys/class/powercap`, droits en lecture).
4. Lancer les campagnes de `src/`, puis les scripts d'analyse ; les sorties vont dans `results_all/`.
5. Compiler l'article : `cd paper && make`.

## Limites
Une plateforme (i5-1135G7, un cœur) ; RAPL non validé par wattmètre externe ; effectifs faibles ; options internes et plans factoriels sur un seul contenu. Détails dans l'article (section IX).

## Licence
Code : MIT (voir `LICENSE`). Les données et les codecs gardent leurs licences propres.
