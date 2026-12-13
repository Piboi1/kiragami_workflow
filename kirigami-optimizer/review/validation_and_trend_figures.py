"""Two poster figures from the project's Google Sheet export (runs tab) and the drop-test trials.

  fig6a/fig6b_*_validation  simulated Cd against the Cd equivalent from the drop tests, with the error of the CFD in %
  fig7_cd_over_time        every SimScale attempt in time order, with the Cd of the ones that finished

Usage: python validation_and_trend_figures.py OUTDIR (fig6a indoor and fig6b outdoor validation, fig7 Cd over time)
Inputs: data/sheet_runs_snapshot_*.csv (the `runs` tab), data/drop_tests.csv.
"""

import csv
import sys
from datetime import datetime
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
RUNS = sorted((ROOT / "data").glob("sheet_runs_snapshot_*.csv"))[-1]

for f in ("Regular", "Medium", "SemiBold", "Bold"):
    font_manager.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{f}.otf")
FG, FG2, LINE, ACC, RED, PUR = "#1D1D1F", "#5B5B61", "#D2D2D7", "#0066CC", "#A82A1E", "#4B41B0"
plt.rcParams.update({"font.family": "Inter", "text.color": FG, "axes.labelcolor": FG2, "xtick.color": FG2, "ytick.color": FG2,
                     "axes.edgecolor": LINE, "figure.facecolor": "white", "savefig.facecolor": "white"})

RHO, G, DIST_OUT = 1.196, 9.81, 4.937  # air density used by the CFD, gravity, timed distance of the outdoor session (m)
runs = [r for r in csv.DictReader(open(RUNS)) if r["design_id"]]

# ------------------------------------------------------------------ figure 6: CFD against the drop tests
import json
DIST_IN, POOLED_SD = 3.962, 0.032  # indoor timed segment (13 ft); pooled per-trial sd of the indoor sessions (s)
trials = {}
for r in csv.DictReader(open(ROOT / "data" / "drop_tests.csv")):
    trials[r["design_id"]] = [float(r[f"trial{i}_s"]) for i in range(1, 6)]
INFO = {"design_0057": ("0057", "Best chute"), "design_0049": ("0049", "Close second"), "design_0065": ("0065", "Worst chute")}
# outdoor -> indoor session: plateau chutes fell in 1.333 s over 4.937 m outdoors and 1.180 s over 3.962 m indoors (REVIEW section 13/23)
SCALE = ((DIST_OUT / 1.333) / (3.962 / 1.180)) ** 2
rows = []
for d, t in trials.items():
    run = next(r for r in runs if r["design_id"] == d and r["outcome"] == "valid")
    cfd, area, mass = float(run["Cd"]), float(run["reference_area_in2"]) * 0.0254 ** 2, float(run["mass_kg"])
    t = np.array(t); tm = t.mean(); se = t.std(ddof=1) / np.sqrt(len(t))
    cd_drop = 2 * mass * G * tm ** 2 / (RHO * DIST_OUT ** 2 * area)
    rel = 2 * se / tm
    rows.append(dict(id=INFO[d][0], role=INFO[d][1], cfd=cfd, drop=cd_drop, err=cd_drop * rel, n=len(t), t=tm, session="outdoor",
                     drop_in=cd_drop * SCALE, err_in=cd_drop * SCALE * rel))
order = {"0057": 0, "0049": 1, "0065": 2}
rows.sort(key=lambda r: order[r["id"]])

# indoor chutes simulated in the validation batch (data/validation_batch_indoor.json: CFD Cd, reference area, mass, drop trials)
IND = json.load(open(ROOT / "data" / "validation_batch_indoor.json"))
irows = []
for e in IND:
    t = np.array(e["trials_s"]); tm = t.mean()
    sd = t.std(ddof=1) if len(t) >= 5 else POOLED_SD
    se = sd / np.sqrt(len(t))
    area = e["reference_area_in2"] * 0.0254 ** 2
    cd_drop = 2 * e["mass_kg"] * G * tm ** 2 / (RHO * DIST_IN ** 2 * area)
    irows.append(dict(id=e["label"], role=e["role"], cfd=e["cd"], drop=cd_drop, err=cd_drop * 2 * se / tm, n=len(t), t=tm,
                      session="indoor", design=e["design_id"], overlap=e["overlap"]))
irows.sort(key=lambda r: r["t"], reverse=True)
for r in rows:
    r["e_raw"] = (r["cfd"] / r["drop"] - 1) * 100
    r["e_in"] = (r["cfd"] / r["drop_in"] - 1) * 100
