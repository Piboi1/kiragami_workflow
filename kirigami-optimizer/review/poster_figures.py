"""Poster figures from the SimScale post-processing screenshots of designs 0002, 0057, 0049 and 0065.

Inputs (not in the repo):
  RAW   folder with the images extracted from the team's screenshot PDF (pdfimages -png) and map.json
  CFD   folder with the force-coefficient CSVs downloaded from SimScale (design_XXXX_force.csv or *_force.csv)
Every screenshot is rescaled and cropped so the four chutes have the same size and position. The colour bars are
redrawn from the pixels of the SimScale colour bar and labelled relative to each run's own inlet speed.
"""

import csv
import json
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from PIL import Image

RAW = Path(os.environ["POSTER_RAW"])
CFD = Path(os.environ["POSTER_CFD"])
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT.mkdir(parents=True, exist_ok=True)

for f in ("Regular", "Medium", "SemiBold", "Bold"):
    font_manager.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{f}.otf")
FG, FG2, LINE, ACC = "#1D1D1F", "#5B5B61", "#D2D2D7", "#0066CC"
plt.rcParams.update({"font.family": "Inter", "text.color": FG, "axes.labelcolor": FG2, "xtick.color": FG2,
                     "ytick.color": FG2, "axes.edgecolor": LINE, "figure.facecolor": "white", "savefig.facecolor": "white"})

M = json.load(open(RAW / "map.json"))
ORDER = [("0002", "Baseline"), ("0057", "Best chute"), ("0049", "Close second"), ("0065", "Worst chute")]
INLET = {"0002": 6.148, "0057": 5.180, "0049": 5.171, "0065": 5.204}  # m/s, from the run table
RHO = 1.196
Q = {k: 0.5 * RHO * v * v for k, v in INLET.items()}  # inlet dynamic pressure, Pa
KV, KP = 6.944 / 6.148, 25.11 / Q["0002"]  # legend maximum / inlet speed, legend maximum / dynamic pressure
PARAMS = {"0002": "30 rings, 8 cuts", "0057": "28 rings, 4 cuts", "0049": "29 rings, 5 cuts", "0065": "28 rings, 4 cuts"}
OVERLAP = {"0002": "16.0 / 14.0", "0057": "7.8 / 1.3", "0049": "11.5 / 1.9", "0065": "36.6 / 6.1"}  # outer / inner, deg
DROP = {"0002": None, "0057": "1.34 s", "0049": "1.33 s", "0065": "0.95 s"}
FINE = {"0002": "coarse mesh (4.5)", "0057": "fine mesh (6)", "0049": "fine mesh (6)", "0065": "fine mesh (6)"}


def load(key, kind):
    name = "new_0002_pressure" if (key == "0002" and kind == "pres") else M[key][kind]
    return Image.open(RAW / f"{name}.png").convert("RGB")


def crop(im, x0, y0, x1, y1, size):
    assert x0 >= 0 and y0 >= 0 and x1 <= im.width and y1 <= im.height, (x0, y0, x1, y1, im.size)
    return im.resize(size, Image.LANCZOS, box=(x0, y0, x1, y1))


# chute measurements in the screenshots: tip x, tip y, rim width (px)
VEL = {"0002": (996, 1189, 278), "0057": (1027, 1004, 178), "0049": (1044, 1151, 193), "0065": (1036, 1004, 155)}
PRES = {"0002": (965, 770, 245), "0057": (962, 629, 184), "0049": (1000, 700, 293), "0065": (951, 644, 222)}
APEX = {"0002": (1027, 862), "0057": (978, 833), "0049": (1000, 707), "0065": (1000, 811)}  # close-up views
BAR = {"0002": 383, "0057": 284, "0049": 349, "0065": 286}  # px for the 0.1 m scale bar
GEOM = {"0002": (486, 229, 1392), "0057": (567, 260, 1237), "0049": (428, 230, 1257), "0065": (471, 251, 1151)}  # x0, top, x1


def panels(kind):
    out = []
    for key, _ in ORDER:
        im = load(key, kind)
        if kind in ("vel", "pres"):
            tx, ty, w = (VEL if kind == "vel" else PRES)[key]
            wr, ax, top, bot = (200, 2.2, 3.9, 0.5) if kind == "vel" else (250, 1.7, 1.5, 1.1)
            out.append(crop(im, tx - ax * w, ty - top * w, tx + ax * w, ty + bot * w, (int(2 * ax * wr), int((top + bot) * wr))))
        elif kind == "close":
            ax_, ay_ = APEX[key]
            out.append(crop(im, ax_ - 850, ay_ - 700, ax_ + 850, ay_ + 330, (850, 515)))
        else:  # geometry: equal metres per pixel (3000 px/m), rim tops aligned
            x0, top, x1 = GEOM[key]
            s = 300.0 / BAR[key]  # output px per source px
            cx = (x0 + x1) / 2
            half, above, below = 0.15 / (0.1 / BAR[key]), 0.015 / (0.1 / BAR[key]), 0.305 / (0.1 / BAR[key])
            xa, xb = cx - half, cx + half
            ya, yb = top - above, top + below
            xa, xb = max(xa, 0), min(xb, im.width)
            ya, yb = max(ya, 0), min(yb, im.height)
            canvas = Image.new("RGB", (900, 960), im.getpixel((5, 5)))
            piece = im.resize((int((xb - xa) * s), int((yb - ya) * s)), Image.LANCZOS, box=(xa, ya, xb, yb))
            canvas.paste(piece, (int((xa - (cx - half)) * s), int((ya - (top - above)) * s)))
            out.append(canvas)
    return out


