"""Fall time against the overlap range (outer minus inner overlap), compared with outer overlap alone.

  fig15_overlap_range_vs_time   left: indoor range; middle: indoor outer overlap (same chutes); right: outdoor range

The two sessions are drawn on separate axes because their times are not comparable (different course length and air).
Inner overlap of a chute = the first number of the sheet's "Overlap range" (inner to outer); a single number counts as both.

Usage: python overlap_range_figure.py OUTDIR
Input: data/kirigami_data_geo_testing_*.csv (team sheet, tab "geo testing").
"""

import csv
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT.mkdir(parents=True, exist_ok=True)
SRC = sorted((ROOT / "data").glob("kirigami_data_geo_testing_*.csv"))[-1]

for f in ("Regular", "Medium", "SemiBold", "Bold"):
    font_manager.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{f}.otf")
FG, FG2, LINE, ACC, PUR, RED, GRN = "#1D1D1F", "#5B5B61", "#D2D2D7", "#0066CC", "#4B41B0", "#A82A1E", "#1B7F5C"
plt.rcParams.update({"font.family": "Inter", "text.color": FG, "axes.labelcolor": FG2, "xtick.color": FG2, "ytick.color": FG2,
                     "axes.edgecolor": LINE, "figure.facecolor": "white", "savefig.facecolor": "white"})
POOLED_SD = 0.032

rows = list(csv.reader(open(SRC)))


def trials_of(r):
    out = []
    for c in r[7:12]:
        try:
            out.append(float(c))
        except ValueError:
            pass
    return out


def inner_of(text):
    t = text.replace("°", "").replace("–", "-").strip()
    if not t or t.lower().startswith("up to"):
        return None
    m = re.match(r"^(\d+(?:\.\d+)?)", t)
    return float(m.group(1)) if m else None


def outer_of(text, inner):
    """Second number of the sheet's overlap range; a single number means inner = outer."""
    t = text.replace("°", "").replace("–", "-").strip()
    nums = re.findall(r"\d+(?:\.\d+)?", t)
    return float(nums[1]) if len(nums) >= 2 else inner


def stats(tr):
    a = np.array(tr)
    sd = a.std(ddof=1) if len(a) >= 5 else POOLED_SD
    return a.mean(), sd / np.sqrt(len(a)), len(a)


# ---- indoor: sheet rows by label -> (name, inner overlap, series)
INDOOR = {"in 10": ("in10", 1.0, "sweep"), "in 25": ("in25", 2.5, "sweep"), "in 40": ("in40", 4.0, "sweep"), "in 78": ("in78", 7.8, "sweep"),
          "ov12": ("OV12", 2.0, "ov"), "ov18": ("OV18", 3.0, "ov"), "ov26": ("OV26", 4.33, "ov"), "control(7.8)": ("control", 7.8, "uniform"),
          "uni 09": ("uni09", 9.0, "uniform"), "uni 10": ("uni10", 10.0, "uniform"), "uni 11": ("uni11", 11.0, "uniform"),
          "uni 12": ("uni12", 12.0, "uniform"), "uni 13": ("uni13", 13.0, "uniform")}
OUTER_IN = {"in10": 7.8, "in25": 7.8, "in40": 7.8, "in78": 7.8, "OV12": 12.0, "OV18": 18.0, "OV26": 26.0, "control": 7.8,
            "uni09": 9.0, "uni10": 10.0, "uni11": 11.0, "uni12": 12.0, "uni13": 13.0}
indoor = []
for r in rows:
    key = (r[0] if r else "").strip().strip('"').lower()
    if key in INDOOR and len(trials_of(r)) >= 2:
        name, inner, series = INDOOR[key]
        m, se, n = stats(trials_of(r))
        indoor.append(dict(name=name, inner=inner, outer=OUTER_IN[name], series=series, mean=m, se=se, n=n))