for r in irows:
    r["e_raw"] = (r["cfd"] / r["drop"] - 1) * 100

from matplotlib.patches import Patch
IC = "#1B7F5C"  # indoor chutes: green, a triangle marker and a text label (never colour alone)
cols = {"0057": ACC, "0049": PUR, "0065": RED}
mk = {"0057": "o", "0049": "s", "0065": "D"}
off = {"0057": (-0.015, -0.035), "0049": (0.016, -0.02), "0065": (0.02, 0.0)}
ioff = {"in78": (-0.014, 0.012), "in25": (-0.014, -0.004), "OV12": (-0.014, 0.010), "uni11": (-0.014, -0.012), "OV18": (-0.014, 0.0), "OV26": (-0.014, 0.0)}
SRC = ("Drop Cd = 2mg / (ρ v² A) at terminal speed, with v = timed distance / mean fall time, m = 23.8 g, ρ = 1.196 kg/m³ and A = the CFD reference area of each design.\n"
       "± is one standard error. CFD error = CFD Cd / drop Cd − 1. The shaded band is ±10%.")


def parity(ax, lim):
    ax.plot(lim, lim, color=FG2, lw=1.2, ls=(0, (4, 3)))
    ax.fill_between(lim, [lim[0] * 0.9, lim[1] * 0.9], [lim[0] * 1.1, lim[1] * 1.1], color="#EAF2FB", lw=0)
    ax.set_xlim(lim); ax.set_ylim(lim); ax.set_aspect("equal")
    ax.set_xlabel("Simulated Cd (CFD)", fontsize=11, labelpad=6); ax.set_ylabel("Cd equivalent from the drop test", fontsize=11)
    ax.grid(color=LINE, lw=0.6); ax.tick_params(labelsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def frame(title, sub):
    fig = plt.figure(figsize=(12.4, 7.4))
    fig.text(0.045, 0.945, title, fontsize=20, fontweight="bold", va="center")
    fig.text(0.045, 0.893, sub, fontsize=11.5, color=FG2, va="center")
    return fig


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300)
    plt.close(fig)


# ---- 6a: indoor session -------------------------------------------------------------------------
mean_abs = np.mean([abs(r["e_raw"]) for r in irows])
fig = frame("Indoor drops: the CFD is right for small overlaps and too draggy for large ones",
            "Simulated Cd against the Cd equivalent of the measured fall speed, six chutes timed over 3.962 m indoors.")
ax = fig.add_axes([0.075, 0.225, 0.43, 0.59])
parity(ax, (0.4, 0.8))
for r in irows:
    ax.errorbar(r["cfd"], r["drop"], yerr=r["err"], fmt="^", color=IC, ms=10, mfc=IC, mec="white", mew=1.2, capsize=4, lw=1.6, zorder=5)
    dx, dy = ioff[r["id"]]
    ax.text(r["cfd"] + dx, r["drop"] + dy, r["id"], fontsize=10.5, fontweight="semibold", color=IC, va="center", ha="right")
ax.legend(handles=[Line2D([], [], marker="^", color=IC, mfc=IC, mec="white", ms=9, ls="", label="indoor chute (label beside each point)"),
                   Line2D([], [], color=FG2, lw=1.2, ls=(0, (4, 3)), label="CFD equals the drop test"),
                   Patch(facecolor="#EAF2FB", label="within ±10%")], loc="upper left", fontsize=9.8, frameon=False, handletextpad=0.5)
tx = 0.55
xs = [tx, tx + 0.17, tx + 0.255, tx + 0.355]
fig.text(tx, 0.79, "CFD error against the drop test", fontsize=12.5, fontweight="bold", va="center")
for x, h in zip(xs, ["Chute", "CFD Cd", "Drop Cd", "CFD error"]):
    fig.text(x, 0.735, h, fontsize=9.8, color=FG2, fontweight="medium", va="center")
for i, r in enumerate(irows):
    y = 0.675 - 0.058 * i
    fig.text(xs[0], y, f"{r['id']}  {r['overlap']}", fontsize=10.5, fontweight="semibold", color=IC, va="center")
    fig.text(xs[1], y, f"{r['cfd']:.3f}", fontsize=10.5, va="center")
    fig.text(xs[2], y, f"{r['drop']:.2f} ± {r['err']:.2f}", fontsize=10.5, va="center")
    fig.text(xs[3], y, ("0%" if round(r["e_raw"]) == 0 else f"{r['e_raw']:+.0f}%"), fontsize=10.5, fontweight="semibold", va="center")
