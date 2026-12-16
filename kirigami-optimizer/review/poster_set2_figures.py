"""Five poster figures, set 2.

  fig10_rank_slope               CFD rank against drop-test rank, outdoor and indoor sessions
  fig11_decision_timeline        ten turning points of the project, with what we found or changed our mind about
  fig12_parameter_sensitivity    CFD Cd against each design parameter (22 comparable fine-mesh runs)
  fig13_raw_drop_trials          every timed trial of every chute, indoor and outdoor
  fig14_overlap_schematic        how overlap, cut angle and gap angle fit together, with the generator's real numbers

Usage: python poster_set2_figures.py OUTDIR
Inputs: exports/poster_figures/fig6_cfd_vs_drop_tests.csv, data/sheet_runs_snapshot_*.csv, data/kirigami_data_geo_testing_*.csv,
        state/ledger.json (design parameters for the schematic), generator/.
"""

import csv
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT.mkdir(parents=True, exist_ok=True)

for f in ("Regular", "Medium", "SemiBold", "Bold"):
    font_manager.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{f}.otf")
FG, FG2, LINE, ACC, PUR, RED, GRN, AMB = "#1D1D1F", "#5B5B61", "#D2D2D7", "#0066CC", "#4B41B0", "#A82A1E", "#1B7F5C", "#B26A00"
SOFT = "#F5F5F7"
plt.rcParams.update({"font.family": "Inter", "text.color": FG, "axes.labelcolor": FG2, "xtick.color": FG2, "ytick.color": FG2,
                     "axes.edgecolor": LINE, "figure.facecolor": "white", "savefig.facecolor": "white"})
POOLED_SD = 0.032


def head(fig, title, sub, sub2=None, w=0.045):
    fig.text(w, 0.955, title, fontsize=20, fontweight="bold", va="center")
    fig.text(w, 0.908, sub, fontsize=11.5, color=FG2, va="center")
    if sub2:
        fig.text(w, 0.872, sub2, fontsize=11.5, color=FG2, va="center")


def style(ax):
    ax.grid(color=LINE, lw=0.6); ax.tick_params(labelsize=10)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300)
    plt.close(fig)


def spearman(a, b):
    def rk(x):
        x = np.asarray(x, float); o = np.argsort(x); r = np.empty(len(x)); s = x[o]; i = 0
        while i < len(x):
            j = i
            while j + 1 < len(x) and s[j + 1] == s[i]:
                j += 1
            r[o[i:j + 1]] = (i + j) / 2; i = j + 1
        return r
    return float(np.corrcoef(rk(a), rk(b))[0, 1])


# ================================================================== 10: rank slope chart
V = list(csv.DictReader(open(OUT / "fig6_cfd_vs_drop_tests.csv"))) if (OUT / "fig6_cfd_vs_drop_tests.csv").exists() else \
    list(csv.DictReader(open(ROOT / "exports" / "poster_figures" / "fig6_cfd_vs_drop_tests.csv")))
out_rows = [r for r in V if r["session"].startswith("outdoor")]
in_rows = [r for r in V if r["session"].startswith("indoor")]
TIE = 0.003  # CFD Cds closer than this are a tie: well inside the ~3% numerics noise (REVIEW section 7)


