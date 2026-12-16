"""Fall time against inner overlap using every chute in the team sheet that has a timed drop and an inner overlap.

  fig9c_inner_overlap_all_data   left: indoor sessions (13 ft, controlled sweeps); right: all outdoor chutes (4.937 m)

The two sessions are drawn on separate axes because their times are not comparable (different course length and air).
Inner overlap of a chute = the first number of the sheet's "Overlap range" (inner to outer); a single number counts as both.

Usage: python inner_overlap_all_data.py OUTDIR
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


def stats(tr):
    a = np.array(tr)
    sd = a.std(ddof=1) if len(a) >= 5 else POOLED_SD
    return a.mean(), sd / np.sqrt(len(a)), len(a)


# ---- indoor: sheet rows by label -> (name, inner overlap, series)
INDOOR = {"in 10": ("in10", 1.0, "sweep"), "in 25": ("in25", 2.5, "sweep"), "in 40": ("in40", 4.0, "sweep"), "in 78": ("in78", 7.8, "sweep"),
          "ov12": ("OV12", 2.0, "ov"), "ov18": ("OV18", 3.0, "ov"), "ov26": ("OV26", 4.33, "ov"), "control(7.8)": ("control", 7.8, "uniform"),
          "uni 09": ("uni09", 9.0, "uniform"), "uni 10": ("uni10", 10.0, "uniform"), "uni 11": ("uni11", 11.0, "uniform"),
          "uni 12": ("uni12", 12.0, "uniform"), "uni 13": ("uni13", 13.0, "uniform")}
indoor = []
for r in rows:
    key = (r[0] if r else "").strip().strip('"').lower()
    if key in INDOOR and len(trials_of(r)) >= 2:
        name, inner, series = INDOOR[key]
        m, se, n = stats(trials_of(r))
        indoor.append(dict(name=name, inner=inner, series=series, mean=m, se=se, n=n))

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
    else:
        inner = inner_of(r[5])
        label = re.sub(r"^\[|\]\(.*$", "", name)[:22]
        if inner is None:
            skipped.append(name)
            continue
    m, se, n = stats(tr)
    outdoor.append(dict(name=label, inner=inner, mean=m, se=se, n=n, cuts=cuts, rings=rings, status=r[17].strip().lower() if len(r) > 17 else "",
                        test2=(i in (8, 9, 10))))

fig = plt.figure(figsize=(13.4, 7.4))
fig.text(0.045, 0.953, "Inner overlap against fall time, every chute we have", fontsize=20, fontweight="bold", va="center")
fig.text(0.045, 0.907, f"Left: {len(indoor)} chutes from the controlled indoor sweeps. Right: {len(outdoor)} outdoor chutes whose other settings differ too. "
         "Each session has its own axis.", fontsize=11.5, color=FG2, va="center")
fig.text(0.045, 0.872, "Indoors, inner overlap near 1° stays shut and 2.5° opens, but inner overlap alone does not set the time. Outdoors there is no clear trend.",
         fontsize=11.5, color=FG2, va="center")


def style(ax):
    ax.grid(color=LINE, lw=0.6); ax.tick_params(labelsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ---- left: indoor
ax = fig.add_axes([0.065, 0.3, 0.42, 0.49])
mk = {"sweep": ("o", ACC, ACC), "ov": ("s", ACC, ACC), "uniform": ("D", PUR, "white")}
for p in indoor:
    m, ec, fc = mk[p["series"]]
    ax.errorbar(p["inner"], p["mean"], yerr=p["se"], fmt=m, color=ec, ms=9, mfc=fc, mec=ec, mew=1.6, capsize=3.5, lw=1.3, zorder=5)
lab = {"in10": (10, 0, "left"), "in25": (10, -12, "left"), "in40": (-10, 14, "right"), "in78": (-10, 14, "right"), "OV12": (10, -12, "left"),
       "OV18": (10, 0, "left"), "OV26": (10, 0, "left"), "control": (0, -28, "center"), "uni09": (11, 2, "left"), "uni10": (11, 0, "left"),
       "uni11": (-11, -2, "right"), "uni12": (0, -26, "center"), "uni13": (11, 0, "left")}
for p in indoor:
    dx, dy, ha = lab[p["name"]]
    ax.annotate(p["name"], (p["inner"], p["mean"]), xytext=(dx, dy), textcoords="offset points", fontsize=9.6, fontweight="semibold",
                color=PUR if p["series"] == "uniform" else ACC, ha=ha, va="center")
ax.set_xlim(0, 14); ax.set_ylim(0.84, 1.24)
ax.set_xlabel("Inner overlap (degrees)", fontsize=11.5, labelpad=6); ax.set_ylabel("Mean fall time over 13 ft (s)", fontsize=11.5)
style(ax)
ax.set_title("Indoor sessions (13 ft)", fontsize=12.5, fontweight="bold", loc="left", pad=12)
ax.legend(handles=[Line2D([], [], marker="o", color=ACC, mfc=ACC, mec=ACC, ms=8, ls="", label="inner sweep"),
                   Line2D([], [], marker="s", color=ACC, mfc=ACC, mec=ACC, ms=8, ls="", label="OV chutes"),
                   Line2D([], [], marker="D", color=PUR, mfc="white", mec=PUR, mew=1.6, ms=8, ls="", label="uniform chutes")],
          loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, fontsize=9.6, frameon=False, columnspacing=1.2)

# ---- right: outdoor
ax2 = fig.add_axes([0.56, 0.3, 0.42, 0.49])
shape = {"4": "s", "5": "^", "6": "^", "8": "o", "10": "D", "12": "D"}
for p in outdoor:
    m = shape.get(p["cuts"], "P")
    nof = "did not open" in p["status"]
    ax2.errorbar(p["inner"], p["mean"], yerr=p["se"], fmt=m, color=RED if nof else ACC, ms=8, mfc="white", mec=RED if nof else ACC, mew=1.6,
                 capsize=3, lw=1.0, alpha=0.95, zorder=4)
for p in outdoor:
    if p["name"] in ("0057", "0049", "0065"):
        dxy = {"0057": (-10, 8, "right"), "0049": (11, -8, "left"), "0065": (10, 4, "left")}[p["name"]]
        ax2.annotate(p["name"], (p["inner"], p["mean"]), xytext=dxy[:2], textcoords="offset points", fontsize=9.8, fontweight="semibold", color=FG, ha=dxy[2], va="center")
    if "did not open" in p["status"]:
        ax2.annotate("inner spaced: did not open\n(14 rings, 8° overlap)", (p["inner"], p["mean"]), xytext=(9.5, 0.93), textcoords="data", fontsize=9.6,
                     fontweight="semibold", color=RED, ha="left", va="center", linespacing=1.3, arrowprops=dict(arrowstyle="-", color=RED, lw=0.9, shrinkA=2, shrinkB=5))
ax2.set_xlim(0, 26); ax2.set_ylim(0.9, 1.5)
ax2.set_xlabel("Inner overlap (degrees)", fontsize=11.5, labelpad=6); ax2.set_ylabel("Mean fall time over 4.937 m (s)", fontsize=11.5)
style(ax2)
ax2.set_title("Outdoor sessions (4.937 m)", fontsize=12.5, fontweight="bold", loc="left", pad=12)
ax2.legend(handles=[Line2D([], [], marker="s", color=ACC, mfc="white", mec=ACC, mew=1.6, ms=8, ls="", label="4 cuts per ring"),
                    Line2D([], [], marker="^", color=ACC, mfc="white", mec=ACC, mew=1.6, ms=8, ls="", label="5 or 6 cuts"),
                    Line2D([], [], marker="o", color=ACC, mfc="white", mec=ACC, mew=1.6, ms=8, ls="", label="8 cuts"),
                    Line2D([], [], marker="D", color=ACC, mfc="white", mec=ACC, mew=1.6, ms=8, ls="", label="10 or 12 cuts"),
                    Line2D([], [], marker="P", color=ACC, mfc="white", mec=ACC, mew=1.6, ms=8, ls="", label="cut count not listed")],
           loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, fontsize=9.6, frameon=False, columnspacing=1.2)
fig.text(0.045, 0.05, "Indoor: team 'geo testing' tab, indoor sessions; OV inner overlaps are outer/6 (2.0°, 3.0°, 4.33°). Indoor chutes with 2 trials use the pooled sd of 0.032 s.\n"
         "Outdoor: every earlier chute with 3 or more timed trials and an inner overlap (the first number of the sheet's overlap range). They differ in rings, cuts, spacing and radius too,\n"
         "so the scatter is not a controlled test. 0057, 0049 and 0065 are the CFD-matched chutes. Markers are chute means with ±1 standard error.",
         fontsize=8.8, color=FG2, va="center", linespacing=1.5)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig9c_inner_overlap_all_data.{ext}", dpi=300)
plt.close(fig)

with open(OUT / "fig9c_inner_overlap_all_data.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["session", "chute", "inner overlap deg", "trials", "mean fall time s", "1 s.e. s", "cuts per ring", "rings"])
    for p in indoor:
        w.writerow(["indoor 13 ft", p["name"], p["inner"], p["n"], f"{p['mean']:.3f}", f"{p['se']:.3f}", "", ""])
    for p in outdoor:
        w.writerow(["outdoor 4.937 m", p["name"], p["inner"], p["n"], f"{p['mean']:.3f}", f"{p['se']:.3f}", p["cuts"], p["rings"]])
print("indoor", len(indoor), "outdoor", len(outdoor), "skipped (no usable inner overlap):", skipped)
for p in outdoor:
    print(p["name"], p["inner"], p["cuts"], p["rings"], round(p["mean"], 3), p["status"])