fig.text(tx, 0.675 - 0.058 * 6 - 0.01,
         f"Mean absolute CFD error {mean_abs:.0f}%. The CFD Cd stays at 0.70 to 0.72 while the\n"
         "measured drag falls as the overlap grows: −4% to +11% up to 12°, then\n41% and 55% at 18° and 26°.",
         fontsize=10.2, color=FG2, va="top", linespacing=1.5)
fig.text(0.045, 0.055, SRC + "\nIndoor chutes with fewer than 5 trials (OV18, OV26) use the pooled indoor sd of 0.032 s. The CFD inlet speed (about 5.2 m/s) differs from the indoor fall speeds\n"
         "(3.4 to 4.3 m/s); Cd is dimensionless so the comparison stands, but the CFD is rigid and cannot over-open.",
         fontsize=8.8, color=FG2, va="center", linespacing=1.5)
save(fig, "fig6a_indoor_validation")

# ---- 6b: outdoor session ------------------------------------------------------------------------
fig = frame("Outdoor drops: the CFD flags the worst chute but badly underestimates its drop",
            "Simulated Cd against the Cd equivalent of the measured fall speed, three chutes timed over 4.937 m outdoors.")
ax = fig.add_axes([0.075, 0.225, 0.43, 0.59])
parity(ax, (0.2, 0.85))
for r in rows:
    c, m = cols[r["id"]], mk[r["id"]]
    ax.errorbar(r["cfd"], r["drop"], yerr=r["err"], fmt=m, color=c, ms=10, mfc=c, mec="white", mew=1.2, capsize=4, lw=1.6, zorder=4)
    ax.errorbar(r["cfd"], r["drop_in"], yerr=r["err_in"], fmt=m, color=c, ms=8, mfc="white", mec=c, mew=1.6, capsize=3, lw=1.0, alpha=0.85, zorder=3)
    dx, dy = off[r["id"]]
    ax.text(r["cfd"] + dx, r["drop"] + dy, r["id"], fontsize=10.5, fontweight="semibold", color=c, va="center", ha=("right" if dx < 0 else "left"))
ax.legend(handles=[Line2D([], [], marker="o", color=FG, mfc=FG, mec="white", ms=8, ls="", label="as measured outdoors (filled)"),
                   Line2D([], [], marker="o", color=FG, mfc="white", mec=FG, mew=1.6, ms=8, ls="", label="rescaled to the indoor session (hollow)"),
                   Line2D([], [], color=FG2, lw=1.2, ls=(0, (4, 3)), label="CFD equals the drop test"),
                   Patch(facecolor="#EAF2FB", label="within ±10%")], loc="upper left", fontsize=9.8, frameon=False, handletextpad=0.5)
xs = [tx, tx + 0.158, tx + 0.232, tx + 0.318, tx + 0.395]
fig.text(tx, 0.79, "CFD error against the drop test", fontsize=12.5, fontweight="bold", va="center")
for x, h in zip(xs, ["Chute", "CFD Cd", "Drop Cd", "CFD error", "Rescaled"]):
    fig.text(x, 0.735, h, fontsize=9.8, color=FG2, fontweight="medium", va="center")
for i, r in enumerate(rows):
    y = 0.675 - 0.058 * i
    c = cols[r["id"]]
    fig.text(xs[0], y, f"{r['id']}  {r['role']}", fontsize=10.5, fontweight="semibold", color=c, va="center")
    fig.text(xs[1], y, f"{r['cfd']:.3f}", fontsize=10.5, va="center")
    fig.text(xs[2], y, f"{r['drop']:.2f} ± {r['err']:.2f}", fontsize=10.5, va="center")
    fig.text(xs[3], y, f"{r['e_raw']:+.0f}%", fontsize=10.5, fontweight="semibold", va="center")
    fig.text(xs[4], y, ("0%" if round(r["e_in"]) == 0 else f"{r['e_in']:+.0f}%"), fontsize=10.5, color=FG2, va="center")
fig.text(tx, 0.675 - 0.058 * 3 - 0.01,
         "0057 and 0049 are within error of each other. The CFD gives 0065 the lowest\n"
         "Cd of the three, but only 0.03 lower, while the drop test puts it 0.3 lower:\n+125% error as measured, +85% after rescaling to the indoor session.",
         fontsize=10.2, color=FG2, va="top", linespacing=1.5)
