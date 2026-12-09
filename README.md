# EcoPCC-Bench

Compromis qualite - debit - temps - energie des codecs de nuages de points G-PCC (TMC13), V-PCC (TMC2) et Draco,
sur des contenus statiques et dynamiques de natures differentes. Plateforme : Intel Core i5-1135G7, Ubuntu 22.04, un coeur.

Auteurs : Mohammed Yassine Nouri, Ousman Djamal — Departement Informatique, Faculte des sciences de Safi, Maroc.

## Resultats principaux (article dans `paper/`)
- V-PCC : x0,35 les bits de G-PCC sur les corps 8i, x0,15 sur Owlii, mais 16 a 31 fois son energie d'encodage.
- Draco : 0,2 a 0,65 fois l'energie de G-PCC, mais 10 a 88 fois ses bits.
- Aucun codec ne bat G-PCC a la fois en bits et en energie ; energie = puissance (11-12 W) x temps.

## Structure
- `src/` scripts (mesure : `runner.py`, `runner_dyn.py`, `factors.py`, `factors_freq.sh`, `freq_check.py` ; analyse : `review_all.py`, `final_analysis.py`, `energy_factors.py`, `final_figures.py`)
- `configs/` configurations d'experiences (`experiments*.yaml`), configurations G-PCC (generees par gen-cfg a partir des CTC) et configurations V-PCC de sequence
- `results*/` mesures brutes (`raw/runs.csv`, `raw/quality.csv`, `raw/idle.csv`, `raw/logs`) et resumes (`processed/`) ; `results_all/` analyses et figures
- `env/versions.lock` versions et environnement ; `docs/DATASETS.md` donnees
- `paper/` article (LaTeX) et ses figures : `cd paper && make`
- non versionnes : `data/`, `third_party/` (sources des codecs), `build/` (binaires)

## Refaire les analyses (sans les codecs)
`bash make_all.sh`

## Refaire les mesures
Statique : `python3 src/runner.py --config configs/experiments_<campagne>.yaml --results results_<campagne>` (campagnes : noyau `experiments.yaml`, `experiments_ext10.yaml`, `experiments_draco.yaml`, `experiments_soldier.yaml`, `experiments_owlii.yaml`, `experiments_rb.yaml`).
Dynamique : `python3 src/runner_dyn.py --only <codec>[:<sequence>]` (config `experiments_dyn.yaml`, 16 frames).
Facteurs : `python3 src/factors.py --only npts,threads,cl --reps 5` et `bash src/factors_freq.sh` (demande sudo) ; controle sans codec : `python3 src/freq_check.py`.
Les mesures exigent une machine sans autre activite (fermer le navigateur, branchee sur secteur).

## Options internes des codecs

Campagne qui fait varier un réglage interne à la fois sur Redandblack 1550 (rapport pratique, section 9.7) :
G-PCC (octree ou trisoup, RAHT ou lifting : `configs/experiments_opt_*.yaml`) et V-PCC All-Intra
(`configs/experiments_vopt_*.yaml` : référence, `depth2`, `rdoq_off`, `ts_off`, `seg256`).

Pour rejouer la campagne V-PCC sur une autre machine, les configurations du codec vidéo et de la segmentation
sont dans `configs/vpcc/` ; `third_party/` n'est pas versionné, il faut donc les y recopier avant de lancer :

    cp configs/vpcc/*.cfg third_party/mpeg-pcc-tmc2/cfg/eco/

Le correctif de `src/runner.py` (clé `extra_cfgs` de la configuration V-PCC) est déjà dans le dépôt.

Pour refaire l'analyse et les figures à partir des résultats (`results_options/*/processed/summary.csv`) :

    python3 src/options_analysis.py --from-results

Sans option, le script relit les CSV déjà présents dans `data/` (`options_gpcc.csv`, `options_vpcc.csv`) ;
il écrit `data/options_ratios.csv` (rapports à qualité égale) et `figures/fig_options_*.png`.

## Protocole de mesure
- Un coeur (`taskset -c 2`), gouverneur `performance`, energie du paquet par RAPL (`intel-rapl:0`), repos mesure 3 x 60 s avant et apres chaque campagne
- Attente d'une machine calme (autres coeurs sous 2 %) avant chaque serie ; 3 a 5 repetitions, mediane ; flux verifies identiques (MD5)
- Temps et energie mesures sans ecrire le fichier decode (G-PCC ecrit vers `/dev/shm`, obligatoire) ; qualite (D1, D2, PSNR couleur par `pc_error`) dans une phase separee
- Energie nette = energie brute - 3,57 W x duree ; incertitude : environ 3 % de repetabilite et jusqu'a 2 % liee au repos

## Limites
Une seule machine ; une frame par contenu statique ; V-PCC non converge sur les nuages natifs 12 bits epars (compares sur des versions 10 bits) ;
Owlii en statique seulement ; G-PCC et Draco image par image en dynamique ; qualite dynamique = moyenne des PSNR par frame ; memoire vive non mesuree ;
bits de TMC2 compiles avec `BITSTREAM_TRACE=ON` (le build echoue sans).

## Donnees et licences
Les nuages de points ne sont pas dans le depot. 8iVFB v2 et Owlii : licences de recherche non commerciale, a telecharger depuis leurs sources (voir `docs/DATASETS.md`). Scans des CTC MPEG (Shiva, Facade, Arco, Unicorn, House) : provenance et licence a verifier avant toute redistribution.

## Chemins
Les runners supposent le depot dans `~/ecopcc-bench`. Les configurations V-PCC de `configs/vpcc/sequence/*.cfg` contiennent un chemin absolu `/home/mohammed/ecopcc-bench/...` : adapter avec
`sed -i "s#/home/mohammed#$HOME#g" configs/vpcc/sequence/*.cfg`.

## Licence
Code : MIT (voir `LICENSE`). Donnees et codecs : licences propres.
