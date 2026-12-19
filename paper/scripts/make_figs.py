import sys, csv, math, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, "/home/user/kiragami_workflow/kirigami-optimizer")
from generator.pattern import resolve_params, compute_rings

OUT = "/home/user/kiragami_workflow/paper/figures/"
D = "/tmp/claude-0/s/829080553802/scratchpad/dump/"
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left"})

# trial-level drop data
trials = {}
for row in csv.reader(open(D + "master__Drop_trials.tsv"), delimiter="\t"):
    if len(row) > 11 and row[1].startswith("G") and row[11]:
        try: trials.setdefault(row[2], []).append(float(row[11]))
        except ValueError: pass

def ci(x):
    x = np.array(x); n = len(x); m = x.mean(); s = x.std(ddof=1)
    from scipy import stats
    return m, stats.t.ppf(0.975, n-1) * s / math.sqrt(n)

# ---------- Figure 1: pattern + drift ----------
fig, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.35), gridspec_kw={"width_ratios": [1, 1.9]})
p = resolve_params({"NUM_RINGS": 29, "CUTS_PER_RING": 5, "RING_SPACING_EXPONENT": 1.299,
    "RING_OVERLAP_FRACTION": 0.382, "INNER_RADIUS": 0.736, "INNER_OVERLAP_RATIO": 2.5/15})
_, arcs = compute_rings(p)
for r, s, e in arcs:
    t = np.radians(np.linspace(s, e, 40)); a.plot(r*np.cos(t), r*np.sin(t), color=INK, lw=0.45)
R = p["OUTER_RADIUS"]; t = np.linspace(0, 2*np.pi, 300)
a.plot(R*np.cos(t), R*np.sin(t), color=INK2, lw=0.8)
a.set_aspect("equal"); a.axis("off"); a.set_title("(a) design_0049 flat pattern")
a.plot([-R, -R+2], [-R-0.5]*2, color=INK, lw=1.2); a.text(-R+1, -R-1.15, "2 in", ha="center", fontsize=7, color=INK2)
kir = [34, 69, 54, 49, 48]; nyl = [143, 223, 363, 128, 130]
rng = np.random.default_rng(3)
for y, vals, c, lab in [(1, kir, BLUE, "Kirigami"), (0, nyl, ORANGE, "Conventional")]:
    jit = rng.uniform(-0.12, 0.12, len(vals))
    b.scatter(vals, y + jit, s=26, color=c, edgecolor="white", lw=1, zorder=3)
    m = np.mean(vals); b.plot([m, m], [y-0.28, y+0.28], color=INK, lw=2, zorder=4)
    b.text(m, y+0.34, f"mean {m:.1f} cm", ha="center", fontsize=7, color=INK)
b.set_yticks([0, 1]); b.set_yticklabels(["Conventional\n(48 cm)", "Kirigami\n(48 cm)"])
b.set_ylim(-0.55, 1.6); b.set_xlim(0, 400); b.set_xlabel("Horizontal drift from release point (cm)")
b.grid(axis="x", color=GRID, lw=0.6); b.set_axisbelow(True); b.spines["left"].set_visible(False); b.tick_params(axis="y", length=0)
b.set_title("(b) Drift, 8.72 m release, 100 g payload (n = 5 each)")
fig.tight_layout(); fig.savefig(OUT + "fig1_pattern_drift.png", dpi=300); plt.close(fig)

# ---------- Figure 2: geometry effects ----------
fig, axs = plt.subplots(1, 3, figsize=(6.5, 2.3), gridspec_kw={"width_ratios": [0.8, 1.1, 1.5]})
def series(ax, ids, xs, xlabel, title, color=BLUE, labels=None):
    for i, (d, x) in enumerate(zip(ids, xs)):
        m, h = ci(trials[d]); ax.errorbar(x, m, yerr=h, fmt="o", color=color, ms=5, capsize=2.5, lw=1.2, mec="white", mew=0.8)
        if labels: ax.annotate(labels[i], (x, m), xytext=(4, -3), textcoords="offset points", fontsize=6.5, color=INK2)
    ax.set_xlabel(xlabel); ax.set_title(title); ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
series(axs[0], ["GEO-039", "GEO-041", "GEO-040"], [0.69, 0.74, 1.11], "Inner cut radius (in)", "(a) Inner radius*")
axs[0].set_ylabel("Mean fall time (s)"); axs[0].set_xlim(0.6, 1.2)
series(axs[1], ["GEO-017", "GEO-016", "GEO-015", "GEO-014", "GEO-013"], [4, 6, 8, 10, 12], "Cuts per ring", "(b) Cuts per ring*")
axs[1].set_xticks([4, 6, 8, 10, 12])
ind = {"GEO-046": 7.5, "GEO-044": 7.8, "GEO-045": 8.1, "GEO-047": 12, "GEO-048": 18, "GEO-049": 26}
uni = {"GEO-052": 7.8, "GEO-053": 9, "GEO-054": 10, "GEO-055": 11, "GEO-056": 12, "GEO-057": 13}
for dct, c, lab in [(ind, BLUE, "Inner-overlap sweep"), (uni, ORANGE, "Uniform-overlap sweep")]:
    first = True
    for d, x in dct.items():
        m, h = ci(trials[d]) if len(trials[d]) > 2 else (np.mean(trials[d]), np.std(trials[d], ddof=1)*12.71/math.sqrt(2))
        axs[2].errorbar(x, m, yerr=h, fmt="o" if c == BLUE else "s", color=c, ms=4.5, capsize=2.5, lw=1.1, mec="white", mew=0.8, label=lab if first else None); first = False