fig.text(0.045, 0.055, SRC + "\nRescaling multiplies the outdoor Cd by %.2f so the outdoor plateau chutes match the indoor ones; it assumes they perform alike in both sessions, so 0057 and 0049\n"
         "agree with the CFD by construction. Only three outdoor designs have both a CFD result and a drop test." % SCALE,
         fontsize=8.8, color=FG2, va="center", linespacing=1.5)
save(fig, "fig6b_outdoor_validation")
with open(OUT / "fig6_cfd_vs_drop_tests.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["design", "role / overlap", "session", "CFD Cd", "mean fall time (s)", "trials", "drop Cd (own session)", "+- (1 s.e.)",
                "CFD error % (own session)", "drop Cd outdoor chute rescaled to indoor", "CFD error % (rescaled)"])
    for r in rows:
        w.writerow([r["id"], r["role"], "outdoor 4.937 m", f"{r['cfd']:.4f}", f"{r['t']:.3f}", r["n"], f"{r['drop']:.3f}", f"{r['err']:.3f}", f"{r['e_raw']:.1f}",
                    f"{r['drop_in']:.3f}", f"{r['e_in']:.1f}"])
    for r in irows:
        w.writerow([r["id"], r["overlap"], "indoor 3.962 m", f"{r['cfd']:.4f}", f"{r['t']:.3f}", r["n"], f"{r['drop']:.3f}", f"{r['err']:.3f}", f"{r['e_raw']:.1f}", "", ""])
print("outdoor:", [(r["id"], round(r["cfd"], 3), round(r["drop"], 3), round(r["e_raw"])) for r in rows], "scale", round(SCALE, 3))
print("indoor:", [(r["id"], round(r["cfd"], 3), round(r["drop"], 3), round(r["e_raw"])) for r in irows])