def slope_panel(ax, rows, title):
    cfd = np.array([float(r["CFD Cd"]) for r in rows]); drop = np.array([float(r["drop Cd (own session)"]) for r in rows])
    names = [r["design"] for r in rows]
    n = len(rows)
    # rank positions: group CFD values within TIE into one rank level
    order_c = np.argsort(-cfd); order_d = np.argsort(-drop)
    ypos_c = np.empty(n); ypos_d = np.empty(n)
    lvl = 0; prev = None
    for k in order_c:
        if prev is not None and prev - cfd[k] > TIE:
            lvl += 1.0
        ypos_c[k] = -lvl - 0.0; prev = cfd[k]
    # spread tied entries inside their level
    levels = {}
    for k in range(n):
        levels.setdefault(ypos_c[k], []).append(k)
    for y, ks in levels.items():
        ks = sorted(ks, key=lambda k: -cfd[k])
        for i, k in enumerate(ks):
            ypos_c[k] = y - 0.0 - 0.22 * (i - (len(ks) - 1) / 2) * 1.0
    for rank, k in enumerate(order_d):
        ypos_d[k] = -rank * (max(1, -ypos_c.min()) / max(1, n - 1)) if False else -rank * (-(ypos_c.min() - 0.3) / max(1, n - 1))
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(min(ypos_c.min(), ypos_d.min()) - 0.7, 0.75)
    ax.axis("off")
    ax.text(0, 0.62, "CFD Cd", fontsize=11, fontweight="bold", ha="center")
    ax.text(1, 0.62, "Drop-test Cd", fontsize=11, fontweight="bold", ha="center")
    ax.set_title(title, fontsize=12.5, fontweight="bold", loc="left", pad=6)
    for k in range(n):
        ax.plot([0, 1], [ypos_c[k], ypos_d[k]], color=ACC if True else FG, lw=1.8, alpha=0.85, zorder=2)
        ax.scatter([0, 1], [ypos_c[k], ypos_d[k]], s=70, color=ACC, edgecolor="white", lw=1.0, zorder=4)
        ax.text(-0.06, ypos_c[k], f"{names[k]}  {cfd[k]:.3f}", fontsize=10.2, fontweight="semibold", ha="right", va="center")
        ax.text(1.06, ypos_d[k], f"{drop[k]:.2f}  {names[k]}", fontsize=10.2, fontweight="semibold", ha="left", va="center")
    # bracket the CFD tie group(s)
    for y, ks in levels.items():
        if len(ks) > 1:
            ys = [ypos_c[k] for k in ks]
            ax.plot([-0.52, -0.52], [min(ys) - 0.12, max(ys) + 0.12], color=FG2, lw=1.4)
            ax.text(-0.54, np.mean(ys), "tied within\nnumerics noise", fontsize=9.2, color=FG2, ha="right", va="center", linespacing=1.2)
    # rank correlation with ties as average ranks
    rho = spearman(cfd, drop)
    return rho, levels


fig = plt.figure(figsize=(13.4, 7.4))
head(fig, "The CFD gets the order partly right and the size wrong",
     "Each line joins a chute's CFD result to its drop-test result. A line that stays level means the two agree on its rank.",
     "Higher Cd means more drag. CFD Cds closer than 0.003 are shown as a tie, because the numerics noise is about 3%.")
ax1 = fig.add_axes([0.07, 0.31, 0.36, 0.47]); ax2 = fig.add_axes([0.57, 0.31, 0.36, 0.47])
rho_o, _ = slope_panel(ax1, out_rows, "Outdoor session, 3 chutes")
rho_i, lv_i = slope_panel(ax2, in_rows, "Indoor session, 6 chutes")
fig.text(0.07, 0.23, f"Rank correlation (Spearman) {rho_o:+.2f}.\n0049 and 0057 swap places, but their drop Cds are within error\nof each other (0.60 and 0.61). 0065 is last in both lists, but\nonly 0.03 below the others in the CFD and 0.3 below in the drop test.",
         fontsize=9.8, color=FG2, va="top", linespacing=1.5)
fig.text(0.57, 0.23, f"Rank correlation (Spearman) {rho_i:+.2f}.\nThe four chutes at the top of the CFD list are tied (0.715 to 0.717),\nwhile the drop test separates them. OV18 and OV26 are last in both\nlists, but the CFD barely moves them.",
         fontsize=9.8, color=FG2, va="top", linespacing=1.5)
fig.text(0.045, 0.04, "Drop Cd = 2mg / (ρ v² A) at terminal speed, using the timed distance and mean fall time of each session (outdoor 4.937 m, indoor 3.962 m). Source: fig6 data.\n"
         "Rank correlations on 3 and 6 points are weak evidence and are given only for orientation.", fontsize=8.8, color=FG2, va="center")
save(fig, "fig10_rank_slope")

