"""Indoor and outdoor inner-overlap data on one axis (fall time relative to each session's plateau), with a noise comparison.

  fig9d_indoor_outdoor_overlay   left: both sessions overlaid; right: trial-to-trial noise of each chute, by session

Relative fall time = chute mean / median chute mean of its session, so both sessions centre on 1.0.
Inner overlap of a chute = the first number of the sheet's "Overlap range" (inner to outer); a single number counts as both.

Usage: python indoor_outdoor_overlay.py OUTDIR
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
        indoor.append(dict(name=name, inner=inner, series=series, mean=m, se=se, n=n, tr=trials_of(r)))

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
    outdoor.append(dict(name=label, inner=inner, mean=m, se=se, n=n, cuts=cuts, rings=rings, tr=tr, status=r[17].strip().lower() if len(r) > 17 else "",
                        test2=(i in (8, 9, 10))))


IN_PLATEAU = float(np.median([p["mean"] for p in indoor]))  # median chute of each session
OUT_PLATEAU = float(np.median([p["mean"] for p in outdoor]))
for p in indoor:
    p["rel"], p["rse"] = p["mean"] / IN_PLATEAU, p["se"] / IN_PLATEAU
for p in outdoor:
    p["rel"], p["rse"] = p["mean"] / OUT_PLATEAU, p["se"] / OUT_PLATEAU


def rel_sd(p):  # trial-to-trial noise of one chute: sd / mean, in percent (needs 5 trials)
    a = np.array(p["tr"])
    return 100 * a.std(ddof=1) / a.mean() if len(a) >= 5 else None


noise_in = [v for v in (rel_sd(p) for p in indoor) if v is not None]
noise_out = [v for v in (rel_sd(p) for p in outdoor) if v is not None]
pool = lambda L: float(np.sqrt(np.mean(np.square(L))))
spread_out = 100 * float(np.std([p["rel"] for p in outdoor], ddof=1))
typ_se_out = 100 * float(np.median([p["rse"] for p in outdoor]))
typ_se_in = 100 * float(np.median([p["rse"] for p in indoor]))
# expected spread of the chute means from trial noise alone: sqrt(mean se^2)
exp_out = 100 * float(np.sqrt(np.mean([p["rse"] ** 2 for p in outdoor])))
print("trial noise (pooled sd/mean, %%): indoor %.1f (n=%d chutes), outdoor %.1f (n=%d)" % (pool(noise_in), len(noise_in), pool(noise_out), len(noise_out)))
print("median standard error of a chute mean (%%): indoor %.1f, outdoor %.1f" % (typ_se_in, typ_se_out))
print("outdoor chute-to-chute spread %.1f%% against %.1f%% expected from trial noise alone" % (spread_out, exp_out))

fig = plt.figure(figsize=(13.4, 7.4))
fig.text(0.045, 0.953, f"Outdoor drops are {pool(noise_out) / pool(noise_in):.1f} times noisier than indoor drops", fontsize=20, fontweight="bold", va="center")
fig.text(0.045, 0.907, "Fall time relative to the median chute of each session (1.0), against inner overlap. Error bars are ±1 standard error; the two bars top right show their typical size.",
         fontsize=11.5, color=FG2, va="center")
fig.text(0.045, 0.872, f"One trial varies by {pool(noise_in):.1f}% indoors and {pool(noise_out):.1f}% outdoors. Outdoor chute means differ by {spread_out:.0f}%, more than their noise alone ({exp_out:.0f}%), but the other design settings differ too.",
         fontsize=11.5, color=FG2, va="center")


def style(ax):
    ax.grid(color=LINE, lw=0.6); ax.tick_params(labelsize=10)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)


ax = fig.add_axes([0.065, 0.27, 0.58, 0.54])
ax.set_xlim(0, 26); ax.set_ylim(0.7, 1.3)
ax.axhline(1.0, color=FG2, lw=0.9, ls=(0, (4, 3)), zorder=1)
for xb, col, val, txt in ((22.6, ACC, typ_se_in, "indoor"), (24.6, FG2, typ_se_out, "outdoor")):
    ax.errorbar(xb, 1.2, yerr=val / 100, fmt="none", ecolor=col, elinewidth=2.2, capsize=6, capthick=2.2, zorder=6)
    ax.text(xb, 1.2 - val / 100 - 0.015, f"{txt}\n±{val:.1f}%", fontsize=9.6, color=col, fontweight="semibold", ha="center", va="top", linespacing=1.3)
ax.text(23.6, 1.285, "typical ±1 s.e.", fontsize=9.6, color=FG2, fontweight="semibold", ha="center", va="top")
shape = {"4": "s", "5": "^", "6": "^", "8": "o", "10": "D", "12": "D"}
for p in outdoor:
    ax.errorbar(p["inner"], p["rel"], yerr=p["rse"], fmt=shape.get(p["cuts"], "P"), color=FG2, ms=7.5, mfc="white", mec=FG2, mew=1.4, capsize=2.5, lw=0.9, alpha=0.95, zorder=3)
mk = {"sweep": "o", "ov": "s", "uniform": "D"}
for p in indoor:
    ax.errorbar(p["inner"], p["rel"], yerr=p["rse"], fmt=mk[p["series"]], color=ACC, ms=8.5, mfc=ACC, mec="white", mew=1.1, capsize=3.5, lw=1.5, zorder=6)
for p in indoor:
    if p["name"] in ("in10", "OV18", "OV26", "OV12"):
        ax.annotate(p["name"], (p["inner"], p["rel"]), xytext=(10, 0), textcoords="offset points", fontsize=9.6, fontweight="semibold", color=ACC, ha="left", va="center")
for p in outdoor:
    if p["name"] == "0065":
        ax.annotate("0065 (outdoor)", (p["inner"], p["rel"]), xytext=(10, -2), textcoords="offset points", fontsize=9.6, fontweight="semibold", color=FG, ha="left", va="center")
ax.set_xlabel("Inner overlap (degrees)", fontsize=11.5, labelpad=6); ax.set_ylabel("Fall time relative to the session median", fontsize=11.5)
style(ax)
ax.legend(handles=[Line2D([], [], marker="o", color=ACC, mfc=ACC, mec="white", ms=8, ls="", label="indoor, inner sweep"),
                   Line2D([], [], marker="s", color=ACC, mfc=ACC, mec="white", ms=8, ls="", label="indoor, OV chutes"),
                   Line2D([], [], marker="D", color=ACC, mfc=ACC, mec="white", ms=8, ls="", label="indoor, uniform chutes"),
                   Line2D([], [], marker="o", color=FG2, mfc="white", mec=FG2, mew=1.4, ms=8, ls="", label="outdoor, any cut count (shape = cuts per ring)")],
          loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=9.6, frameon=False, columnspacing=1.4)

# ---- right: trial-to-trial noise per chute
ax2 = fig.add_axes([0.72, 0.27, 0.26, 0.54])
rng = np.random.default_rng(3)
for xpos, vals, col, name in ((0, noise_in, ACC, "indoor"), (1, noise_out, FG2, "outdoor")):
    jit = rng.uniform(-0.16, 0.16, len(vals))
    ax2.scatter(xpos + jit, vals, s=46, facecolor=col if name == "indoor" else "white", edgecolor=col if name == "indoor" else FG2, lw=1.4, zorder=4)
    ax2.hlines(pool(vals), xpos - 0.3, xpos + 0.3, color=FG, lw=2.2, zorder=5)
    ax2.text(xpos + 0.33, pool(vals), f"{pool(vals):.1f}%", fontsize=10.5, fontweight="bold", va="center", ha="left")
ax2.set_xlim(-0.6, 1.9); ax2.set_ylim(0, 16)
ax2.set_xticks([0, 1]); ax2.set_xticklabels([f"Indoor\n({len(noise_in)} chutes)", f"Outdoor\n({len(noise_out)} chutes)"], fontsize=10.5)
ax2.set_ylabel("Trial-to-trial noise of one chute (sd / mean, %)", fontsize=10.5)
style(ax2); ax2.grid(axis="x", visible=False)
ax2.set_title("Repeatability", fontsize=12.5, fontweight="bold", loc="left", pad=12)
ax.set_title("Overlay, both sessions on one scale", fontsize=12.5, fontweight="bold", loc="left", pad=12)
fig.text(0.045, 0.06, f"Relative time = chute mean / median chute mean of the session (indoor {IN_PLATEAU:.3f} s over 13 ft, outdoor {OUT_PLATEAU:.3f} s over 4.937 m). Standard errors are sd/√n; indoor chutes with 2 trials use the pooled sd of 0.032 s.\n"
         "Right: each dot is one chute with 5 timed trials; the bar is the pooled value (root mean square). Indoor shows structure against inner overlap (in10, OV18, OV26 stand apart); outdoor chutes also differ in rings,\n"
         "cuts, spacing and radius, so their spread contains real design differences, and with trial noise this large they cannot be tied to inner overlap.",
         fontsize=8.8, color=FG2, va="center", linespacing=1.5)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig9d_indoor_outdoor_overlay.{ext}", dpi=300)
plt.close(fig)
with open(OUT / "fig9d_indoor_outdoor_overlay.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["session", "chute", "inner overlap deg", "trials", "mean fall time s", "relative to plateau", "rel. s.e.", "trial noise sd/mean %"])
    for sess, L in (("indoor 13 ft", indoor), ("outdoor 4.937 m", outdoor)):
        for p in L:
            v = rel_sd(p)
            w.writerow([sess, p["name"], p["inner"], p["n"], f"{p['mean']:.3f}", f"{p['rel']:.3f}", f"{p['rse']:.3f}", "" if v is None else f"{v:.1f}"])