# ---- outdoor: every sheet row above the indoor block with an overlap range and >= 3 timed trials
outdoor, skipped = [], []
CFD_ROWS = {"Inner R: 0.69\" 4/28": ("0057", 1.3, "4", "28"), "Inner R: 1.11\" 4/28": ("0065", 6.1, "4", "28"), "Inner R: 0.74\" 5/29": ("0049", 1.9, "5", "29")}  # sheet rows 38-40, overlaps from rows 34-36
stop = next(i for i, r in enumerate(rows) if r and "indoor tests of ring overlap" in r[0])
for i, r in enumerate(rows[1:stop], 1):
    name = r[0].strip()
    tr = trials_of(r)
    if len(tr) < 3 or name.startswith("Large Chute"):
        continue
    cuts, rings = r[2].strip(), r[3].strip()
    if name in CFD_ROWS:
        label, inner, cuts, rings = CFD_ROWS[name]
        outer = {"0057": 7.8, "0065": 36.6, "0049": 11.5}[label]
    else:
        inner = inner_of(r[5])
        outer = outer_of(r[5], inner) if inner is not None else None
        label = re.sub(r"^\[|\]\(.*$", "", name)[:22]
        if inner is None:
            skipped.append(name)
            continue
    m, se, n = stats(tr)
    outdoor.append(dict(name=label, inner=inner, outer=outer, mean=m, se=se, n=n, cuts=cuts, rings=rings, status=r[17].strip().lower() if len(r) > 17 else "",
                        test2=(i in (8, 9, 10))))



# ---------------------------------------------------------------- statistics
def rk(x):
    x = np.asarray(x, float); o = np.argsort(x); r = np.empty(len(x)); sx = x[o]; i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        r[o[i:j + 1]] = (i + j) / 2; i = j + 1
    return r


def spearman(a, b):
    return float(np.corrcoef(rk(a), rk(b))[0, 1])


def wfit(x, y, se):
    x, y = np.asarray(x, float), np.asarray(y, float)
    w = 1 / np.asarray(se) ** 2
    A = np.vstack([np.ones_like(x), x]).T
    beta = np.linalg.solve(A.T @ (w[:, None] * A), A.T @ (w * y))
    return beta, float((w * (y - A @ beta) ** 2).sum())


for p in indoor + outdoor:
    p["range"] = p["outer"] - p["inner"]
core = [p for p in indoor if p["name"] in ("in25", "in40", "in78", "OV12", "OV18", "OV26")]      # the six chutes of REVIEW section 22
allin = [p for p in indoor if p["name"] != "in10"]                                              # plus control and uniform chutes
res = {}
for lab, grp in (("six chutes", core), ("all indoor except in10", allin)):
    xs_out = [p["outer"] for p in grp]; xs_rng = [p["range"] for p in grp]; ys = [p["mean"] for p in grp]; ses = [p["se"] for p in grp]
    (bo, co), (br, cr) = wfit(xs_out, ys, ses), wfit(xs_rng, ys, ses)
    res[lab] = (bo, co, br, cr, len(grp))
    print(f"{lab}: outer slope {bo[1]:+.4f} s/deg chi2 {co:.1f} | range slope {br[1]:+.4f} s/deg chi2 {cr:.1f}  ({len(grp) - 2} dof)")
t_out = [p["mean"] for p in outdoor]
rho_rng = spearman([p["range"] for p in outdoor], t_out); rho_out = spearman([p["outer"] for p in outdoor], t_out)
print(f"outdoor ({len(outdoor)} chutes): rho range {rho_rng:+.2f}, rho outer {rho_out:+.2f}")

# ---------------------------------------------------------------- figure
bo6, co6, br6, cr6, n6 = res["six chutes"]
boA, coA, brA, crA, nA = res["all indoor except in10"]
fig = plt.figure(figsize=(13.4, 7.6))
fig.text(0.045, 0.955, "Overlap range explains drop time worse than outer overlap alone", fontsize=20, fontweight="bold", va="center")
fig.text(0.045, 0.908, "Indoor fall time against outer minus inner overlap (left), and against outer overlap for the same chutes (middle). Right: every outdoor chute with a listed range.",
         fontsize=11.5, color=FG2, va="center")