# ================================================================== 11: decision timeline
M = [
    ("25 Sep to 22 Oct", "Built the pipeline", "Pattern generator to SimScale to Google Sheet, with an 800 CPU hour budget and a cap on every billed run. First design: Cd 0.733.", "finding"),
    ("26 to 28 Oct", "First batches of designs", "Cds 0.73 to 0.79, and about half of the designs diverged. Search narrowed to 27 to 32 rings and 4 to 8 cuts.", "decision"),
    ("29 to 30 Oct", "Rebuilt the canopy geometry", "Cleaner geometry fixed the mesher, not the solver. We had expected it to cure the divergence.", "correction"),
    ("31 Oct", "Refined the mesh", "Same shape, finer mesh: Cd 0.786 to 0.711. The spread between designs was mostly mesh error, so we moved to fineness 6.", "decision"),
    ("1 to 4 Nov", "Screened at the finer mesh", "22 comparable results between 0.684 and 0.731. A nearly flat landscape; the optimizer's model had no predictive skill.", "finding"),
    ("16 Nov", "First drop test, outdoors", "The CFD put 0065 lowest, as the drop test did, but by far less. The sheet's ranking had used the wrong mesh, so 0023 was not the best design.", "correction"),
    ("18 Nov", "Indoor overlap sweep", "Inner overlap needs 2.5° or more; lower outer overlap is better; 18° and 26° opened too much. Window: outer about 7.8 to 12°.", "finding"),
    ("Date not logged", "Uniform overlap, 9° to 13°", "9° fell as fast as the 7.8° control (1.172 vs 1.177 s). The team chose 9° for the extra stretch.", "decision"),
    ("13 Dec", "Simulated six indoor chutes", "CFD within about 10% up to 12° overlap, 41 to 55% off at 18° and 26°: a rigid model cannot over-open.", "finding"),
]
TAG = {"finding": ("●", "Finding", ACC), "decision": ("◆", "Decision", PUR), "correction": ("▲", "Changed our mind", AMB)}
fig = plt.figure(figsize=(13.4, 8.2))
head(fig, "How we landed on a 9° overlap, step by step", "Nine turning points, in order. Symbols and labels mark whether each was a finding, a decision, or something we had to correct.")
ax = fig.add_axes([0.03, 0.08, 0.94, 0.76]); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 100)
n = len(M); xs = np.linspace(9, 91, n)
ax.plot([3, 97], [50, 50], color=LINE, lw=3, zorder=1, solid_capstyle="round")
for i, ((date, title, body, kind), x) in enumerate(zip(M, xs)):
    sym, label, col = TAG[kind]
    up = (i % 2 == 0)
    ax.scatter([x], [50], s=230, color="white", edgecolor=col, lw=2.4, zorder=4)
    ax.text(x, 50, str(i + 1), fontsize=10, fontweight="bold", color=col, ha="center", va="center", zorder=5)
    box_w, line = 17.5, 2.75
    bx = min(max(x - box_w / 2, 1), 99 - box_w)
    tl = re.sub(r"(.{1,25})(\s|$)", r"\1\n", title).rstrip("\n").split("\n")
    bl = re.sub(r"(.{1,33})(\s|$)", r"\1\n", body).rstrip("\n").split("\n")
    height = line * (2 + len(tl) + len(bl)) + 3.2
    y_far = 90 if up else 10                       # outer edge of the card
    y_top = y_far if up else y_far + height
    ax.plot([x, x], [50 + (6 if up else -6), y_top - height if up else y_far], color=col, lw=1.2, zorder=2)
    ax.add_patch(FancyBboxPatch((bx, y_top - height), box_w, height, boxstyle="round,pad=0.0,rounding_size=0.9", fc=SOFT, ec=col, lw=1.3, zorder=3))
    yy = y_top - 1.9
    ax.text(bx + 0.9, yy, date, fontsize=8.8, color=FG2, ha="left", va="top", zorder=6, fontweight="medium"); yy -= line
    ax.text(bx + 0.9, yy, f"{sym} {label}", fontsize=8.8, color=col, ha="left", va="top", zorder=6, fontweight="bold"); yy -= line
    for tline in tl:
        ax.text(bx + 0.9, yy, tline, fontsize=9.4, color=FG, ha="left", va="top", zorder=6, fontweight="bold"); yy -= line
    for bline in bl:
        ax.text(bx + 0.9, yy, bline, fontsize=8.8, color=FG, ha="left", va="top", zorder=6); yy -= line
