"""Which tested chutes (team sheet 'Kirigami Data', tab 'geo testing') have been modelled in CFD, and how big are the gaps.

Usage: python test_data_vs_cfd.py OUTDIR
Inputs: data/kirigami_data_geo_testing_*.csv (export of the 'geo testing' tab), data/sheet_runs_snapshot_*.csv (run log),
        review/simscale_names.json (geometry names in the SimScale project, optional)
"""
import csv, json, re, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "."); OUT.mkdir(parents=True, exist_ok=True)
geo = sorted((ROOT / "data").glob("kirigami_data_geo_testing_*.csv"))[-1]
runs_f = sorted((ROOT / "data").glob("sheet_runs_snapshot_*.csv"))[-1]
rows = list(csv.reader(open(geo, newline="", encoding="utf-8-sig")))
runs = [r for r in csv.DictReader(open(runs_f)) if r["design_id"]]
RHO, G, MASS, AREA = 1.196, 9.81, 0.0238, 73.2 * 0.0254 ** 2   # kg/m^3, m/s^2, payload kg, projected area m^2 (CFD)

def num(x):
    try: return float(x)
    except Exception: return None

# --- CFD designs from the run log
cfd = {}
for r in runs:
    d = cfd.setdefault(r["design_id"], dict(rings=None, cuts=None, exp=None, lo=None, hi=None, cd=None, outcomes=set()))
    if r["NUM_RINGS"]:  # the latest row that carries parameters wins (the first rows of early designs are placeholders)
        d.update(rings=num(r["NUM_RINGS"]), cuts=num(r["CUTS_PER_RING"]), exp=num(r["RING_SPACING_EXPONENT"]),
                 lo=num(r["INNER_RING_OVERLAP_DEGREES"]), hi=num(r["RING_OVERLAP_DEGREES"]))
    d["outcomes"].add(r["outcome"])
    if r["outcome"] == "valid" and r["Cd"]: d.setdefault("cds", []).append(float(r["Cd"]))
for d in cfd.values(): d["cd"] = d.get("cds", [None])[0]

def overlap(s):
    v = [float(x) for x in re.findall(r"\d+\.?\d*", s.replace("–", "-"))]
    if not v: return None, None
    return (min(v), max(v)) if len(v) >= 2 else (v[0], v[0])

SECTIONS = {8, 12, 18, 23, 32, 38, 42, 51, 58}
SESSION = lambda i: "indoor (13 ft)" if 43 <= i <= 57 else ("indoor nylon" if i == 59 else "outdoor (4.937 m)")
DIST = {"outdoor (4.937 m)": 4.937, "indoor (13 ft)": 3.962}
# rows 35-37 describe the three chutes that rows 39-41 timed
DESC = {39: ("0057", 4, 28, 1.19, 1.3, 7.8), 40: ("0065", 4, 28, 1.12, 6.1, 36.6), 41: ("0049", 5, 29, 1.3, 1.9, 11.5)}
out = []
for i, r in enumerate(rows, 1):
    if i < 2 or i in SECTIONS or i in (35, 36, 37, 50, 60, 61, 62, 63, 64, 65): continue
    name = r[0].strip()
    t = [num(r[c]) for c in range(7, 12)]; t = [x for x in t if x is not None]
    if not name or not t: continue
    if name.startswith("Large Chute"): continue          # last year's 200 g chute, not one of ours
    name = re.sub(r"^\[(.*?)\]\(.*\)$", r"\1", name).strip()
    cuts, rings, ex, (lo, hi) = num(r[2]), num(r[3]), num(r[4]), overlap(r[5])
    if i in DESC:
        _, cuts, rings, ex, lo, hi = DESC[i]; name = f"design_{DESC[i][0]} ({name})"
    ses = SESSION(i); tm = float(np.mean(t)); sd = float(np.std(t, ddof=1)) if len(t) > 1 else None
    dist = DIST.get(ses)
    cd = 2 * MASS * G * tm ** 2 / (RHO * dist ** 2 * AREA) if dist else None
    # match to CFD designs by rings, cuts, spacing exponent and overlap range
    match = []
    if rings is not None:
        for d, c in cfd.items():
            if c["rings"] is None or abs(c["rings"] - rings) > 0.5: continue
            if cuts is not None and c["cuts"] is not None and abs(c["cuts"] - cuts) > 0.5: continue
            if ex is not None and c["exp"] is not None and abs(c["exp"] - ex) > 0.03: continue
            if lo is not None and c["lo"] is not None and (abs(c["lo"] - lo) > 0.6 or abs(c["hi"] - hi) > 0.6): continue
            match.append(d)
    valid = [d for d in match if cfd[d]["cd"] is not None]
    out.append(dict(sheet_row=i, session=ses, chute=name, cuts=cuts, rings=rings, spacing=ex, overlap=r[5].strip() if i not in DESC else f"{lo}-{hi}",
                    n=len(t), mean=tm, sd=sd, cd_drop=cd, cfd_designs=",".join(match), cfd_cd=("; ".join(f"{cfd[d]['cd']:.4f}" for d in valid) if valid else ""),
                    modelled="yes" if valid else "no"))
