# Structure du depot EcoPCC-Bench

| Dossier | Contenu |
|---|---|
| src/ | scripts : runner.py (statique), runner_dyn.py (dynamique), factors.py (facteurs de l'energie), review_all.py (controle et energies unifiees), final_analysis.py, energy_factors.py, final_figures.py, make_docs.py, by_content.py, scripts shell des campagnes |
| configs/ | experiments_*.yaml (une par campagne), gpcc/ et vpcc/ (configurations des codecs ; `vpcc/*.cfg` sont a recopier dans third_party/mpeg-pcc-tmc2/cfg/eco/ pour rejouer les options V-PCC) |
| env/ | versions.lock : versions des logiciels et de la machine |
| docs/ | DATASETS.md, STRUCTURE.md, licences/ |
| data/bin/ | nuages binaires utilises par les codecs |
| data/raw/ | originaux (8iVFBv2, Owlii, statiques) |
| data/norm_o3d/, data/norm_dyn/ | normales calculees pour D2 |
| data/factors/ | sous-echantillons de Longdress pour l'etude du nombre de points |
| data/by_content/ | vue : un dossier par contenu, liens vers le nuage et ses normales |
| results/ | campagne du noyau (Longdress, Loot) |
| results_ext/, results_draco/, results_soldier/, results_owlii/, results_rb/ | campagnes statiques |
| results_dyn/ | campagne dynamique |
| results_factors/ | facteurs : points, threads, niveau Draco, frequence |
| results_all/ | processed/ (resumes), final/ (CSV finaux, figures, journal de chronometrage V-PCC) |
| third_party/ | TMC13, TMC2, Draco, pc_error |
| build/ | binaires compiles utilises par les runners |
| logs/ | journaux : `logs/*.log` (runners), `logs/campagnes/` (journaux et fichiers de progression des scripts night.sh et day.sh), `logs/build/` (compilation de Draco), `logs/options_*.log` (campagne d'options) |
| results_options/ | campagne des options internes (G-PCC : octree/trisoup x RAHT/lifting ; V-PCC : base, depth2, rdoq_off, ts_off, seg256) ; seuls `*/processed/summary.csv` sont versionnes |
| figures/ | figures de la section 9.7 (`fig_options_*.png`), produites par `src/options_analysis.py` |
| data/options_*.csv | donnees tidy et rapports a qualite egale des options internes (versionnes de force) |