ax.text(50, 3, "Boxes above and below the line only alternate to fit; the line is in time order, not to scale.", fontsize=9, color=FG2, ha="center")
fig.text(0.045, 0.035, "Source: research log (review/timeline_data.py), REVIEW.md sections 7 to 37. The date of the uniform-overlap session is not recorded in the log.", fontsize=8.8, color=FG2, va="center")
save(fig, "fig11_decision_timeline")

# ================================================================== 12: parameter sensitivity
runs = [x for x in csv.DictReader(open(sorted((ROOT / "data").glob("sheet_runs_snapshot_*.csv"))[-1])) if x["design_id"] and x["outcome"] == "valid"]
fine = [x for x in runs if "fineness 6" in x["solver_settings"] and "potential" not in x["solver_settings"] and "partial" not in x["solver_settings"]
        and x["timestamp_utc"] < "2026-12"]
val6 = [x for x in runs if x["timestamp_utc"] >= "2026-12-13"]
cd = np.array([float(x["Cd"]) for x in fine])
PAR = [("NUM_RINGS", "Rings", "", "d"), ("CUTS_PER_RING", "Cuts per ring", "", "d"), ("RING_SPACING_EXPONENT", "Ring spacing exponent", "", ".2f"),
       ("INNER_RADIUS", "Inner radius (in)", "", ".2f"), ("RING_OVERLAP_DEGREES", "Outer overlap (degrees)", "", ".0f"),
       ("INNER_RING_OVERLAP_DEGREES", "Inner overlap (degrees)", "", ".1f")]
rng = np.random.default_rng(1)
fig = plt.figure(figsize=(13.4, 8.0))
head(fig, "With 22 comparable runs, no design parameter clearly moves the CFD Cd",
     f"Cd against each parameter, fine mesh, default solver settings. All 22 sit between {cd.min():.3f} and {cd.max():.3f}, a spread of {100 * (cd.max() - cd.min()) / cd.mean():.1f}%.",
     "ρ is the rank correlation with Cd; p comes from 4000 shuffles. With 22 runs, |ρ| must pass about 0.42 to be significant at p < 0.05.")
