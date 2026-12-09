#!/usr/bin/env python3
"""Genere env/versions.lock, docs/DATASETS.md, README.md et make_all.sh."""
import subprocess
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent; (ROOT / "docs").mkdir(exist_ok=True); (ROOT / "env").mkdir(exist_ok=True)
def sh(cmd):
    try: return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60, cwd=ROOT).stdout.strip()
    except Exception as e: return "indisponible (%s)" % e

cpu = sh("LC_ALL=C lscpu | grep 'Model name' | cut -d: -f2").strip(); ram = sh("free -h | awk '/^Mem/{print $2}'")
pk = sh("pip freeze | grep -i -E '^(numpy|pandas|plyfile|open3d|pyyaml|matplotlib|remotezip)==' | tr '\\n' ' '")
cache = sh("grep -E '^(BITSTREAM_TRACE|HM_VERSION|USE_HDRTOOLS|USE_V3C_CPP_CODER|CMAKE_BUILD_TYPE):' third_party/mpeg-pcc-tmc2/build/Release/CMakeCache.txt | tr '\\n' ' '")
lock = ["# EcoPCC-Bench : versions et environnement (genere par src/make_docs.py)", "date : " + sh("date -Is"),
    "systeme : " + sh("lsb_release -ds") + " | noyau " + sh("uname -r"),
    "processeur : " + cpu + " | " + sh("nproc") + " threads | " + ram + " de RAM",
    "frequence : gouverneur " + sh("cat /sys/devices/system/cpu/cpu2/cpufreq/scaling_governor") + " | pilote " + sh("cat /sys/devices/system/cpu/cpu2/cpufreq/scaling_driver"),
    "python : " + sh("python3 --version") + " | " + pk, "",
    "G-PCC (TMC13) : " + sh("git -C third_party/mpeg-pcc-tmc13 rev-parse HEAD") + " | " + sh("build/tmc3 --help 2>&1 | head -1"),
    "V-PCC (TMC2) : " + sh("git -C third_party/mpeg-pcc-tmc2 rev-parse HEAD") + " | HM-16.20+SCM-8.8 avec patch _with_RDO | options : " + cache,
    "pc_error (mpeg-pcc-dmetric) : " + sh("git -C third_party/mpeg-pcc-dmetric rev-parse HEAD") + " | " + sh("build/pc_error 2>&1 | head -1"),
    "Draco : " + sh("git -C third_party/draco describe --tags --always") + " | " + sh("git -C third_party/draco rev-parse HEAD") + " | options : -cl 7, --skip NORMAL, -qp = profondeur - 4 + k",
    "depot EcoPCC-Bench : " + sh("git rev-parse HEAD")]
(ROOT / "env/versions.lock").write_text("\n".join(lock) + "\n")

S = pd.read_csv(ROOT / "results_all/processed/summary_static.csv"); D = pd.read_csv(ROOT / "results_all/processed/summary_dyn.csv")
INFO = {
 "longdress_1300": ("8i (corps)", 10, "8iVFB v2, frame 1300 (frame des CTC G-PCC)", "Open3D k=16"),
 "loot_1200": ("8i (corps)", 10, "8iVFB v2, frame 1200", "Open3D k=16"),
 "soldier_0690": ("8i (corps)", 10, "8iVFB v2, frame 690", "ancien projet (normales fournies), verifiees ordre identique"),
 "redandblack_1550": ("8i (corps)", 10, "8iVFB v2, frame 1550", "Open3D k=16"),
 "basketball_11": ("Owlii (corps)", 11, "Owlii, frame 200 (vox11)", "normales fournies dans le fichier"),
 "dancer_11": ("Owlii (corps)", 11, "Owlii, frame 1 (vox11)", "normales fournies dans le fichier"),
 "shiva_10": ("scan 10 bits", 10, "Version 10 bits de shiva_12 (coordonnees // 4, doublons fusionnes, couleur et normales moyennees)", "normales du fichier, moyennees"),
 "facade_10": ("scan 10 bits", 10, "Version 10 bits de facade_12 (meme transformation)", "normales du fichier, moyennees"),
 "arco_10": ("scan 10 bits", 10, "Version 10 bits de arco_12 (meme transformation)", "normales du fichier, moyennees"),
 "unicorn_10": ("scan 10 bits", 10, "Version 10 bits de unicorn_13 (coordonnees // 8)", "normales du fichier, moyennees"),
 "house_10": ("scan 10 bits", 10, "Version 10 bits de house_12 (meme transformation que shiva_10)", "normales du fichier, moyennees"),
 "shiva_12": ("natif 12/13 bits", 12, "Shiva_00035_vox12.ply (contenu statique des CTC MPEG) ; provenance et licence : a completer", "normales du fichier"),
 "facade_12": ("natif 12/13 bits", 12, "Facade_00009_vox12.ply (CTC MPEG) ; provenance et licence : a completer", "normales du fichier"),
 "arco_12": ("natif 12/13 bits", 12, "Arco_Valentino_Dense_vox12.ply (CTC MPEG) ; provenance et licence : a completer", "normales du fichier"),
 "unicorn_13": ("natif 12/13 bits", 13, "ULB_Unicorn_vox13_n.ply (CTC MPEG) ; provenance et licence : a completer", "normales du fichier"),
 "house_12": ("natif 12/13 bits", 12, "House_without_roof_00057_vox12.ply (CTC MPEG) ; provenance et licence : a completer", "normales du fichier")}
st = S.groupby("content").agg(points=("pts_src", "first"), codecs=("codec", lambda x: ", ".join(sorted(set(x))))).reset_index()
md = ["# Jeux de donnees EcoPCC-Bench", "", "Genere par `src/make_docs.py`. Les fichiers de donnees ne sont pas dans le depot (voir README).", "",
      "## Contenus statiques (une frame par contenu)", "", "| Contenu | Famille | Bits | Points | Codecs mesures | Origine et traitement | Normales (pour D2) |", "|---|---|---|---|---|---|---|"]