fig.text(0.045, 0.872, f"Line-fit error (chi²) on the six sweep chutes: {co6:.1f} for outer overlap, {cr6:.1f} for range. With the control and uniform chutes added: {coA:.0f} against {crA:.0f}.",
         fontsize=11.5, color=FG2, va="center")


def style(ax):
    ax.grid(color=LINE, lw=0.6); ax.tick_params(labelsize=10)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)


MK = {"sweep": ("o", ACC, ACC), "ov": ("s", ACC, ACC), "uniform": ("D", PUR, "white")}
LAB_A = {"in10": (10, -2, "left"), "in25": (10, 10, "left"), "in40": (0, 14, "center"), "OV12": (10, 8, "left"), "OV18": (10, 8, "left"), "OV26": (10, 8, "left")}
LAB_B = {"in10": (10, -2, "left"), "in78": (-12, 14, "right"), "OV12": (12, -14, "left"), "OV18": (10, 8, "left"), "OV26": (10, 8, "left")}


def indoor_panel(ax, key, xlabel, xlim, line_beta, line_x, title):
    for p in indoor:
        m, ec, fc = MK[p["series"]]
        ax.errorbar(p[key], p["mean"], yerr=p["se"], fmt=m, color=ec, ms=8.5, mfc=fc, mec=ec, mew=1.6, capsize=3.2, lw=1.2, zorder=5)
    xx = np.linspace(*line_x, 50)
    ax.plot(xx, line_beta[0] + line_beta[1] * xx, color=FG2, lw=1.3, ls=(0, (5, 3)), zorder=2)
    ax.set_xlim(*xlim); ax.set_ylim(0.84, 1.26)
    ax.set_xlabel(xlabel, fontsize=11, labelpad=6)
    style(ax)
    ax.set_title(title, fontsize=12.5, fontweight="bold", loc="left", pad=10)


axA = fig.add_axes([0.06, 0.27, 0.27, 0.52]); axB = fig.add_axes([0.38, 0.27, 0.27, 0.52]); axC = fig.add_axes([0.72, 0.27, 0.26, 0.52])
indoor_panel(axA, "range", "Overlap range, outer minus inner (degrees)", (-1.5, 24), brA, (0, 22), "Indoor: against the range")
indoor_panel(axB, "outer", "Outer overlap (degrees)", (5, 28), boA, (7.8, 26), "Indoor: against outer overlap")
axA.set_ylabel("Mean fall time over 13 ft (s)", fontsize=11)
for ax, key, labs in ((axA, "range", LAB_A), (axB, "outer", LAB_B)):
    for p in indoor:
        if p["name"] in labs:
            dx, dy, ha = labs[p["name"]]
            ax.annotate(p["name"], (p[key], p["mean"]), xytext=(dx, dy), textcoords="offset points", fontsize=9, fontweight="semibold", color=ACC, ha=ha, va="center")
axA.annotate("in78, control and\nuni09 to uni13\n(all range 0)", (0, 1.10), xytext=(1.2, 0.985), textcoords="data", fontsize=9, fontweight="semibold", color=PUR,
             ha="left", va="center", linespacing=1.3, arrowprops=dict(arrowstyle="-", color=PUR, lw=0.9, shrinkA=2, shrinkB=6))
axB.annotate("uni09 to uni13", (11, 1.10), xytext=(11.2, 1.04), textcoords="data", fontsize=9, fontweight="semibold", color=PUR, ha="left", va="center",
             arrowprops=dict(arrowstyle="-", color=PUR, lw=0.9, shrinkA=2, shrinkB=6))