gs = fig.add_gridspec(2, 3, left=0.065, right=0.98, top=0.8, bottom=0.2, hspace=0.55, wspace=0.28)
stats_rows = []
for k, (col, label, _, fmt) in enumerate(PAR):
    ax = fig.add_subplot(gs[k // 3, k % 3])
    v = np.array([float(x[col]) for x in fine])
    rho = spearman(v, cd)
    perm = [abs(spearman(v, rng.permutation(cd))) for _ in range(4000)]
    p = float(np.mean(np.array(perm) >= abs(rho)))
    slope, icpt = np.polyfit(v, cd, 1)
    xx = np.linspace(v.min(), v.max(), 20)
    ax.plot(xx, slope * xx + icpt, color=FG2, lw=1.2, ls=(0, (4, 3)), zorder=2)
    ax.scatter(v, cd, s=48, color=ACC, edgecolor="white", lw=0.8, zorder=4)
    if col in ("RING_OVERLAP_DEGREES", "INNER_RING_OVERLAP_DEGREES") and val6:
        ax.scatter([float(x[col]) for x in val6], [float(x["Cd"]) for x in val6], s=52, marker="s", facecolor="white", edgecolor=GRN, lw=1.7, zorder=5)
    ax.set_ylim(0.655, 0.745)
    ax.set_xlabel(label, fontsize=10.5, labelpad=4)
    if k % 3 == 0:
        ax.set_ylabel("CFD Cd", fontsize=10.5)
    style(ax)
    ax.text(0.03, 0.04, f"ρ = {rho:+.2f}   p = {p:.2f}   Cd change over the range {slope * (v.max() - v.min()):+.3f}", transform=ax.transAxes, fontsize=9.2, fontweight="semibold", va="bottom")
    stats_rows.append((label, rho, p, slope * (v.max() - v.min())))
fig.legend(handles=[Line2D([], [], marker="o", color=ACC, mfc=ACC, mec="white", ms=8, ls="", label="22 optimizer runs (used for ρ and the dashed line)"),
                    Line2D([], [], marker="s", color=GRN, mfc="white", mec=GRN, mew=1.6, ms=8, ls="", label="indoor validation batch (overlap panels only, not in ρ)")],
           loc="lower left", bbox_to_anchor=(0.06, 0.045), ncol=2, fontsize=9.6, frameon=False)
fig.text(0.045, 0.025, "Outer and inner overlap move together (inner = outer / 6 in these runs), so their two panels are the same test. The six validation runs hold everything else fixed and also give Cd 0.698 to 0.717. "
         "Source: Google Sheet runs tab.", fontsize=8.6, color=FG2, va="center")
save(fig, "fig12_parameter_sensitivity")
with open(OUT / "fig12_parameter_sensitivity.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["parameter", "spearman rho", "p (shuffle)", "Cd change across explored range"])
    for r in stats_rows:
        w.writerow([r[0], f"{r[1]:+.3f}", f"{r[2]:.3f}", f"{r[3]:+.4f}"])

# ================================================================== 13: raw drop trials
SRC = sorted((ROOT / "data").glob("kirigami_data_geo_testing_*.csv"))[-1]
rows = list(csv.reader(open(SRC)))


def trials_of(r):
    out = []
    for c in r[7:12]:
        try:
            out.append(float(c))
        except ValueError:
            pass
    return out


stop = next(i for i, r in enumerate(rows) if r and "indoor tests of ring overlap" in r[0])
end = next(i for i, r in enumerate(rows) if r and r[0].strip() == "Indoor Nylon test")
INDOOR = {"in 10": "in10", "in 25": "in25", "in 40": "in40", "in 78": "in78", "ov12": "OV12", "ov18": "OV18", "ov26": "OV26",
          "control(7.8)": "control 7.8°", "uni 09": "uni09", "uni 10": "uni10", "uni 11": "uni11", "uni 12": "uni12", "uni 13": "uni13"}
ind = []
for r in rows[stop:end]:
    key = (r[0] if r else "").strip().strip('"').lower()
    if key in INDOOR and len(trials_of(r)) >= 2:
        ind.append((INDOOR[key], trials_of(r)))
outd = []
for r in rows[1:stop]:
    nm = r[0].strip()
    tr = trials_of(r)
    if len(tr) >= 3 and not nm.startswith("Large Chute") and not nm.startswith("TEST") and nm:
        outd.append(({'Inner R: 0.69" 4/28': "0057 (4 cuts, 28 rings)", 'Inner R: 1.11" 4/28': "0065 (4 cuts, 28 rings)", 'Inner R: 0.74" 5/29': "0049 (5 cuts, 29 rings)"}.get(nm, re.sub(r"^kirigami_test5_", "t5_", re.sub(r"^\[|\]\(.*$", "", nm)).strip()[:24]), tr))
ind.sort(key=lambda t: np.mean(t[1])); outd.sort(key=lambda t: np.mean(t[1]))
def pooled_rel(data):
    v = [100 * np.std(t, ddof=1) / np.mean(t) for _, t in data if len(t) >= 5]
    return float(np.sqrt(np.mean(np.square(v))))


rel_in, rel_out = pooled_rel(ind), pooled_rel(outd)
fig = plt.figure(figsize=(13.4, 9.0))
head(fig, "Every timed trial, not just the averages",
     "Each dot is one drop, the bar is the chute's mean and the grey line spans its trials. Chutes are sorted by mean fall time within each session.",
     f"One indoor trial varies by about {rel_in:.1f}% of the mean, one outdoor trial by about {rel_out:.1f}% ({rel_out / rel_in:.1f} times more).")
axi = fig.add_axes([0.1, 0.15, 0.27, 0.65]); axo = fig.add_axes([0.57, 0.15, 0.4, 0.65])
for ax, data, ttl, unit, col in ((axi, ind, f"Indoor sessions, 13 ft ({len(ind)} chutes)", "s", ACC), (axo, outd, f"Outdoor sessions, 4.937 m ({len(outd)} chutes)", "s", FG2)):
    for yi, (name, tr) in enumerate(data):
        a = np.array(tr)
        jit = np.random.default_rng(yi).uniform(-0.18, 0.18, len(a))
        ax.plot([a.min(), a.max()], [yi, yi], color=LINE, lw=3, zorder=1, solid_capstyle="round")
        ax.scatter(a, yi + jit, s=26, facecolor=col if col == ACC else "white", edgecolor=col, lw=1.2, zorder=4)
        ax.vlines(a.mean(), yi - 0.32, yi + 0.32, color=FG, lw=2.2, zorder=5)
    ax.set_yticks(range(len(data))); ax.set_yticklabels([d[0] for d in data], fontsize=9.4 if len(data) < 20 else 8.6)
    ax.set_ylim(-0.8, len(data) - 0.2)
    ax.set_xlabel("Fall time (s)", fontsize=10.5)
    style(ax); ax.grid(axis="y", visible=False)
    ax.set_title(ttl, fontsize=12.5, fontweight="bold", loc="left", pad=10)
axi.set_xlim(0.8, 1.3); axo.set_xlim(0.75, 1.55)
fig.legend(handles=[Line2D([], [], marker="o", color=ACC, mfc=ACC, mec=ACC, ms=7, ls="", label="indoor trial"),
                    Line2D([], [], marker="o", color=FG2, mfc="white", mec=FG2, mew=1.3, ms=7, ls="", label="outdoor trial"),
                    Line2D([], [], color=FG, lw=2.2, label="chute mean")], loc="lower left", bbox_to_anchor=(0.1, 0.04), ncol=3, fontsize=9.6, frameon=False)
fig.text(0.045, 0.014, "Source: team 'geo testing' tab. Outdoor chutes with fewer than 3 timed trials are left out; OV18 and OV26 have 2 trials. Trial noise is the pooled sd / mean of chutes with 5 trials.", fontsize=8.6, color=FG2, va="center")
save(fig, "fig13_raw_drop_trials")
with open(OUT / "fig13_raw_drop_trials.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["session", "chute", "trial times (s)", "mean (s)", "sd (s)"])
    for sess, data in (("indoor 13 ft", ind), ("outdoor 4.937 m", outd)):
        for nm, tr in data:
            w.writerow([sess, nm, " ".join(f"{t:.2f}" for t in tr), f"{np.mean(tr):.3f}", f"{np.std(tr, ddof=1):.3f}" if len(tr) > 1 else ""])

# ================================================================== 14: overlap schematic
from generator import generate_pattern
led = {r["design_id"]: r for r in json.load(open(ROOT / "state" / "ledger.json"))["records"]}
rep = {d: generate_pattern(led[d]["resolved_params"], write_files=False)["rings"] for d in ("design_0077", "design_0078", "design_0080")}
ring = rep["design_0077"][10]  # a mid ring of the 0057 layout
seg = 360 / 4
cut = ring["actual_cut_angle_degrees"]; ov = ring["actual_overlap_degrees"]; gap = ring["actual_gap_degrees"]
fig = plt.figure(figsize=(13.4, 8.2))
head(fig, "How overlap, cut angle and gap angle fit together",
     "Three rings unrolled into a line, for the 0057 layout (4 cuts per ring, 7.8° overlap).",
     "Blue bars are cuts, grey gaps are the uncut hinges, and neighbouring rings are shifted by half a segment.")
ax = fig.add_axes([0.05, 0.38, 0.9, 0.44]); ax.set_xlim(-8, 188); ax.set_ylim(-0.4, 3.45); ax.axis("off")
rowsy = {"ring k+1": 2.3, "ring k": 1.15, "ring k−1": 0.0}
for (lab, y), off in zip(rowsy.items(), (seg / 2, 0, seg / 2)):
    ax.text(-8, y + 0.25, lab, fontsize=9.6, color=FG2, fontweight="semibold", ha="left", va="center")
    ax.add_patch(Rectangle((0, y), 180, 0.5, fc="#ECECEF", ec="none"))
    for i in range(-1, 5):
        c0 = i * seg + off - cut / 2
        a0, a1 = max(c0, 0), min(c0 + cut, 180)
        if a1 > a0:
            ax.add_patch(Rectangle((a0, y), a1 - a0, 0.5, fc=ACC, ec="white", lw=1.0, zorder=3))
for xline in range(0, 181, int(seg)):
    ax.plot([xline, xline], [-0.25, 3.0], color=LINE, lw=0.8, zorder=0)
# annotate on ring k (middle row): one cut and one gap
yk = 1.15
c0 = 1 * seg - cut / 2
ax.annotate("", xy=(c0, yk + 0.72), xytext=(c0 + cut, yk + 0.72), arrowprops=dict(arrowstyle="<->", color=ACC, lw=1.4))
ax.text(c0 + cut / 2, yk + 0.8, f"cut angle  {cut:.1f}°", fontsize=10, color=ACC, fontweight="bold", ha="center", va="bottom")
g0 = c0 + cut
ax.annotate("", xy=(g0, yk - 0.2), xytext=(g0 + gap, yk - 0.2), arrowprops=dict(arrowstyle="<->", color=FG2, lw=1.4))
ax.text(g0 + gap / 2, yk - 0.27, f"gap angle  {gap:.1f}°", fontsize=10, color=FG2, fontweight="bold", ha="center", va="top")
# overlap between a cut on ring k and the next ring's cut
ck1 = 1 * seg + cut / 2          # end of the ring k cut
cn0 = 1 * seg + seg / 2 - cut / 2  # start of the ring k+1 cut that follows
ax.add_patch(Rectangle((cn0, 1.15), ck1 - cn0, 1.65, fc=AMB, alpha=0.28, ec=AMB, lw=1.2, zorder=2))
ax.text(cn0 + (ck1 - cn0) / 2, 3.08, f"overlap  {ov:.1f}°", fontsize=10, color=AMB, fontweight="bold", ha="center", va="bottom")
ax.annotate("", xy=(0, -0.28), xytext=(seg, -0.28), arrowprops=dict(arrowstyle="<->", color=FG, lw=1.2))
ax.text(seg / 2, -0.33, f"segment {seg:.0f}° = 360° / 4 cuts", fontsize=9.6, ha="center", va="top")
# formulas
bx = fig.add_axes([0.05, 0.07, 0.43, 0.27]); bx.axis("off"); bx.set_xlim(0, 1); bx.set_ylim(0, 1)
bx.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.01,rounding_size=0.03", fc=SOFT, ec=LINE, lw=1.0))
bx.text(0.04, 0.9, "The rules in the generator", fontsize=12, fontweight="bold", va="top")
bx.text(0.04, 0.72, "segment  = 360° / cuts per ring\n"
        "cut angle = segment / 2 + overlap       (at least the requested cut length)\n"
        "gap angle = segment − cut angle = segment / 2 − overlap\n"
        "overlap ramps from the inner value to the outer value over the first 5 rings",
        fontsize=9.6, va="top", linespacing=1.7, family="Inter")
bx.text(0.04, 0.2, f"Here: 90° / 2 + {ov:.1f}° = {cut:.1f}°, and 45° − {ov:.1f}° = {gap:.1f}°.", fontsize=10, fontweight="bold", va="center")
# ramp panel
rx = fig.add_axes([0.58, 0.1, 0.37, 0.24])
for d, lab, col, mkr in (("design_0077", "in78: inner 7.8°, outer 7.8°", FG2, "o"), ("design_0078", "in25: inner 2.5°, outer 7.8°", ACC, "s"),
                        ("design_0080", "OV18: inner 3°, outer 18°", AMB, "^")):
    ov_k = [g["actual_overlap_degrees"] for g in rep[d]]
    rx.plot(range(1, 29), ov_k, color=col, lw=2, marker=mkr, ms=4.2, label=lab, zorder=3)
rx.set_xlabel("Ring number (1 = innermost)", fontsize=10); rx.set_ylabel("Overlap (degrees)", fontsize=10)
style(rx); rx.set_ylim(0, 20); rx.legend(loc="lower right", fontsize=9, frameon=False)
rx.set_title("Overlap by ring: the inner rings ramp", fontsize=11.5, fontweight="bold", loc="left", pad=8)
fig.text(0.045, 0.035, "Numbers are the generator's own output for designs 0077, 0078 and 0080. The CFD never models the stretch itself: it builds a fixed opened shape\n"
         "(depth 0.3582 in per ring), so the overlap changes only the gap angles, not the depth.", fontsize=8.6, color=FG2, va="center")
save(fig, "fig14_overlap_schematic")
print("done")
