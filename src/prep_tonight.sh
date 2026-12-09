#!/bin/bash
cd ~/ecopcc-bench && source .venv/bin/activate

echo "##### 1. alerte Unicorn 10 bits (G-PCC)"
python3 - <<'PY'
import pandas as pd
q = pd.read_csv("results_ext/raw/quality.csv")
print(q[(q.codec == "gpcc") & (q.content == "unicorn_10")][["rate", "bpp", "pts_src", "pts_dec", "D1", "D2", "Y"]].round(3).to_string(index=False))
PY
for r in r05 r06; do echo "--- $r"; grep -E "mse[12],PSNR \(p2plane|mseF,PSNR \(p2plane" results_ext/raw/logs/gpcc/unicorn_10/$r/pcerror.log; done

echo "##### 2. fusion noyau + extension, courbes des 7 contenus"
mkdir -p results_all/processed
python3 - <<'PY'
import pandas as pd
a = pd.read_csv("results/processed/summary.csv"); a["campagne"] = "noyau"
b = pd.read_csv("results_ext/processed/summary.csv"); b["campagne"] = "extension"
s = pd.concat([a, b], ignore_index=True); s.to_csv("results_all/processed/summary.csv", index=False)
print(len(a), "+", len(b), "=", len(s), "lignes")
PY
python3 - <<'PY'
from pathlib import Path
p = Path.home() / "ecopcc-bench/src/plot_results.py"; s = p.read_text()
if "--contents" in s: print("plot_results : option deja presente")
else:
    def rep(old, new):
        global s
        assert s.count(old) == 1, f"bloc introuvable : {old[:60]!r}"; s = s.replace(old, new)
    rep('    ap.add_argument("--out", default=str(ROOT / "results/figures"))', '    ap.add_argument("--out", default=str(ROOT / "results/figures"))\n    ap.add_argument("--contents", default="")')
    rep('    s = pd.read_csv(a.summary)\n', '    s = pd.read_csv(a.summary)\n    if a.contents: s = s[s.content.isin(a.contents.split(","))]\n')
    rep('comp.to_csv(Path(a.summary).parent / "comparison_equal_quality.csv", index=False)', 'comp.to_csv(out / "comparison_equal_quality.csv", index=False)')
    p.write_text(s); print("plot_results : option --contents ajoutee")
PY
python3 src/plot_results.py --summary results_all/processed/summary.csv --out results_all/figures_compare \
  --contents longdress_1300,loot_1200,shiva_10,facade_10,arco_10,unicorn_10,house_10

echo "##### 3. contenus supplementaires deja disponibles ?"
ls third_party/mpeg-pcc-tmc2/cfg/sequence | grep -v lossless
find ~ /media/mohammed/DATA \( -iname "soldier_vox10*" -o -iname "redandblack_vox10*" -o -iname "queen_0*" -o -iname "basketball*vox11*" -o -iname "dancer_vox11*" \) 2>/dev/null | head -20
ls configs/gpcc/ctc/octree-raht/lossy-geom-lossy-attrs | grep -E "soldier|redandblack|queen|basketball|dancer"

echo "##### 4. Draco dans le runner"
python3 - <<'PY'
from pathlib import Path
p = Path.home() / "ecopcc-bench/src/runner.py"
s = p.read_text()
if 'codec == "draco"' in s: print("draco : deja applique")
else:
    def rep(old, new):
        global s
        assert s.count(old) == 1, f"bloc introuvable ou ambigu ({s.count(old)}) : {old[:70]!r}"; s = s.replace(old, new)
    rep('    v, cf, th = c["vpcc"], TMC2 / "cfg", S["threads"]', '''    if codec == "draco":
        qp = c["depth"] - 4 + int(rate[1:])
        cl = cfg["codecs"]["draco"].get("cl", 7)
        dec_file = wd / "dec.ply"
        enc = [BUILD / "draco_encoder", "-point_cloud", "-i", src, "-o", bs, "-qp", qp, "-cl", cl, "--skip", "NORMAL"]
        return (enc, [BUILD / "draco_decoder", "-i", bs, "-o", "/dev/shm/ecopcc_draco_dec.ply"],
                [BUILD / "draco_decoder", "-i", bs, "-o", dec_file], bs, dec_file)
    v, cf, th = c["vpcc"], TMC2 / "cfg", S["threads"]''')
    rep('TMC2 / "bin/PccAppDecoder"):', 'TMC2 / "bin/PccAppDecoder", BUILD / "draco_encoder", BUILD / "draco_decoder"):')
    rep('        if codec == "gpcc" and not gpcc_dir(cfg, c, r).exists(): bad.append(f"config G-PCC absente : {gpcc_dir(cfg, c, r)}")',
        '''        gr = r if codec == "gpcc" else cfg["codecs"]["gpcc"]["rates"][0]
        if codec in ("gpcc", "draco") and not gpcc_dir(cfg, c, gr).exists(): bad.append(f"config G-PCC absente : {gpcc_dir(cfg, c, gr)}")
        if codec == "draco" and "depth" not in c: bad.append(f"depth manquante pour {n}")''')
    p.write_text(s); print("draco : applique")
PY
python3 -c "import ast; ast.parse(open('src/runner.py').read()); print('runner.py : syntaxe OK')"
python3 - <<'PY'
import yaml
a = yaml.safe_load(open("configs/experiments_ext10.yaml")); b = yaml.safe_load(open("configs/experiments.yaml"))
contents = {}
for n, c in {**b["contents"], **a["contents"]}.items():
    c = {k: v for k, v in c.items() if k != "vpcc"}
    c["depth"] = 10 if (n in b["contents"] or n.endswith("_10")) else int(n.split("_")[-1])
    contents[n] = c
cfg = {"settings": {**a["settings"], "reps": 5}, "contents": contents,
       "codecs": {"gpcc": a["codecs"]["gpcc"], "draco": {"cl": 7, "rates": ["d0", "d1", "d2", "d3", "d4", "d5"]}},
       "experiments": [{"codec": "draco", "contents": list(contents)}]}
yaml.safe_dump(cfg, open("configs/experiments_draco.yaml", "w"), sort_keys=False)
print("experiments_draco.yaml :", {n: c["depth"] for n, c in contents.items()})
PY
echo "##### 5. test : Longdress 1300, qp = 9 (attendu : 18.28 bpp, D1 65.24, D2 70.08, Y 31.05)"
python3 src/runner.py --config configs/experiments_draco.yaml --only draco:longdress_1300:d3 --reps 1 --results results/smoke4 --idle 3.6