# colour map sampled from the SimScale colour bar
_bar = np.asarray(load("0002", "pres"))[1278, 738:1281, :] / 255.0
CMAP = ListedColormap(_bar)


def figure_row(fname, title, sub, ims, line2, cbar, foot, footers=None):
    wi, ml, gap = 11.0, 0.45, 0.18
    pw = (wi - 2 * ml - 3 * gap) / 4
    ph = pw * ims[0].height / ims[0].width
    top_h, head_h, bar_h = 1.15, 0.80, 1.0
    foot_lines = foot.count("\n") + 1
    foot_h = 0.30 + 0.19 * foot_lines
    cap_h = 0.72 if footers else 0.1
    hi = top_h + head_h + ph + cap_h + (bar_h if cbar else 0.2) + foot_h
    fig = plt.figure(figsize=(wi, hi))
    X = lambda x: x / wi
    Y = lambda y: 1 - y / hi
    fig.text(X(ml), Y(0.42), title, fontsize=20, fontweight="bold", va="center")
    fig.text(X(ml), Y(0.82), sub, fontsize=11, color=FG2, va="center", linespacing=1.4)
    y0 = top_h
    for i, ((key, role), im) in enumerate(zip(ORDER, ims)):
        x = ml + i * (pw + gap)
        fig.text(X(x), Y(y0 + 0.17), f"{role}  ·  {key}", fontsize=12.5, fontweight="bold", va="center")
        for j, ln in enumerate(line2[key]):
            fig.text(X(x), Y(y0 + 0.43 + 0.21 * j), ln, fontsize=9.5, color=FG2, va="center")
        ax = fig.add_axes([X(x), Y(y0 + head_h + ph), pw / wi, ph / hi])
        ax.imshow(np.asarray(im), aspect="auto")
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(LINE); s.set_linewidth(0.8)
        if footers:
            for j, ln in enumerate(footers[key]):
                fig.text(X(x), Y(y0 + head_h + ph + 0.2 + 0.23 * j), ln, fontsize=10, va="center", fontweight="medium" if j else "regular")
    yb = y0 + head_h + ph + cap_h
    if cbar:
        label, vmin, vmax, ticks = cbar
        bw = 5.6
        bx = (wi - bw) / 2
        fig.text(X(wi / 2), Y(yb + 0.18), label, fontsize=10.5, fontweight="medium", ha="center", va="center")
        cax = fig.add_axes([X(bx), Y(yb + 0.62), bw / wi, 0.2 / hi])
        cax.imshow(np.linspace(0, 1, 256)[None, :], aspect="auto", cmap=CMAP, extent=(vmin, vmax, 0, 1))
        cax.set_yticks([]); cax.set_xticks(ticks)
        cax.set_xticklabels([f"{t:.2f}".rstrip("0").rstrip(".") if abs(t) > 1e-9 else "0" for t in ticks], fontsize=9.5)
        cax.tick_params(length=3)
        for s in cax.spines.values():
            s.set_visible(False)
    fig.text(X(ml), Y(hi - foot_h + 0.25), foot, fontsize=8.8, color=FG2, va="top", linespacing=1.45)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{fname}.{ext}", dpi=300)
    plt.close(fig)


FLOW = "Air flows upward past the chute, as it does for a chute falling tip-first. Same size and position for all four."
MESHNOTE = ("Steady k-omega SST CFD, 500 iterations. Baseline 0002 was run at 6.15 m/s on the coarser mesh (fineness 4.5); the other three at\n"
            "about 5.2 m/s on the finer mesh (fineness 6). Colour ranges are set from each run's own inlet speed, so the four share one relative scale.")

# ---- figure 1: deployed geometry
figure_row("fig1_deployed_geometry", "The four chutes as simulated: the stretched, deployed shape",
           "The CFD uses the stretched shape from the measured hang depth, not the flat cut pattern. All four are drawn at the same scale.",
           panels("geo"), {k: (PARAMS[k], FINE[k]) for k, _ in ORDER}, None,
           "Overlap is outer / inner ring overlap in degrees. Drop times are the average of 5 trials, outdoor session (4.937 m timed distance).\n"
           "Scale: the four panels use the same metres per pixel (SimScale scale bar, 0.1 m).",
           footers={k: (f"Overlap {OVERLAP[k]}°", "Drop test " + (DROP[k] if DROP[k] else "not done")) for k, _ in ORDER})

