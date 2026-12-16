"""Two indoor overlap-sweep charts, redrawn from the team whiteboard with the sheet data.

  fig9a_inner_overlap_sweep   fall time against the overlap of the innermost ring (outer overlap 7.8 deg)
  fig9b_outer_overlap_sweep   fall time against the outer overlap (inner = outer / 6 for the OV chutes)

Usage: python overlap_sweep_figures.py OUTDIR [sweep_only]
With sweep_only the later uniform-overlap session (uni09 to uni13) is left off and the figures say so.
Inputs: data/kirigami_data_geo_testing_*.csv (team sheet, tab "geo testing"), indoor session, 13 ft timed segment.
Inner/outer overlaps per chute follow REVIEW.md section 20 table (range written inner-outer).
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT.mkdir(parents=True, exist_ok=True)
SWEEP_ONLY = len(sys.argv) > 2 and sys.argv[2] == "sweep_only"
SUF = "_only" if SWEEP_ONLY else ""
SRC = sorted((ROOT / "data").glob("kirigami_data_geo_testing_*.csv"))[-1]

for f in ("Regular", "Medium", "SemiBold", "Bold"):
    font_manager.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{f}.otf")
FG, FG2, LINE, ACC, PUR, RED = "#1D1D1F", "#5B5B61", "#D2D2D7", "#0066CC", "#4B41B0", "#A82A1E"
plt.rcParams.update({"font.family": "Inter", "text.color": FG, "axes.labelcolor": FG2, "xtick.color": FG2, "ytick.color": FG2,
                     "axes.edgecolor": LINE, "figure.facecolor": "white", "savefig.facecolor": "white"})
POOLED_SD = 0.032  # pooled per-trial sd of the indoor sessions (s); used when a chute has fewer than 5 trials

# sheet label -> (short name, inner overlap deg, outer overlap deg, series)
CHUTES = {
    "in 10": ("in10", 1.0, 7.8, "inner"), "in 25": ("in25", 2.5, 7.8, "inner"), "in 40": ("in40", 4.0, 7.8, "inner"),
    "in 78": ("in78", 7.8, 7.8, "inner"),
    "ov12": ("OV12", 2.0, 12.0, "outer"), "ov18": ("OV18", 3.0, 18.0, "outer"), "ov26": ("OV26", 4.33, 26.0, "outer"),
    "uni 09": ("uni09", 9.0, 9.0, "uniform"), "uni 10": ("uni10", 10.0, 10.0, "uniform"), "uni 11": ("uni11", 11.0, 11.0, "uniform"),
    "uni 12": ("uni12", 12.0, 12.0, "uniform"), "uni 13": ("uni13", 13.0, 13.0, "uniform"),
}
trials = {}
for row in csv.reader(open(SRC)):
    if not row or not row[0]:
        continue
    key = row[0].strip().strip('"').lower()
    if key in CHUTES:
        vals = []
        for c in row[7:12]:
            try:
                vals.append(float(c))
            except ValueError:
                pass
        trials[key] = vals

pts = []
for key, (name, inner, outer, series) in CHUTES.items():
    t = np.array(trials[key])
    sd = t.std(ddof=1) if len(t) >= 5 else POOLED_SD
    pts.append(dict(name=name, inner=inner, outer=outer, series=series, n=len(t), mean=t.mean(), se=sd / np.sqrt(len(t))))
if SWEEP_ONLY:  # the uniform-overlap session is left off; the figures state this
    pts = [p for p in pts if p["series"] != "uniform"]
P = {p["name"]: p for p in pts}


def style(ax):
    ax.grid(color=LINE, lw=0.6)
    ax.tick_params(labelsize=10.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def frame(title, sub):
    fig = plt.figure(figsize=(12.4, 7.4))
    fig.text(0.05, 0.947, title, fontsize=20, fontweight="bold", va="center")
    fig.text(0.05, 0.893, sub, fontsize=11.5, color=FG2, va="center")
    return fig


def label(ax, p, x, dx, dy, color, ha="left"):
    ax.annotate(f"{p['name']}  {p['mean']:.3f} s", (x, p["mean"]), xytext=(dx, dy), textcoords="offset points", fontsize=10, fontweight="semibold",
                color=color, ha=ha, va="center")


# ------------------------------------------------------------------ 9a: inner overlap
inner = [P["in25"], P["in40"], P["in78"]]
xs = np.array([p["inner"] for p in inner]); ys = np.array([p["mean"] for p in inner])
a, b, c = np.polyfit(xs, ys, 2)
peak = -b / (2 * a)
fig = frame("Inner overlap: 1° stays shut, 2.5° and above all open and fall alike",
            "Fall time against the overlap of the innermost ring, outer overlap fixed at 7.8°. Indoor drops over 13 ft, 5 trials each, ±1 standard error."
            + ("\nOverlap-sweep session only: the later uniform-overlap test (9° to 13°) is not shown here." if SWEEP_ONLY else ""))
ax = fig.add_axes([0.075, 0.25, 0.55, 0.55])
ax.set_xlim(0, 9.5 if SWEEP_ONLY else 14); ax.set_ylim(1.07, 1.23)
xx = np.linspace(1.8, 8.6, 200)
ax.plot(xx, a * xx ** 2 + b * xx + c, color=ACC, lw=1.4, ls=(0, (5, 3)), zorder=2)
for p in inner:
    ax.errorbar(p["inner"], p["mean"], yerr=p["se"], fmt="o", color=ACC, ms=10, mfc=ACC, mec="white", mew=1.2, capsize=4, lw=1.6, zorder=5)
label(ax, P["in25"], 2.5, 10, -14, ACC); label(ax, P["in40"], 4.0, -10, 20, ACC, ha="right"); label(ax, P["in78"], 7.8, -10, 20, ACC, ha="right")
for k, p in {n: q for n, q in P.items() if q["series"] == "uniform"}.items():
    ax.errorbar(p["inner"], p["mean"], yerr=p["se"], fmt="D", color=PUR, ms=8, mfc="white", mec=PUR, mew=1.8, capsize=3, lw=1.2, zorder=4)
    off = {"uni11": (-12, 0, "right"), "uni12": (0, -32, "center")}.get(p["name"], (12, 0, "left"))
    ax.annotate(p["name"], (p["inner"], p["mean"]), xytext=off[:2], textcoords="offset points",
                fontsize=9.6, fontweight="semibold", color=PUR, ha=off[2], va="center")
ax.annotate("in10 at 1.0°: %.3f s\nbelow this scale, falls like paper" % P["in10"]["mean"], xy=(1.0, 1.07), xytext=(1.4, 1.087), fontsize=10, fontweight="semibold",
            color=RED, ha="left", va="center", arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.2, shrinkA=0, shrinkB=0))
ax.set_xlabel("Inner overlap (degrees)", fontsize=11.5, labelpad=6); ax.set_ylabel("Mean fall time (s)", fontsize=11.5)
style(ax)
ax.legend(handles=[Line2D([], [], marker="o", color=ACC, mfc=ACC, mec="white", ms=9, ls="", label="inner sweep (outer 7.8°)")]
                  + ([] if SWEEP_ONLY else [Line2D([], [], marker="D", color=PUR, mfc="white", mec=PUR, mew=1.7, ms=8, ls="", label="uniform chutes (inner = outer)")])
                  + [Line2D([], [], color=ACC, lw=1.4, ls=(0, (5, 3)), label="quadratic through the three sweep points")],
          loc="upper center", bbox_to_anchor=(0.5, -0.115), ncol=3, fontsize=9.6, frameon=False, columnspacing=1.4)
tx = 0.655
fig.text(tx, 0.775, "What the points say", fontsize=12.5, fontweight="bold", va="center")
fig.text(tx, 0.74, "\n".join([
    "• 1.0° (in10): %.3f s. It barely opened." % P["in10"]["mean"],
    "• 2.5° to 7.8°: %.3f, %.3f, %.3f s." % (P["in25"]["mean"], P["in40"]["mean"], P["in78"]["mean"]),
    "  The three are within %.2f s, about" % (P["in78"]["mean"] - P["in25"]["mean"]),
    "  %.1f standard errors of each other." % ((P["in78"]["mean"] - P["in25"]["mean"]) / np.hypot(P["in78"]["se"], P["in25"]["se"])),
    "• The curve peaks at %.2f°, but three points fit" % peak,
    "  a parabola exactly, so the peak is not tested."
    ] + ([] if SWEEP_ONLY else [
    "• Uniform chutes (9° to 13°) fall faster as the",
    "  overlap rises, but their outer overlap rises too,",
    "  so they do not isolate the inner ring."])), fontsize=10.4, color=FG, va="top", linespacing=1.55)
if SWEEP_ONLY:
    foot9a = ("Fall time over a 13 ft timed segment, indoors. Markers are chute means with ±1 standard error (sd/√n). Source: team 'geo testing' tab, overlap-sweep session (in10, in25, in40, in78).\n"
              "Not shown: a later session of uniform-overlap chutes (9° to 13°, inner = outer), which measured 9° the same as 7.8° within the noise. Chute names are the sheet labels.")
else:
    foot9a = ("Fall time over a 13 ft timed segment, indoors. Markers are chute means with ±1 standard error (sd/√n). Sheet: team 'geo testing' tab, in series and uniform series.\n"
              "The 7.8° control re-dropped in the uniform session gave 1.177 s (3 trials), within the noise of in78. Chute names are the sheet labels.")
fig.text(0.05, 0.065, foot9a, fontsize=8.8, color=FG2, va="center", linespacing=1.5)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig9a_inner_overlap_sweep{SUF}.{ext}", dpi=300)
plt.close(fig)

# ------------------------------------------------------------------ 9b: outer overlap
ov = [P["OV12"], P["OV18"], P["OV26"]]
xo = np.array([p["outer"] for p in ov]); yo = np.array([p["mean"] for p in ov])
slope, icpt = np.polyfit(xo, yo, 1)
r2 = np.corrcoef(xo, yo)[0, 1] ** 2
fig = frame("Outer overlap: the best range is 7.8° to 12°, then the chute falls faster",
            "Fall time against the outer overlap. OV chutes keep inner = outer / 6. Indoor drops over 13 ft, ±1 standard error."
            + ("\nOverlap-sweep session only: the later uniform-overlap test (9° to 13°) is not shown here." if SWEEP_ONLY else ""))
ax = fig.add_axes([0.075, 0.2, 0.55, 0.6])
ax.set_xlim(2, 30); ax.set_ylim(0.8, 1.3)
ax.axvspan(7.8, 12, color="#EAF2FB", lw=0, zorder=0)
ax.text(9.9, 1.285, "best range\n7.8° to 12°", fontsize=10, fontweight="semibold", color=ACC, ha="center", va="top", linespacing=1.3)
ax.axhline(P["in10"]["mean"], color=RED, lw=1.2, ls=(0, (4, 3)), zorder=1)
ax.text(29.8, P["in10"]["mean"] - 0.008, "paper-like level (in10, %.3f s)" % P["in10"]["mean"], fontsize=9.8, fontweight="semibold", color=RED, ha="right", va="top")
xx = np.linspace(11, 28, 50)
ax.plot(xx, slope * xx + icpt, color=ACC, lw=1.4, ls=(0, (5, 3)), zorder=2)
# the 7.8 deg level: three chutes, offset sideways so the three markers do not overlap
for p, dx in zip([P["in25"], P["in40"], P["in78"]], (-0.7, 0.0, 0.7)):
    ax.errorbar(7.8 + dx, p["mean"], yerr=p["se"], fmt="o", color=ACC, ms=9, mfc=ACC, mec="white", mew=1.2, capsize=3.5, lw=1.5, zorder=5)
ax.annotate("in25 %.3f\nin40 %.3f\nin78 %.3f" % (P["in25"]["mean"], P["in40"]["mean"], P["in78"]["mean"]), (7.1, 1.168), xytext=(-12, -14), textcoords="offset points",
            fontsize=9.6, fontweight="semibold", color=ACC, ha="right", va="top", linespacing=1.35)
for p in ov:
    ax.errorbar(p["outer"] + (0.35 if p["name"] == "OV12" else 0), p["mean"], yerr=p["se"], fmt="s", color=ACC, ms=9, mfc=ACC, mec="white", mew=1.2, capsize=4, lw=1.6, zorder=5)
    label(ax, p, p["outer"] + (0.35 if p["name"] == "OV12" else 0), 12, (-16 if p["name"] == "OV18" else 12) if p["name"] != "OV12" else 18, ACC)
for p in [q for q in pts if q["series"] == "uniform"]:
    dxu = -0.35 if p["name"] == "uni12" else 0
    ax.errorbar(p["outer"] + dxu, p["mean"], yerr=p["se"], fmt="D", color=PUR, ms=8, mfc="white", mec=PUR, mew=1.8, capsize=3, lw=1.2, zorder=4)
for p, (dx, dy, ha) in ({} if SWEEP_ONLY else {"uni09": (12, 0, "left"), "uni10": (12, 0, "left"), "uni11": (-12, -14, "right"), "uni12": (2, -22, "center"), "uni13": (12, -2, "left")}).items():
    q = P[p]
    ax.annotate(p, (q["outer"] + (-0.35 if p == "uni12" else 0), q["mean"]), xytext=(dx, dy), textcoords="offset points", fontsize=9.4, fontweight="semibold", color=PUR, ha=ha, va="center")
ax.set_xlabel("Outer overlap (degrees)", fontsize=11.5, labelpad=6); ax.set_ylabel("Mean fall time (s)", fontsize=11.5)
style(ax)
ax.legend(handles=[Line2D([], [], marker="o", color=ACC, mfc=ACC, mec="white", ms=9, ls="", label="7.8° level (inner 2.5, 4, 7.8)"),
                   Line2D([], [], marker="s", color=ACC, mfc=ACC, mec="white", ms=9, ls="", label="OV chutes (inner = outer / 6)"),
                   ] + ([] if SWEEP_ONLY else [Line2D([], [], marker="D", color=PUR, mfc="white", mec=PUR, mew=1.7, ms=8, ls="", label="uniform chutes (inner = outer)")]) + [
                   Line2D([], [], color=ACC, lw=1.4, ls=(0, (5, 3)), label="line through OV12, OV18, OV26")],
          loc="upper right", fontsize=9.8, frameon=False)
fig.text(tx, 0.775, "What the points say", fontsize=12.5, fontweight="bold", va="center")
fig.text(tx, 0.74, "\n".join([
    "• Outer 7.8°: about 1.18 s (three chutes).",
    "• OV12 %.3f, OV18 %.3f, OV26 %.3f s." % (P["OV12"]["mean"], P["OV18"]["mean"], P["OV26"]["mean"]),
    "• Line through the three OV chutes:",
    "  %.4f s per degree, r² = %.3f." % (slope, r2),
    "  Only three points, so the r² is weak evidence.",
    "• OV18 and OV26 have 2 trials each; their",
    "  error bars use the pooled sd of 0.032 s.",
    "• The drop between 12° and 18° (%.3f s) is the" % (P["OV12"]["mean"] - P["OV18"]["mean"]),
    "  steepest step, so the knee lies near 12°.",
    "• These are also the chutes the rigid CFD",
    "  cannot follow (it keeps one opened shape)."]), fontsize=10.4, color=FG, va="top", linespacing=1.55)
foot9b = ("Fall time over a 13 ft timed segment, indoors. Markers are chute means with ±1 standard error (sd/√n). Inner overlaps of the OV chutes: OV12 2.0°, OV18 3.0°, OV26 4.33°.\n"
          + ("The three 7.8° chutes are shifted sideways by under 1° only so they can be seen. Source: team 'geo testing' tab, overlap-sweep session.\n"
             "Not shown: a later session of uniform-overlap chutes (9° to 13°, inner = outer), which measured 9° the same as 7.8° within the noise."
             if SWEEP_ONLY else
             "The three 7.8° chutes, and OV12 against uni12, are shifted sideways by under 1° only so they can be seen."))
fig.text(0.05, 0.065, foot9b, fontsize=8.8, color=FG2, va="center", linespacing=1.5)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig9b_outer_overlap_sweep{SUF}.{ext}", dpi=300)
plt.close(fig)

with open(OUT / f"fig9_overlap_sweep_data{SUF}.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["chute", "series", "inner overlap deg", "outer overlap deg", "trials", "mean fall time s", "1 s.e. s"])
    for p in pts:
        w.writerow([p["name"], p["series"], p["inner"], p["outer"], p["n"], f"{p['mean']:.3f}", f"{p['se']:.3f}"])
print("peak of the inner quadratic: %.2f deg;  outer line slope %.4f s/deg, r2 %.4f" % (peak, slope, r2))
for p in pts:
    print(p["name"], p["inner"], p["outer"], p["n"], round(p["mean"], 3), round(p["se"], 3))
