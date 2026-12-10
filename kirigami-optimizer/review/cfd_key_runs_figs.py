import csv, json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
S=os.environ["S"]; OUT="/home/user/kiragami_workflow/kirigami-optimizer/exports"
idx=json.load(open(S+"/cfd/index.json"))
BG,SURF,FG,FG2,LINE,ACC="#F5F5F7","#FFFFFF","#1D1D1F","#5B5B61","#D2D2D7","#0066CC"
plt.rcParams.update({"font.family":"DejaVu Sans","text.color":FG,"axes.labelcolor":FG2,"xtick.color":FG2,"ytick.color":FG2,
    "axes.edgecolor":LINE,"axes.facecolor":SURF,"figure.facecolor":BG,"savefig.facecolor":BG,"font.size":11})
story=[
 ("design_0057","Best real chute","Fell slowest in the drop tests (1.34 s). 28 rings, 4 cuts, overlap 7.8 / 1.3 deg."),
 ("design_0049","Close second, outlier","Drop tests 1.33 s. Highest Cd of the fine-mesh designs, and the repeat run (0066) agreed (0.739 with other solver start-up)."),
 ("design_0065","Worst real chute","Fell fastest in the drop tests (0.95 s). CFD put it last of the three tested and second lowest of all runs, but only 0.003 above 0055."),
 ("design_0023","Looked best: mesh error","Top Cd on the coarse mesh (0.786). Same shape on the fine mesh (0044) gave 0.711."),
 ("design_0044","0023 on the fine mesh","The fine-mesh repeat of 0023. The 9.6% drop is the mesh, not the geometry."),
 ("design_0005","Coarse-mesh runner-up","31 rings, 4 cuts, outer overlap 20 deg. High only because of the coarse mesh."),
 ("design_0055","Lowest Cd of all","32 rings, 7 cuts, overlap 7.25 / 1.2 deg."),
 ("design_0062","Highest overlap","Outer overlap 39 deg. Cd 0.700, in the middle of the pack: overlap did not move CFD drag."),
]
# ---------- figure 1: Cd histories
fig,axs=plt.subplots(2,4,figsize=(15,8.2),sharey=True,sharex=True)
fig.suptitle("Drag coefficient history of the eight most informative CFD runs",fontsize=17,fontweight="bold",x=0.03,ha="left",y=0.985)
fig.text(0.03,0.935,"Cd at each of the 500 solver iterations. The dashed line is the average over the last 10%, the value the project uses. Seven of the eight level off by iteration 250; 0005 is still creeping up.",fontsize=11.5,color=FG2,ha="left")
for ax,(name,head,why) in zip(axs.flat,story):
    rec=idx[name][0]; rows=list(csv.reader(open(f"{S}/cfd/{rec['tag']}_force.csv")))[1:]
    it=np.array([float(r[0]) for r in rows]); cd=np.array([float(r[1]) for r in rows])
    fin=cd[int(len(cd)*0.9):].mean()
    ax.plot(it,cd,color=ACC,lw=1.6)
    ax.axhline(fin,color=FG,lw=1.2,ls=(0,(5,3)))
    ax.set_title(f"{name.replace('design_','')}  {head}",fontsize=12,fontweight="bold",loc="left",pad=8)
    ax.text(0.97,0.06,f"Cd {fin:.4f}",transform=ax.transAxes,ha="right",va="bottom",fontsize=12,fontweight="bold",color=FG)
    ax.set_ylim(0.5,0.85); ax.grid(color=LINE,lw=0.6); 
    for s in ("top","right"): ax.spines[s].set_visible(False)
for ax in axs[1]: ax.set_xlabel("solver iteration",fontsize=11)
for ax in axs[:,0]: ax.set_ylabel("Cd",fontsize=11)
fig.tight_layout(rect=(0,0,1,0.92)); fig.savefig(OUT+"/cfd_key_runs_cd_history.png",dpi=160); plt.close(fig)
# ---------- figure 2: where the key runs sit among all finished runs
rows=list(csv.DictReader(open(OUT+"/all_runs.csv"))); fin=[r for r in rows if r["Cd"]]
fin.sort(key=lambda r:float(r["Cd"]))
key={n for n,_,_ in story}
fig,ax=plt.subplots(figsize=(11,9.6))
ys=np.arange(len(fin))
for y,r in zip(ys,fin):
    c=float(r["Cd"]); fine=r["mesh fineness"]=="6"; isk=r["design_id"] in key
    ax.scatter(c,y,s=95 if isk else 55,marker="D" if fine else "o",facecolor=ACC if fine else SURF,edgecolor=ACC if fine else FG2,lw=1.6,zorder=3)
    ax.text(0.6755,y,r["design_id"].replace("design_","")+(" (repeat of 0049)" if r["design_id"]=="design_0066" else ""),ha="right",va="center",fontsize=10.5,color=FG if isk else FG2,fontweight="bold" if isk else "normal")
    if isk: ax.text(c+0.004,y,f"{c:.3f}",va="center",fontsize=10.5,fontweight="bold",color=FG)
ax.set_yticks([]); ax.set_xlim(0.66,0.81); ax.set_ylim(-1,len(fin))
ax.set_xlabel("Cd from the CFD run",fontsize=11.5); ax.grid(axis="x",color=LINE,lw=.6)
for s in ("top","right","left"): ax.spines[s].set_visible(False)
ax.set_title(f"Where the key runs sit among all {len(fin)} finished runs",fontsize=17,fontweight="bold",loc="left",pad=34)
ax.text(0,1.025,"Diamonds are the fine mesh (fineness 6), circles the coarse mesh (4.5). Bold labels are the eight shown on the history page.",transform=ax.transAxes,fontsize=11,color=FG2)
fig.tight_layout(); fig.savefig(OUT+"/cfd_key_runs_ranking.png",dpi=160); plt.close(fig)
# ---------- links table
with open(OUT+"/cfd_key_runs.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["design","role","Cd","CPU h (mesh+solve)","why it matters","SimScale result page (opens the 3D view)"])
    for name,head,why in story:
        rec=idx[name][0]; w.writerow([name,head,f"{rec['cd']:.4f}",f"{rec['cpu']:.2f}",why,rec["workbench"]])
print(len(fin),"finished rows plotted")