# ------------------------------------------------------------------ figure 7: every attempt in time order
runs.sort(key=lambda r: r["timestamp_utc"])
n = len(runs)
x = np.arange(1, n + 1)
t = [datetime.fromisoformat(r["timestamp_utc"]) for r in runs]
fig, ax = plt.subplots(figsize=(13, 6.6))
ymin, ymax, yfail = 0.655, 0.805, 0.665
fine_start = next(i for i, r in enumerate(runs) if "fineness 6" in r["solver_settings"] and r["outcome"] == "valid")
ax.axvspan(0.5, x[fine_start] - 0.5, color="#F5F5F7", lw=0)
ax.text(1, ymax - 0.004, "coarse mesh (fineness 4.5)", fontsize=10.5, color=FG2, va="top", fontweight="medium")
ax.text(x[fine_start] + 0.4, ymax - 0.004, "fine mesh (fineness 6)", fontsize=10.5, color=ACC, va="top", fontweight="medium")
ok = [(xi, r) for xi, r in zip(x, runs) if r["outcome"] == "valid"]
bad = [(xi, r) for xi, r in zip(x, runs) if r["outcome"] != "valid"]
ax.scatter([xi for xi, _ in bad], [yfail] * len(bad), marker="x", s=26, color="#8E8E93", lw=1.2, zorder=3)
ax.text(1, yfail + 0.0095, f"{len(bad)} attempts gave no Cd (mesh failed, diverged, stopped or never ran)", fontsize=9.5, color=FG2, va="center")
special = lambda r: "partial" in r["solver_settings"] or "potential-flow" in r["solver_settings"]
VAL_FROM = "2026-12-13"  # the indoor validation batch (six chutes) was run on this day
is_val = lambda r: r["timestamp_utc"][:10] >= VAL_FROM
val_x = [xi for xi, r in zip(x, runs) if is_val(r)]
val_ok = [(xi, r) for xi, r in ok if is_val(r)]
if val_x:  # a break in the time axis: the earlier attempts ended on Nov 4
    ax.plot([val_x[0] - 0.5] * 2, [ymin, ymax - 0.036], color=FG2, lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.text(n + 0.4, ymax - 0.004, "5 weeks later, Dec 13:\nindoor validation batch", fontsize=9.5, color=IC, va="top", ha="right", fontweight="semibold", linespacing=1.3)
for xi, r in ok:
    cd = float(r["Cd"]); fine = "fineness 6" in r["solver_settings"]
    if is_val(r):
        ax.scatter(xi, cd, marker="s", s=58, color=IC, edgecolor="white", lw=0.8, zorder=6)
    elif special(r):
        ax.scatter(xi, cd, marker="^", s=70, facecolor="white", edgecolor="#B26A00", lw=1.8, zorder=5)
    elif fine:
        ax.scatter(xi, cd, marker="D", s=52, color=ACC, edgecolor="white", lw=0.8, zorder=5)
    else:
        ax.scatter(xi, cd, marker="o", s=60, facecolor="white", edgecolor=FG2, lw=1.8, zorder=5)
lab = {"design_0002": ("0002 baseline", (-8, -18)), "design_0005": ("0005", (-6, 12)), "design_0023": ("0023  0.786", (8, 6)),
       "design_0044": ("0044", (-6, 16)), "design_0049": ("0049", (-4, 12)), "design_0066": ("0066: repeat of 0049", (-8, 10)),
       "design_0057": ("0057", (-8, -16)), "design_0065": ("0065", (0, -16)), "design_0055": ("0055", (0, -16))}
byid = {r["design_id"]: (xi, r) for xi, r in ok}
for d, (txt, (dx, dy)) in lab.items():
    xi, r = byid[d]
    ax.annotate(txt, (xi, float(r["Cd"])), xytext=(dx, dy), textcoords="offset points", fontsize=9.8, fontweight="semibold", color=FG,
                ha="left" if dx >= 0 else "right", va="center",
                arrowprops=dict(arrowstyle="-", color=FG2, lw=0.7, shrinkA=0, shrinkB=4))
# date ticks at the first attempt of each day
ticks, labels, last = [], [], None
for xi, ti in zip(x, t):
    dd = ti.date()
    if dd != last and (last is None or (dd - last).days >= 1):
        ticks.append(xi); labels.append(ti.strftime("%b %-d")); last = dd
show = {1, 12, 30, 38, 45, 53, 69, 76} | set(val_x[:1])
ax.set_xticks([xx for xx in ticks if xx in show]); ax.set_xticklabels([l for xx, l in zip(ticks, labels) if xx in show], fontsize=9.5)
ax.set_xticks(ticks, minor=True); ax.tick_params(axis="x", which="minor", length=3, color=LINE)
ax.set_xlim(0.5, n + 0.5); ax.set_ylim(ymin, ymax)
ax.set_xlabel("SimScale attempts in time order (label = date of the first attempt on that day, UTC)", fontsize=10.5)
ax.set_ylabel("Drag coefficient Cd", fontsize=11)
ax.grid(axis="y", color=LINE, lw=0.6); ax.tick_params(labelsize=10)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.legend(handles=[Line2D([], [], marker="o", color=FG2, mfc="white", mec=FG2, mew=1.6, ms=8, ls="", label="coarse mesh"),
                   Line2D([], [], marker="D", color=ACC, mfc=ACC, mec="white", ms=7, ls="", label="fine mesh"),
                   Line2D([], [], marker="s", color=IC, mfc=IC, mec="white", ms=7, ls="", label="indoor validation batch (fine mesh)"),
                   Line2D([], [], marker="^", color="#B26A00", mfc="white", mec="#B26A00", mew=1.6, ms=8, ls="", label="different settings or partial run"),
                   Line2D([], [], marker="x", color="#8E8E93", ls="", ms=6, mew=1.2, label="no Cd")],
          loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=5, fontsize=9.6, frameon=False, columnspacing=1.4)
fig.subplots_adjust(left=0.07, right=0.985, top=0.80, bottom=0.2)
fig.text(0.045, 0.95, "Every CFD attempt on SimScale, in time order", fontsize=20, fontweight="bold", va="center")
nok = len(ok)
fig.text(0.045, 0.895, f"{n} attempts, {nok} produced a Cd. The step down after the switch to the fine mesh is the mesh, not better designs.",
         fontsize=11, color=FG2, va="center")
vc = [float(r["Cd"]) for _, r in val_ok]
fig.text(0.045, 0.858, "The fine-mesh runs span only 0.684 to 0.739. Design 0044 is 0023's shape run again on the fine mesh."
         + (f" The {len(vc)} validation runs (green squares) land at {min(vc):.3f} to {max(vc):.3f}." if vc else ""),
         fontsize=11, color=FG2, va="center")
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig7_cd_over_time.{ext}", dpi=300)
with open(OUT / "fig7_cd_over_time.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["order", "timestamp_utc", "design", "outcome", "Cd", "solver settings"])
    for xi, r in zip(x, runs):
        w.writerow([xi, r["timestamp_utc"], r["design_id"], r["outcome"], r["Cd"], r["solver_settings"]])
print("attempts", n, "valid", nok, "fine start index", fine_start + 1)