axB.annotate("control", (7.8, 1.177), xytext=(-12, -14), textcoords="offset points", fontsize=9, fontweight="semibold", color=PUR, ha="right", va="center")
axA.text(0.97, 0.96, f"chi² {crA:.0f}", transform=axA.transAxes, fontsize=10.5, fontweight="bold", ha="right", va="top")
axB.text(0.97, 0.96, f"chi² {coA:.0f}", transform=axB.transAxes, fontsize=10.5, fontweight="bold", ha="right", va="top")
# outdoor
shape = {"4": "s", "5": "^", "6": "^", "8": "o", "10": "D", "12": "D"}
for p in outdoor:
    axC.errorbar(p["range"], p["mean"], yerr=p["se"], fmt=shape.get(p["cuts"], "P"), color=FG2, ms=7.5, mfc="white", mec=FG2, mew=1.4, capsize=2.5, lw=0.9, alpha=0.95, zorder=4)
    if p["name"] in ("0057", "0049", "0065"):
        axC.annotate(p["name"], (p["range"], p["mean"]), xytext=(-9, 8) if p["name"] != "0049" else (10, 6), textcoords="offset points", fontsize=9.2, fontweight="semibold", color=FG, ha="right" if p["name"] != "0049" else "left", va="center")
axC.set_xlim(-1.5, 33); axC.set_ylim(0.9, 1.5)
axC.set_xlabel("Overlap range, outer minus inner (degrees)", fontsize=11, labelpad=6)
axC.set_ylabel("Mean fall time over 4.937 m (s)", fontsize=11)
style(axC)
axC.set_title(f"Outdoor: {len(outdoor)} chutes, against the range", fontsize=12.5, fontweight="bold", loc="left", pad=10)
axC.text(0.97, 0.96, f"ρ range {rho_rng:+.2f}\nρ outer {rho_out:+.2f}", transform=axC.transAxes, fontsize=10.5, fontweight="bold", ha="right", va="top", linespacing=1.4)
fig.legend(handles=[Line2D([], [], marker="o", color=ACC, mfc=ACC, mec=ACC, ms=8, ls="", label="inner sweep (outer 7.8°)"),
                    Line2D([], [], marker="s", color=ACC, mfc=ACC, mec=ACC, ms=8, ls="", label="OV chutes"),
                    Line2D([], [], marker="D", color=PUR, mfc="white", mec=PUR, mew=1.6, ms=8, ls="", label="uniform chutes (range 0)"),
                    Line2D([], [], color=FG2, lw=1.3, ls=(0, (5, 3)), label="weighted line fit"),
                    Line2D([], [], marker="o", color=FG2, mfc="white", mec=FG2, mew=1.3, ms=8, ls="", label="outdoor chute (shape = cuts per ring)")],
           loc="lower left", bbox_to_anchor=(0.05, 0.095), ncol=5, fontsize=9.4, frameon=False, columnspacing=1.2)
fig.text(0.045, 0.045, "chi² = sum of ((mean − fit) / standard error)² for a weighted straight-line fit; lower is a better fit. Indoor fits exclude in10 (it did not open). ρ is the rank correlation of outdoor fall time with each variable.\n"
         "Overlap range = outer overlap − inner overlap; a single listed value counts as range 0. Uniform chutes all have range 0 but fall from 1.17 to 1.11 s as outer overlap rises, so range alone cannot predict time.",
         fontsize=8.8, color=FG2, va="center", linespacing=1.5)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig15_overlap_range_vs_time.{ext}", dpi=300)
plt.close(fig)
with open(OUT / "fig15_overlap_range_vs_time.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["session", "chute", "inner overlap deg", "outer overlap deg", "range deg", "trials", "mean fall time s", "1 s.e. s"])
    for sess, L in (("indoor 13 ft", indoor), ("outdoor 4.937 m", outdoor)):
        for p in L:
            w.writerow([sess, p["name"], p["inner"], p["outer"], f"{p['range']:.2f}", p["n"], f"{p['mean']:.3f}", f"{p['se']:.3f}"])