# chutes whose canopy geometry was imported to SimScale (never simulated): overlap sweeps and uniform chutes
IMPORTED = {"in 25": "batch_20261116_234649_04", "in 40": "batch_20261116_234649_05", "in 78": "batch_20261116_234649_06", "OV12": "batch_20261116_234649_01",
            "OV18": "batch_20261116_234649_02", "OV26": "batch_20261116_234649_03", "uni 09": "batch_20261210_165413_01", "uni 10": "batch_20261210_165413_02",
            "uni 11": "batch_20261210_165413_03", "uni 12": "batch_20261210_165413_04", "Control(7.8)": "batch_20261116_234649_06 (same as in 78)"}
for o in out:
    k = o["chute"].replace('"', "").strip()
    o["simscale_note"] = ("geometry imported, no simulation: " + IMPORTED[k]) if k in IMPORTED and o["modelled"] == "no" else ("simulated" if o["modelled"] == "yes" else "no geometry or simulation")
with open(OUT / "test_data_vs_cfd.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["sheet row", "session", "chute", "cuts", "rings", "spacing exponent", "overlap (deg)", "trials", "mean fall time (s)", "std (s)",
                "Cd equivalent (drop)", "modelled in CFD?", "CFD design(s)", "CFD Cd", "SimScale"])
    for o in out:
        w.writerow([o["sheet_row"], o["session"], o["chute"], o["cuts"], o["rings"], o["spacing"], o["overlap"], o["n"], f"{o['mean']:.3f}",
                    "" if o["sd"] is None else f"{o['sd']:.3f}", "" if o["cd_drop"] is None else f"{o['cd_drop']:.2f}", o["modelled"], o["cfd_designs"], o["cfd_cd"], o["simscale_note"]])
json.dump(out, open(OUT / "test_data_vs_cfd.json", "w"))
from collections import Counter
print(Counter((o["session"], o["modelled"]) for o in out))
for o in out:
    if o["modelled"] == "yes": print("MODELLED:", o["session"], o["chute"], "->", o["cfd_designs"], o["cfd_cd"], "drop", round(o["mean"], 3))
print(len(out), "tested chutes with drop times")

# ------------------------------------------------------------------ figure 8: coverage of the test data by CFD
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
for f in ("Regular", "Medium", "SemiBold", "Bold"):
    font_manager.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{f}.otf")
FG, FG2, LINE, ACC, ORG = "#1D1D1F", "#5B5B61", "#D2D2D7", "#0066CC", "#B26A00"
plt.rcParams.update({"font.family": "Inter", "text.color": FG, "axes.labelcolor": FG2, "xtick.color": FG2, "ytick.color": FG2, "axes.edgecolor": LINE,
                     "figure.facecolor": "white", "savefig.facecolor": "white"})