for r in st.itertuples():
    f, b, o, n = INFO.get(r.content, ("?", "?", "a completer", "?")); md.append(f"| {r.content} | {f} | {b} | {int(r.points):,} | {r.codecs} | {o} | {n} |".replace(",", " "))
START = {"longdress": 1051, "soldier": 536, "redandblack": 1450, "loot": 1000}
md += ["", "## Sequences dynamiques (16 frames consecutives, 10 bits)", "", "| Sequence | Frames | Points (total) | Points par frame | Normales |", "|---|---|---|---|---|"]
for c, g in D.groupby("content"):
    n = int(g.frames.iloc[0]); p = int(g.pts_src.iloc[0]); md.append(f"| {c} | {START.get(c, '?')} a {START.get(c, 0) + n - 1} | {p:,} | {p // n:,} | Open3D k=16 |".replace(",", " "))
md += ["", "## Licences et citations", "",
 "- **8iVFB v2** (Longdress, Loot, Redandblack, Soldier) : voir `License.pdf` et `CiteThis.pdf` fournis avec l'archive.",
 "- **Owlii** (Basketball player, Dancer) : licence non commerciale ; citer Y. Xu, Y. Lu et Z. Wen, \"Owlii Dynamic human mesh sequence dataset\", ISO/IEC JTC1/SC29/WG11 m41658, 120e reunion MPEG, Macao, octobre 2017 (voir `CiteThis.pdf`).",
 "- **Scans des CTC MPEG** (Shiva, Facade, Arco, Unicorn, House) : provenance et licence a completer."]
(ROOT / "docs/DATASETS.md").write_text("\n".join(md) + "\n")

(ROOT / "make_all.sh").write_text("""#!/bin/bash
# Refait tous les tableaux et figures a partir des mesures (results*/raw)
cd ~/ecopcc-bench && source .venv/bin/activate
python3 src/review_all.py 3.57 | tee results_all/review.txt
python3 src/final_analysis.py | tee results_all/final_analysis.txt
python3 src/energy_factors.py | tee results_all/energy_factors.txt
python3 src/final_figures.py
""")
(ROOT / "README.md").write_text("""# EcoPCC-Bench

Compromis qualite - debit - temps - energie des codecs de nuages de points G-PCC (TMC13), V-PCC (TMC2) et Draco,
sur des contenus statiques et dynamiques de natures differentes. Plateforme : Intel Core i5-1135G7, Ubuntu 22.04, un coeur.

## Structure
- `src/` scripts (mesure : `runner.py`, `runner_dyn.py`, `factors.py`, `factors_freq.sh`, `freq_check.py` ; analyse : `review_all.py`, `final_analysis.py`, `energy_factors.py`, `final_figures.py`)
- `configs/` configurations d'experiences (`experiments*.yaml`), configurations G-PCC (generees par gen-cfg a partir des CTC) et configurations V-PCC de sequence
- `results*/` mesures brutes (`raw/runs.csv`, `raw/quality.csv`, `raw/idle.csv`, `raw/logs`) et resumes (`processed/`) ; `results_all/` analyses et figures
- `env/versions.lock` versions et environnement ; `docs/DATASETS.md` donnees
- non versionnes : `data/`, `third_party/` (sources des codecs), `build/` (binaires)

## Refaire les analyses (sans les codecs)
`bash make_all.sh`

## Refaire les mesures
Statique : `python3 src/runner.py --config configs/experiments_<campagne>.yaml --results results_<campagne>` (campagnes : noyau `experiments.yaml`, `experiments_ext10.yaml`, `experiments_draco.yaml`, `experiments_soldier.yaml`, `experiments_owlii.yaml`, `experiments_rb.yaml`).
Dynamique : `python3 src/runner_dyn.py --only <codec>[:<sequence>]` (config `experiments_dyn.yaml`, 16 frames).
Facteurs : `python3 src/factors.py --only npts,threads,cl --reps 5` et `bash src/factors_freq.sh` (demande sudo) ; controle sans codec : `python3 src/freq_check.py`.
Les mesures exigent une machine sans autre activite (fermer le navigateur, branchee sur secteur).

## Protocole de mesure
- Un coeur (`taskset -c 2`), gouverneur `performance`, energie du paquet par RAPL (`intel-rapl:0`), repos mesure 3 x 60 s avant et apres chaque campagne
- Attente d'une machine calme (autres coeurs sous 2 %) avant chaque serie ; 3 a 5 repetitions, mediane ; flux verifies identiques (MD5)
- Temps et energie mesures sans ecrire le fichier decode (G-PCC ecrit vers `/dev/shm`, obligatoire) ; qualite (D1, D2, PSNR couleur par `pc_error`) dans une phase separee
- Energie nette = energie brute - 3,57 W x duree ; incertitude : environ 3 % de repetabilite et jusqu'a 2 % liee au repos

## Limites
Une seule machine ; une frame par contenu statique ; V-PCC non converge sur les nuages natifs 12 bits epars (compares sur des versions 10 bits) ;
Owlii en statique seulement ; G-PCC et Draco image par image en dynamique ; qualite dynamique = moyenne des PSNR par frame ; memoire vive non mesuree ;
bits de TMC2 compiles avec `BITSTREAM_TRACE=ON` (le build echoue sans).
""")
import os; os.chmod(ROOT / "make_all.sh", 0o755)
print("fichiers ecrits :", "env/versions.lock, docs/DATASETS.md, README.md, make_all.sh")