# ---- figure 2: pressure
pt = [-KP, -KP / 2, 0, KP / 2, KP]
figure_row("fig2_pressure", "Pressure on a vertical slice through each chute", FLOW, panels("pres"),
           {k: (f"colour range ±{KP * Q[k]:.1f} Pa", f"inlet speed {INLET[k]:.2f} m/s") for k, _ in ORDER},
           ("Pressure relative to the surrounding air, in multiples of the inlet dynamic pressure (½ρU²)", -KP, KP, pt),
           "Pressure is gauge, 0 at the outlet. Red is pushed, blue is suction; the red spot is the stagnation point at the tip.\n" + MESHNOTE)

# ---- figure 3: velocity, wake
vt = [0, KV / 4, KV / 2, 3 * KV / 4, KV]
figure_row("fig3_velocity_wake", "Air speed behind each chute", FLOW, panels("vel"),
           {k: (f"colour range 0 to {KV * INLET[k]:.2f} m/s", f"inlet speed {INLET[k]:.2f} m/s") for k, _ in ORDER},
           ("Air speed in multiples of the inlet speed", 0, KV, vt),
           "Vertical slice through the centre of the flow domain. The slow cyan column above the chute is its wake.\n" + MESHNOTE)

# ---- figure 4: velocity, detail at the tip
figure_row("fig4_velocity_detail", "Air speed at the tip of each chute", FLOW.replace(" Same size and position for all four.", " Close-up views at nearly equal zoom."),
           panels("close"), {k: (f"colour range 0 to {KV * INLET[k]:.2f} m/s", f"inlet speed {INLET[k]:.2f} m/s") for k, _ in ORDER},
           ("Air speed in multiples of the inlet speed", 0, KV, vt),
           "Orange is the undisturbed air outside the chute. Blue and cyan, inside the canopy and just below the tip, is air slowed by the chute.\n" + MESHNOTE)

# ---- figure 5: Cd history
fig, ax = plt.subplots(figsize=(11, 5.6))
styles = {"0002": ("#5B5B61", (0, (1, 1.2))), "0057": (ACC, "-"), "0049": ("#4B41B0", (0, (5, 2))), "0065": ("#A82A1E", (0, (3, 1.5, 1, 1.5)))}
ends = {}
for key, role in ORDER:
    f = CFD / f"design_{key}_force.csv"
    if not f.exists():
        f = next(CFD.glob(f"design_{key}_*_force.csv"))
    rows = list(csv.reader(open(f)))[1:]
    it = np.array([float(r[0]) for r in rows]); cd = np.array([float(r[1]) for r in rows])
    fin = cd[int(len(cd) * 0.9):].mean()
    c, ls = styles[key]
    ax.plot(it, cd, color=c, ls=ls, lw=2.4)
    ends[key] = (fin, c, role)
ax.set_xlim(100, 500); ax.set_ylim(0.62, 0.78)
ax.set_xlabel("Solver iteration", fontsize=11); ax.set_ylabel("Drag coefficient Cd", fontsize=11)
ax.grid(color=LINE, lw=0.6); ax.tick_params(labelsize=10)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
# direct labels, spaced so they do not touch
order = sorted(ends.items(), key=lambda kv: kv[1][0])
ypos = {}
last = -1
for key, (fin, c, role) in order:
    y = max(fin, last + 0.0095) if last > 0 else fin
    ypos[key] = y; last = y
for key, (fin, c, role) in ends.items():
    ax.annotate(f"{role} {key}   {fin:.4f}", xy=(500, fin), xytext=(508, ypos[key]), textcoords="data", fontsize=11, fontweight="semibold",
                color=c if key != "0002" else FG2, va="center", annotation_clip=False,
                arrowprops=dict(arrowstyle="-", color=c, lw=1.0, shrinkA=0, shrinkB=2))
fig.subplots_adjust(left=0.08, right=0.76, top=0.80, bottom=0.18)
fig.text(0.045, 0.94, "All four CFD runs settled to a steady drag coefficient", fontsize=20, fontweight="bold", va="center")
fig.text(0.045, 0.875, "Cd at each solver iteration from iteration 100; the label is the average of the last 10%, the value used in the project.",
         fontsize=11, color=FG2, va="center")
fig.text(0.045, 0.03, "Baseline 0002 is on the coarser mesh and a higher inlet speed (6.15 m/s), so its Cd is not directly comparable with the other three.",
         fontsize=8.8, color=FG2, va="center")
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig5_cd_convergence.{ext}", dpi=300)
print("done", sorted(p.name for p in OUT.iterdir()))