def short(o):
    n = o["chute"].replace('"', "").strip()
    n = re.sub(r"^design_(\d{4}) \(.*\)$", r"design \1", n)
    n = n.replace("kirigami_test5_", "test5 ").replace("r30_open_s115_ol14to16", "r30 open s1.15 ol14-16 (= 0002)")
    return n[:34]
groups = [("Outdoor (4.937 m)", [o for o in out if o["session"].startswith("outdoor")]),
          ("Indoor (13 ft)", [o for o in out if o["session"].startswith("indoor (")])]
fig, axs = plt.subplots(1, 2, figsize=(13.5, 9.4), gridspec_kw={"width_ratios": [1.9, 1]})
fig.subplots_adjust(left=0.185, right=0.975, top=0.80, bottom=0.12, wspace=0.52)
titles = []
for ax, (title, g) in zip(axs, groups):
    g = sorted(g, key=lambda o: o["mean"])
    y = np.arange(len(g))
    for yi, o in zip(y, g):
        se = (o["sd"] / np.sqrt(o["n"])) if o["sd"] else 0
        st = "model" if o["modelled"] == "yes" else ("imp" if o["simscale_note"].startswith("geometry imported") else "none")
        kw = {"model": dict(marker="D", ms=9, mfc=ACC, mec="white", color=ACC), "imp": dict(marker="^", ms=9, mfc="white", mec=ORG, mew=1.8, color=ORG),
              "none": dict(marker="o", ms=8, mfc="white", mec="#8E8E93", mew=1.6, color="#8E8E93")}[st]
        ax.errorbar(o["mean"], yi, xerr=se, fmt=kw.pop("marker"), capsize=2.5, lw=1.2, **kw)
        ax.text(-0.02, yi, short(o), transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=9.3, color=FG if st == "model" else FG2,
                fontweight="semibold" if st == "model" else "regular")
    ax.set_yticks([]); ax.set_ylim(-1, len(g)); ax.grid(axis="x", color=LINE, lw=0.6)
    lo, hi = min(o["mean"] for o in g), max(o["mean"] for o in g)
    ax.set_xlim(lo - 0.06, hi + 0.06); ax.tick_params(labelsize=9.5)
    nm = sum(o["modelled"] == "yes" for o in g)
    titles.append(f"{title}: {nm} of {len(g)} modelled")
    ax.set_xlabel("mean fall time (s), one standard error", fontsize=10)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
for ax, tt, dx in zip(axs, titles, (0.165, 0.095)):
    pos = ax.get_position()
    fig.text(pos.x0 - dx, 0.832, tt, fontsize=12, fontweight="bold", va="center")
fig.text(0.04, 0.955, "Only 4 of the 44 chutes we dropped have a CFD result", fontsize=20, fontweight="bold", va="center")
fig.text(0.04, 0.915, "Every chute in the team's test sheet with drop times, against the SimScale project. None of the indoor tests has been simulated.",
         fontsize=11, color=FG2, va="center")
fig.legend(handles=[Line2D([], [], marker="D", color=ACC, mfc=ACC, mec="white", ms=8, ls="", label="simulated (Cd available)"),
                    Line2D([], [], marker="^", color=ORG, mfc="white", mec=ORG, mew=1.6, ms=8, ls="", label="canopy imported into SimScale, never simulated"),
                    Line2D([], [], marker="o", color="#8E8E93", mfc="white", mec="#8E8E93", mew=1.6, ms=7, ls="", label="no geometry, no simulation")],
           loc="upper left", bbox_to_anchor=(0.04, 0.89), ncol=3, fontsize=10, frameon=False)
fig.text(0.04, 0.04, "Match rule: same rings, cuts, ring-spacing exponent and inner/outer overlap (within 0.6°) as a design in the run log. Fall times from the sheet 'Kirigami Data',\n"
         "tab 'geo testing'. 'r30 open' is the baseline chute (0002 and 0013 were simulated with its parameters). The indoor in10 (1.0°) and uni13 have no geometry.",
         fontsize=8.8, color=FG2, va="center", linespacing=1.5)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig8_test_data_vs_cfd_coverage.{ext}", dpi=300)