m10 = np.mean(trials["GEO-043"]); axs[2].errorbar(7.8, m10, yerr=ci(trials["GEO-043"])[1], fmt="o", mfc="white", color=BLUE, ms=4.5, capsize=2.5, lw=1.1)
axs[2].annotate("in10 (inner 1.0°)", (7.8, m10), xytext=(6, -2), textcoords="offset points", fontsize=6.5, color=INK2)
axs[2].legend(frameon=False, fontsize=6.5, loc="upper right")
axs[2].set_xlabel("Outer ring overlap (°)"); axs[2].set_title("(c) Ring overlap, indoor 3.96 m*"); axs[2].grid(axis="y", color=GRID, lw=0.6)
for ax in axs: ax.set_ylim(0.6, 1.6)
fig.tight_layout(); fig.savefig(OUT + "fig2_geometry.png", dpi=300); plt.close(fig)

# ---------- Figure 3: CFD vs measured, Cd vs load ----------
fig, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.45))
indoor = {"in78": (0.715, 0.74), "in25": (0.715, 0.71), "OV12": (0.715, 0.66), "uni11": (0.717, 0.65), "OV18": (0.706, 0.50), "OV26": (0.698, 0.45)}
outdoor = {"0049": (0.731, 0.60), "0057": (0.715, 0.61), "0065": (0.687, 0.30)}
a.plot([0.25, 0.8], [0.25, 0.8], color=INK2, lw=0.8, ls="--"); a.text(0.745, 0.765, "1:1", color=INK2, fontsize=7)
for dct, c, mk, lab in [(indoor, BLUE, "o", "Indoor paper drops"), (outdoor, ORANGE, "s", "Outdoor paper drops")]:
    xs, ys = zip(*dct.values()); a.scatter(xs, ys, color=c, marker=mk, s=26, edgecolor="white", lw=0.8, label=lab, zorder=3)
for k in ["OV18", "OV26"]: a.annotate(k, indoor[k], xytext=(5, -3), textcoords="offset points", fontsize=6.5, color=INK2)
a.annotate("0065", outdoor["0065"], xytext=(5, -3), textcoords="offset points", fontsize=6.5, color=INK2)
a.scatter([0.731], [0.73], marker="*", s=90, color=INK, zorder=4, label="Nylon design_0049")
a.set_xlim(0.66, 0.76); a.set_ylim(0.25, 0.8); a.set_xlabel("CFD-predicted Cd"); a.set_ylabel("Drop-test Cd")
a.legend(frameon=False, fontsize=6.5, loc="lower right"); a.grid(color=GRID, lw=0.6); a.set_axisbelow(True)
a.set_title("(a) CFD vs. drop-test Cd")
W = [0.06762, 0.14014, 0.21266, 0.28518, 0.3577, 0.43066]; Cd = [0.80304, 0.78316, 0.69671, 0.65902, 0.67334, 0.63154]
T = [1.7833, 1.2233, 0.93667, 0.78667, 0.71, 0.62667]; E = [0.03, 0.04, 0.05, 0.03, 0.0, 0.05]
err = [2*c*e/t for c, e, t in zip(Cd, E, T)]
b.errorbar(W, Cd, yerr=err, fmt="o", color=BLUE, ms=5, capsize=2.5, lw=1.2, mec="white", mew=0.8)
z = np.polyfit(W, Cd, 1); xx = np.linspace(0.05, 0.45, 10); b.plot(xx, np.polyval(z, xx), color=INK2, lw=0.9, ls="--")
r = np.corrcoef(W, Cd)[0, 1]; b.text(0.25, 0.85, f"linear fit, r = {r:.2f}", fontsize=7, color=INK2)
b.set_xlabel("Suspended weight (N)"); b.set_ylabel("Cd"); b.set_ylim(0.5, 0.9); b.grid(color=GRID, lw=0.6); b.set_axisbelow(True)
b.set_title("(b) Cd vs. load (3.05 m, n = 3)")
fig.tight_layout(); fig.savefig(OUT + "fig3_cfd_load.png", dpi=300); plt.close(fig)
print("slope", z, "r", r)
for d in ["GEO-039","GEO-041","GEO-040","GEO-043","GEO-046","GEO-049"]: print(d, ci(trials[d]), len(trials[d]))
