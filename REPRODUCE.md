# Reproduire les tableaux et figures de l'article

Mesures par repetition : results*/raw/runs.csv (energie, temps, MD5, taille), idle.csv (repos, P0 = 3,57 W),
quality.csv (D1, D2, PSNR couleur ; series.csv en dynamique).
Nuages de points, videos intermediaires (raw/work) et journaux : non versionnes.

Controle : bash scripts/check_raw.sh
Reconstruire (sans les codecs) : creer un venv, pip install numpy pandas matplotlib plyfile PyYAML, puis bash make_all.sh
make_all.sh suppose le depot dans ~/ecopcc-bench (lien symbolique possible).
Versions : env/versions.lock ; version exacte : tag article-v1.
