# Review of the kirigami Cd project

Reviewer notes, 2026-10-31. Nothing billed was run. Everything below comes from the ledger, `runs/*.json`, the CSV trace of design_0043, and two canopies I rebuilt locally
(design_0023, legacy and lattice). The scripts that produce the numbers are in `review/` (`ledger_checks.py`, `facet_stats.py`, `plan_view_solidity.py`).

## The short version

1. The CFD is probably **not predicting your real parachute**. At the CFD Cd the canopy would take about 1.7 s to fall your 4.9 m drop; your drop test took 1.32 s. The CFD drag is about 2.5x what the physical canopy produced.
2. The legacy Cds (0.73-0.79) and the one lattice Cd (0.69) differ by **12% on the same design**. That is bigger than the whole spread between designs (7.5%). Nobody has yet checked whether that is geometry or mesh. Until that is known, no ranking is trustworthy.
3. The optimizer currently has **one** training point (design_0043). It is not doing Bayesian optimisation; it is random sampling at 16 CPU h a sample.
4. The expensive part of the lattice build is very likely the tiny pin facets, and the experiment waiting for your clicks (flush pins) makes those facets **smaller**, so I expect it to fail. Don't spend your clicks on it.
5. The legacy build gives about 4.4 CPU h per valid design in the 27-32 ring band, the lattice about 17. That is 4x more data per CPU hour.

## 1. Where things are going wrong (ranked)

### 1. The CFD level disagrees with your own drop test by 2.5x (confidence: high that the gap exists; medium on the cause)
- Mass 23.8 g (20 g payload + canopy), weight 0.233 N. At the inlet speed the pipeline uses (5.19 m/s) the CFD drag is 0.60 N (Cd 0.786) or 0.53 N (lattice, Cd 0.69). Drag 2.3-2.6x the weight means this canopy would not fall at 5.2 m/s; it would settle near 3.2-3.5 m/s.
- Using the pipeline's own `velocity/estimator.py`: Cd 0.69 -> fall time 1.67 s; Cd 0.786 -> 1.75 s. Measured: 1.322 s (`config.VELOCITY.DROP_TEST_SEED`). Free fall alone would be 1.00 s.
- The "seed Cd 0.307" that sets every inlet speed comes from that one drop. It is a weak number: the drop is mostly acceleration, so +-0.05 s in timing moves Cd between 0.285 and 0.334 (about +-8%). It was also a different design (24 rings, overlap 10), outside the search band.
- Possible causes (I can't separate them from the files): the real canopy does not open into the modelled shape (the code's own comment says so, `velocity/estimator.py`); steady RANS over-predicts drag on this bluff body; the depth model is wrong (see 7); the drop timing is off.
- Why it matters: if the physical canopy behaves 2.5x differently from the model, the "best CFD design" may not be the best real design. Only a physical check can tell.

### 2. The legacy-vs-lattice 12% gap is unexplained, and it decides which results to trust (high)
- design_0023: legacy Cd 0.7863 (1.4 M cells, 58k boundary-layer prisms); lattice Cd 0.6907 (7.3 M cells, 415k prisms). Both settle cleanly (`design_0043_cd_trace_partial.csv`).
- The docs say the builds differ in thickness. I don't find that: median piece thickness is the same in both (rms 0.0075 in, i.e. 0.015 in), surface area is the same (111.7 vs 111.1 in^2). What does differ is the mesh (5x more cells, 7x more boundary-layer prisms) and the pins/cap.
- So the gap is either "the legacy mesh is too coarse and over-predicts Cd" or "the pins/cap really lower Cd". The first would mean all eight legacy Cds are mesh-limited. The cheapest test is in the recommended next step.
- There is no mesh-independence study at all (same design, two mesh sizes, same build). That is the standard first check in CFD and it is missing.

### 3. The optimizer is not optimising (high)
- `Ledger.geometry_method = "lattice"` filters the GP's training data to lattice results. Only design_0043 qualifies (`review/ledger_checks.py`). The eight legacy Cds train nothing; the baseline pair 0002/0013 has `x = null` so it would never train anyway.
- `N_INITIAL_POINTS = 20` means the first 20 samples are space-filling random anyway. At 16-17 CPU h that is 330 CPU h before the model ever sees data.
- Failures are dropped from training (`ARTIFACT_ERRORS`), so the optimizer keeps proposing designs in regions where the mesher fails. About half of the proposals in the band fail.

### 4. The 7.5% spread between designs is not resolved by the data (high)
- Seven distinct shapes have a Cd (0002 and 0013 are the same shape). Their Cds: 0.732, 0.736, 0.743 (mean of the pair), 0.746, 0.751, 0.781, 0.786. Standard deviation 2.9%.
- The only repeat on an identical mesh (0002 vs 0013, same 1,337,562 tets) differs by 2.9% (0.7327 vs 0.7537) just from solver start-up settings. A truly converged steady solution should not depend on that, so "flat in the last 10% of iterations" (window std 0.04%) is not proof of convergence. One pair is a small sample, but nobody has measured the noise better.
- The "best" design 0023 (0.786) is 0.6% above design 0005 (0.781). Not distinguishable.
- A simple predictor from the geometry (share of the plan-view disk blocked by ribbons) correlates with Cd (r = -0.73, n = 7: less blocked area, higher Cd) but its leave-one-out error is 2.7%, no better than guessing the mean (2.9%). It is a hint, not a result. (`review/plan_view_solidity.py`)

### 5. The 5x mesh cost: the pin facets are the best suspect, and the pending experiment goes the wrong way (medium-high)
- My facet statistics for the piece-block STLs of design_0023 (`review/facet_stats.py`):

| | legacy | lattice |
|---|---|---|
| pieces/faces in the import | 511 | 871 |
| triangles | 13.2 k | 30.2 k |
| shortest edge | 0.015 in | 0.0031 in |
| 1st percentile edge | 0.015 in | 0.0069 in |
| edges shorter than 0.01 in | 0% | 25% |

- The face count is about the same (SimScale reports ~950 for the legacy import and ~880 for the lattice), so "number of faces" is not the driver. The size of the smallest facets is: a quarter of the lattice edges are under 0.01 in, and the legacy build has none.
- Those short edges are the pin octagons: octagon edge = 0.765 x pin radius. Pin radius 0.9 t gave 0.0103 in edges; the "flush pins" change (0.6 t) gives 0.0069 in edges. **Smaller pin, smaller facets, so I expect the same or a bigger mesh**, not a smaller one. The pending batch `batch_20261031_164247` is therefore likely to repeat the 7 M-cell result.
- The earlier "small feature tolerance has no effect" test used 0.1 mm. The pin edges are 0.0069 in = 0.175 mm. The tolerance was below the feature size, so the test could not have worked. "Mesh settings do not help" is only established for the fineness slider and the physics toggles.
- Boundary layers off removes ~30% of cells (7.26 M -> 5.15 M), which leaves ~5 M cells that come from the geometry.

### 6. Hidden coupling: ring count is really a depth setting, and the depth is a guess (medium-high)
- With `VERTICAL_DROP = None`, depth = 0.3582 x (rings - 1), fitted on 4 measurements that all have 8 cuts, leave-one-out error 1.27 in (`config.DEPTH_MODEL`). The whole 27-32 ring band spans only 1.8 in of depth.
- 6 of the 9 valid Cds, including the "best" design 0023, are on an extrapolated depth (`depth_extrapolated: true`, cuts never measured). So the search over rings is partly a search over an uncertain depth, and the real printed canopy for 4-7 cuts may hang differently.

### 7. Smaller problems
- Inlet speed: 0002 and 0013 ran at 6.148 m/s, the other six at 5.19 m/s (+18%). The "anchored" velocity mode also makes each design's inlet speed depend on neighbouring results (in practice the ratio was 1.000, so it is harmless here, but it breaks reproducibility).
- Cd definition: consistent. Each run uses its own speed and its own projected area (71.9-73.5 in^2, +-1%), so within a build, Cd and drag force rank the same. Run 11 used a different area (50.27 in^2, Cd 1.087), so don't compare against that number without converting.
- SimScale's pre-run estimate was 5x too high for legacy (18.66 estimated, 3.5 used) and too low for lattice (13.65 estimated, 16.5 used). Skipping the gate was reasonable for legacy; for the lattice it would have predicted the cost correctly.

## 2. Questions from the brief, answered directly

**Is steady RANS appropriate?** For ranking close variants of one shape, it is a standard first choice, and the Cd traces are smooth and symmetric (Cl ~ 1e-4), so it settles. But it resolves differences of a few percent poorly, and the 12% build gap shows the answer still moves with the mesh. A transient solve would not cure the divergence (that follows the mesh, not the time scheme) and would cost several times more per design. Not recommended as a screening tool. At most use it later on the top two or three.

**Is it the thickness?** Partly, indirectly. The legacy shortest edge is exactly the thickness (0.015 in). The lattice edges are half that or less because of the pins. A sheet twice as thick would double every one of those feature sizes. My estimate (not measured) is 2-4x fewer cells. It changes the model, so Cd will shift; the user said the print thickness doesn't matter but the simulated one does. This needs one 1 CPU h mesh-check to know.

**Why 5x more cells on the lattice?** See 1.5: tiny pin facets (25% of edges under 0.01 in) and a cap with 0.003 in edges. Cheapest construction idea (untested): no pins; extend each ribbon end by at least one thickness into its neighbour so joins are blocks of material; cap as a flat disc one thickness thick; target: no edge below 0.015 in.

**Is the search sensible?** Not at the current cost per sample (see 1.3 and 1.4). A defensible "best design" claim needs: (a) a mesh-independence check on one design, (b) the noise level from 3-4 repeats, (c) the winner beating the runner-up by more than about 3x that noise, or a physical drop test confirming it.

## 3. Simpler or cheaper options (at most three)

### Option A: screen with the legacy build, confirm a few (recommended)
- Cost: about 100 CPU h for ~40 legacy attempts (the band gave 26.5 CPU h for 12 shapes = 2.2 CPU h per attempt, ~50% give a Cd), giving ~18 new Cds on top of the current 6 in the band. Plus ~13 CPU h for 4 repeats to measure noise. Then optionally the top 4 on the lattice build: 4 x 17 = 68 CPU h. Total ~110-185 CPU h of the ~700 left.
- Free first step: download the stored Cd traces of legacy runs (e.g. 0023) from SimScale and check Cd at 350 vs 500 iterations (design_0043's trace says 350 is within 0.1%, 300 within 0.2%). If the legacy traces agree, 350 iterations saves ~30% of the solve.
- Risks: the legacy mesh may be too coarse (decided by the recommended step); legacy fails the mesher or diverges for half the designs, so you only learn about the other half through the lattice.
- You do: the flow-volume clicks for each batch (~8-10 designs per sitting), and approve caps (3-5 CPU h per legacy design).

### Option B: make the lattice cheap, then use it for everything
- Cost: two mesh-only checks (~1 CPU h each): (1) pins/cap rebuilt so no edge is under 0.015 in; (2) the same at 0.03 in sheet thickness. Proceed only if a design meshes to 2.5 M cells or fewer (about 5 CPU h per design, ~100 designs in 500 CPU h).
- Risks: needs code changes in `solid/lattice_canopy.py` that I have not made; may still diverge on the one-body import; a thicker sheet changes Cd (acceptable only if you agree).
- You do: flow-volume clicks for each test geometry (2), approve ~2.5 CPU h.

### Option C: let your drop tests decide
- Cost: 0 CPU h. Print the top 3-5 shapes (the `export-print` command exists), drop each 10 times, compare. Also gives the one number the project lacks: how far the CFD is from reality (finding 1).
- Risks: print thickness and stiffness differ from the model; timing noise (use video).
- You do: print and drop.
- This can run in parallel with A or B.

## 4. Recommended next step (one sentence to approve)

> "Run design_0023 on its saved legacy flow volume at mesh fineness 6, 500 iterations, with a cap of 8 CPU h (skip SimScale's estimate gate), and don't run the flush-pin batch."

Why this one: it answers the question that decides everything (do the legacy Cds hold up on a finer mesh, or do they drift toward the lattice 0.69?). The legacy mesh at fineness 6 was about 2.2 M cells with a 4.6 CPU h run in earlier tests (design_0019), so 8 CPU h should be enough. It should need no new clicks because the flow volume is already saved; if SimScale no longer has it, I'll tell you rather than ask for clicks blindly. If Cd stays within about 2% of 0.786, Option A is justified and the lattice offset is geometry; if it moves toward 0.69, the legacy numbers need a finer mesh and the budget plan changes.

## 5. Claims in the existing docs I could not verify or think are wrong

1. "Divergence follows the mesh, not the geometry" (AGENT_HANDOFF 4): within the legacy runs it is only a partial fit (more flat tets predicts divergence with AUC 0.85; one converged run had 81 flat tets, diverged ones had 32-80). Shapes that diverged did so under every setting (the 23-ring shape: 6 attempts). Shape and mesh are confounded. What is solid: the same two shapes (0023, 0026) diverged on all 10 one-face clean/lattice runs, while 0023 converged on legacy and on the lattice piece-block import.
2. "Mesh settings did not change the cost" (AGENT_HANDOFF 6): the small-feature test (0.1 mm) was below the pin edge size (0.175 mm), so it proves nothing.
3. "Surface area and thickness equal the legacy canopy's": the area matches (111.7 vs 111.1 in^2) and the median piece thickness matches; I found no sign of thinner legacy ribbons. "Builds differ by thickness" is therefore an unproven explanation for the 12% Cd gap. Also note the legacy STL is not watertight and has 1,595 crossing triangle pairs, so its quoted volume (0.544 in^3) is not meaningful.
4. "The legacy build fails the mesher for about 1 in 4 designs" (config comment): 6 of 17 distinct legacy shapes (35%) failed the mesher and 4 more diverged. Only 7 of 17 gave a Cd. In the 27-32 band: 6 of 12.
5. "About 97 CPU h billed": the ledger sums to 96.7, but the mesh-only tests (about four at 0.8-0.9 CPU h, plus design_0044's 0.86) are not ledger records, so the real total is probably 100-101. Check SimScale's usage page.
6. "Flush pins may cut the mesh" (AGENT_HANDOFF open decision): see 1.5; I expect the opposite.
7. "Numerics alone shifted Cd by about 3%": confirmed for one pair on an identical mesh (+2.9%), n = 1.
8. design_0043 "settled": confirmed from the trace (drift 0.05% over iterations 350-400). The 400-iteration result is fine to use.
9. `runs/results.csv` (local mirror) still shows design_0043 as `failed` and has no row for design_0018; the ledger is correct.
10. The seed Cd 0.307 (every inlet speed rests on it) is from a single drop of a different design; its uncertainty is about +-8%.

## 6. Process: where CPU hours and time were lost

| What | CPU h | Comment |
|---|---|---|
| 23-ring/6-cut shape, 6 attempts (0007, 0012, 0014, 0017, 0019, 0020) | 23.1 | No Cd. 0020 alone burned 11.6 h (1400 iterations, fineness 6) on a shape that had already crashed 3 times. The runaway guard came afterwards. |
| "clean" build, 7 runs | 8.3 | All diverged; two were at fineness 6 with SimScale's own estimate at 45 CPU h. |
| Lattice one-face import, 4 runs (0036-0039) | 5.8 | All diverged; numerics and inlet speed were varied before checking mesh quality. |
| design_0042 cut by a 5 CPU h cap | 5.5 | SimScale's estimate was 13.65 before the run. Re-run as 0043 cost another 18.4 (cap overshoot of 2.5 h). One lattice Cd cost about 24 CPU h. |
| Mesh-only diagnostics that returned identical cell counts | ~4 (not in the ledger) | Including the tolerance test below the feature size. |

Free checks that should have come first:
1. A facet-size histogram of both builds (took me minutes locally); it predicts the mesh-size gap.
2. Reading SimScale's own estimate before the 5 CPU h runs, and checking it against the 13.65 the lattice then used.
3. Treating "same shape, many settings, always diverges" as shape-bound before spending a fourth and fifth run on it.
4. One change at a time on the same saved flow volume, with the change size checked against the feature size.
5. A mesh-independence check before building a 150-sample optimizer on top of the first working run.
6. Comparing the first CFD force against your drop-test weight balance (0.53-0.60 N vs 0.233 N), which needs no CPU at all.

## 7. Addendum: the approved test ran (design_0044 = design_0023 at fineness 6)

Run `batch_20261028_032516_03` redone on its saved legacy flow volume. Same shape, same inlet speed (5.187 m/s), same 500 iterations; only the mesh fineness changed (4.5 -> 6). Record: `review/design_0044_fineness6_record.json`.

| | fineness 4.5 (design_0023) | fineness 6 (design_0044) | lattice, 7.3 M cells (design_0043) |
|---|---|---|---|
| Cd | 0.7863 | **0.7111** | 0.6907 |
| cells | ~1.4 M | ~2.35 M (1.73 M tets, 0.53 M hexes, 83 k prisms) | 7.3 M |
| flat tets (> 88 deg) | 1 | 0 | 583 |
| CPU h | 2.9 | 6.4 (0.17 mesh + 6.25 solve) | 17.5 |
| settling | drift 0.12% | noise 0.03%, drift 0.08% | drift 0.07% |

What it means:
- **The legacy Cds are mesh-dependent by about 10%.** A 1.7x finer mesh moved Cd by -9.6%, with no divergence and a cleaner mesh (0 flat tets). The solver was well settled in both, so "settled" does not mean "mesh-converged".
- **That explains most of the 12% legacy-vs-lattice gap** (finding 2). On a finer mesh the legacy build lands within 2.9% of the lattice value (0.711 vs 0.691), which is about the numerics noise. The "builds differ in thickness/pins" explanation is not needed; I now think the lattice and legacy builds give nearly the same physics and the legacy 4.5 mesh was too coarse. (Medium confidence: one design, one refinement step.)
- **0.711 is probably not mesh-converged either**: going 4.5 -> 6 changed Cd by 10%. A third level (fineness 7.5, roughly 3.5 M cells, estimate 10-12 CPU h) would show whether it levels off near 0.70.
- **The ranking of the eight legacy designs is now unproven.** If the mesh error is a similar +10% for every design, the order holds; if it depends on shape (denser or finer-ribbon designs lose more), it may not. This was the open risk in Option A.
- **Cost:** a legacy design at fineness 6 is ~6.4 CPU h versus ~17 for the lattice, so it is still ~2.7x cheaper per design, but about twice the 3 CPU h assumed in Option A. Total ledger now ~103 CPU h.

Updated recommendation (replaces section 4):
> "Run design_0028 (the lowest legacy Cd, 0.7316) at fineness 6, same settings, cap 8 CPU h."

If 0028 drops by about the same ~10% (to ~0.66), the legacy ordering survives mesh refinement and Option A should be done at fineness 6 (about 6.4 CPU h per design: roughly 25 shapes for ~200 CPU h). If it drops by a clearly different amount, the Cd values are not rankable at this mesh, and the better plan is Option B (fix the lattice cost) or Option C (physical drops). Do not run the 4.5-fineness screening of Option A as written.

## 8. Addendum: design_0028 at fineness 6 (design_0045) - the ranking does not survive

Same procedure as section 7 (saved legacy flow volume, inlet 5.186 m/s, 500 iterations, cap 8 CPU h). It ran all 500 iterations and billed 7.79 CPU h (0.44 mesh + 7.35 solve). Record: `review/design_0045_fineness6_record.json`.

| design | Cd at fineness 4.5 | Cd at fineness 6 | change | cells 4.5 -> 6 |
|---|---|---|---|---|
| 0023 (29 rings, 6 cuts) | 0.7863 | 0.7111 | **-9.6%** | 1.40 M -> 2.35 M |
| 0028 (32 rings, 8 cuts) | 0.7316 | 0.7021 | **-4.0%** | 1.69 M -> 2.69 M |
| gap between them | 0.055 (7.5%) | **0.009 (1.3%)** | | |

- Both runs settled cleanly (drift 0.06-0.08%), 0-5 flat tets, no divergence.
- The mesh error is **shape dependent** (10% for one design, 4% for the other). So the pre-agreed test came out the "different amount" way: the legacy fineness-4.5 Cds cannot be ranked.
- On the finer mesh the two designs, which were the best and the worst legacy results, differ by 1.3%, below the ~3% numerics noise. The 7.5% design-to-design spread that the whole search rests on is mostly a coarse-mesh effect. After refinement, differences between designs may be 1-2% or less. This is two designs only, so I'd call it likely, not proven.
- The lattice value for 0023 (0.691, 7.3 M cells) sits close to the legacy fineness-6 value (0.711), which fits the picture of Cds drifting down toward a common level near 0.69-0.70 as the mesh gets finer.

Updated recommendation (replaces sections 4 and 7's):
1. **Stop spending CPU hours on screening.** At the mesh sizes affordable (6-7 CPU h per design) CFD does not separate these designs, and the finer meshes that might cost 15+ CPU h each, so Option A is dead and Option B only helps if differences are bigger than the mesh noise.
2. **Go to Option C**: print designs 0023 and 0028 (the old best and worst) plus one or two very different shapes, and drop-test them. That tests, for free, whether the design space matters at all, and it addresses the 2.5x CFD-vs-drop-test gap (finding 1).
3. If you still want one more CFD data point: design_0023 at fineness 7.5 (my estimate 10-12 CPU h, cap 14) to see whether Cd levels off near 0.70. I would not run it before the drop tests.
Ledger total is now about 111 CPU h of the 800.

## 9. Addendum: the 10-design screening batch at fineness 6 (batch_20261101_012513)

Legacy build, fineness 6, 500 iterations, cap 8 CPU h per design. Data: `review/fineness6_results.csv`. The batch itself used about 52 CPU h; the ledger total is now about 164 CPU h of 800.

| design | rings | cuts | exp | overlap | r_in | Cd | CPU h |
|---|---|---|---|---|---|---|---|
| 0049 | 29 | 5 | 1.30 | 0.38 | 0.74 | **0.7312** | 6.6 |
| 0044 (= 0023) | 29 | 6 | 1.30 | 0.38 | 0.74 | 0.7111 | 6.4 |
| 0052 | 28 | 5 | 1.21 | 0.62 | 0.95 | 0.7053 | 7.5 |
| 0050 | 30 | 7 | 1.43 | 0.56 | 0.72 | 0.7040 | 6.9 |
| 0045 (= 0028) | 32 | 8 | 1.42 | 0.84 | 0.60 | 0.7021 | 7.8 |
| 0053 | 28 | 5 | 1.00 | 0.80 | 0.51 | 0.6961 | 6.2 |
| 0047 | 32 | 6 | 1.49 | 0.92 | 1.09 | 0.6895 | 7.2 |
| 0046 | 29 | 4 | 1.41 | 0.72 | 0.67 | 0.6878 | 6.2 |
| 0055 | 32 | 7 | 1.16 | 0.37 | 1.25 | 0.6837 | 6.8 |
| 0048, 0051 | | | | | | mesher failed | 0 |
| 0054 | 30 | 5 | 1.09 | 0.99 | 0.55 | solver diverged | 5.5 |

- **Yield:** 9 of 12 attempts gave a Cd (75%), at 6.2-7.8 CPU h each. The sliver screen removes most mesher failures before they cost anything; the two that got through cost 0, the one divergence cost 5.5 CPU h.
- **Spread:** 0.684-0.731 (6.8% from lowest to highest, standard deviation 2.1%). This passes the pre-agreed test only narrowly: it is driven by one pair. Seven of the nine sit in a 0.684-0.711 band that is inside the ~3% numerics noise, so those seven cannot be ranked.
- **The one signal:** the two highest results (0049: 0.731 and 0044: 0.711) are neighbours. They share rings 29, exponent 1.30, overlap 0.38, inner radius 0.74 and differ only in cuts (5 vs 6). A neighbouring pair both coming out on top is more convincing than one lucky run. Low overlap (0.37-0.38) is the common feature of the top pair, but design 0055 also has 0.37 overlap and is the lowest, so overlap alone does not explain it.
- **Parameter trends** (n = 9, weak): fewer rings, lower overlap and smaller inner radius each correlate with higher Cd (r about -0.4); cuts and spacing exponent show nothing. Nine points cannot support more than hints.
- **Caveats unchanged:** the CFD level is still about 2.5x the drop-test drag (finding 1), and one run per design means the 3% numerics noise is not averaged out. 0049's Cd drift was 0.3% (the others 0.02-0.09%), still acceptable.

Conclusion: a search is justified but should be local and cautious. The GP now has 9 same-fineness training points. Note that `propose_points` still uses `N_INITIAL_POINTS = 20`, so it would keep proposing space-filling points until 20 results exist; lower it to about 9 to get model-driven proposals.

## 10. Addendum: second screening batch (model-driven) and the combined fineness-6 picture

Batch `batch_20261101_163242`: 10 designs proposed by the GP from the first nine results (`N_INITIAL_POINTS` 9, so proposals were model-driven). Seven gave a Cd, three failed (two mesher failures and one solver crash: 0058, 3.8 CPU h). Batch cost 45.1 CPU h. Ledger total about 209 CPU h of 800. Data: `review/fineness6_results.csv`.

| design | rings | cuts | exp | overlap | r_in | Cd |
|---|---|---|---|---|---|---|
| 0057 | 28 | 4 | 1.19 | 0.20 | 0.69 | 0.7154 |
| 0064 | 29 | 8 | 1.27 | 1.00 | 0.53 | 0.7096 |
| 0061 | 27 | 5 | 1.14 | 0.48 | 0.69 | 0.7081 |
| 0060 | 27 | 4 | 0.87 | 0.51 | 0.50 | 0.7003 |
| 0062 | 28 | 4 | 0.93 | 1.00 | 0.72 | 0.6999 |
| 0063 | 27 | 4 | 1.08 | 0.27 | 1.18 | 0.6958 |
| 0065 | 28 | 4 | 1.12 | 0.94 | 1.11 | 0.6867 |

All 16 valid fineness-6 results together: mean 0.7017, standard deviation 1.7%, range 0.684-0.731.

- **The search found nothing better.** No model-proposed design beat design_0049 (0.7312). The best new one is 0.7154. The model-driven batch landed in the same 0.69-0.71 band as the space-filling one.
- **The design space is nearly flat in this model.** 15 of 16 results lie within 0.684-0.715, a 4.5% range, and the run-to-run numerics noise measured earlier is ~3%. Parameter correlations with Cd are weak (inner radius r = -0.47, overlap r = -0.36, rings r = -0.25, cuts and exponent about 0). The overlap-0.20 and overlap-1.00 designs score alike (0.715 and 0.710), which contradicts a simple "less overlap is better" story.
- **Only 0049 stands out** (+4.2% above the mean, about 2.4 standard deviations), and it has the largest Cd drift of the set (0.3% vs 0.02-0.11%). Its neighbour 0044 (same shape with 6 cuts) is only +1.3% above the mean, so the "neighbouring pair on top" signal from section 9 was weaker than I said. 0049 is a candidate, not a result, until it is repeated.
- **Cost of finding this out:** 112 CPU h at fineness 6 for 16 valid Cds. More batches of the same kind would most likely return more numbers in the same band.

Recommended next steps (cheapest first):
1. **Repeat 0049** with a different numerics path (e.g. potential-flow init, `--robust-numerics`, cap 8 CPU h). If it lands near 0.70 it was noise; if it stays near 0.73 it is a real outlier. About 7 CPU h.
2. **Drop-test three printed designs** (0049, 0057, and a typical one such as 0065). 0 CPU h; this is the only check that says whether the CFD differences mean anything on the real canopy, and it addresses the 2.5x drag gap from finding 1.
3. Only if 1 and 2 show real differences: another model-driven batch (about 55 CPU h per 10 designs).

## 11. Addendum: repeat of design_0049 with robust numerics (design_0066)

Same shape, same saved flow volume, same mesh fineness (6) and inlet speed (5.171 m/s); only the solver start changed (potential-flow initialisation, relaxation p 0.2 / U 0.5). 6.4 CPU h; ledger total about 215 CPU h.

| run | numerics | Cd | last-10% noise | drift |
|---|---|---|---|---|
| design_0049 | default | 0.7312 | 0.08% | +0.30% |
| design_0066 | robust | **0.7392** | 0.16% | -0.16% |

- **0049 is a real outlier in this CFD model.** The repeat agrees within 1.1% and is slightly higher. Both values are 4-5% above the mean of the other 15 designs (0.700), while those 15 have a standard deviation of about 1.4%. The large drift in the first run did not mean it was unconverged.
- **The robust numerics push Cd up.** The same switch raised design_0013 vs design_0002 by 2.9% on an identical mesh (section 2) and 0049 by 1.1% here. So robust-numerics Cds must not be compared with default-numerics ones; compare 0049 default (0.7312) with the population, which still puts it on top. Bookkeeping note: the ledger filter only checks fineness, so design_0066 now also trains the optimizer as a second point at the same x; it is harmless for a proposal batch but should be excluded from any quoted statistics.
- **What it still does not tell us:** whether the real canopy behaves like this (finding 1: the CFD drag is ~2.5x the drop-test drag), and what in the shape makes it better. Its closest neighbour (0044, same shape with 6 cuts) is only +1.3% above the mean, so the effect may be tied to 5 cuts with this ring/overlap/inner-radius combination, or may be a narrow sweet spot.

Next step options:
1. **Drop-test 0049 against 0057 and 0065** (0 CPU h). Tells whether the CFD ranking means anything physically.
2. **A small local batch around 0049** (about 6 designs, ~40 CPU h): vary overlap, exponent and inner radius by modest steps at 5 cuts, to see if the high Cd is a sweet spot or a plateau.

## 12. Addendum: first physical drop tests of the bottom two sheet rows (2026-11-03)

Source: the "geo testing" tab of the team spreadsheet (5 trials each, 4.937 m drop). Equivalent Cd comes from the pipeline's own fall-from-rest model (23.8 g, 75 in^2 reference).

| design | avg time | std | equivalent Cd |
|---|---|---|---|
| 24-10 (24 rings, overlap 10) | 1.322 s | 0.049 | 0.31 |
| 4cpr 31 r (new) | 1.154 s | 0.101 | 0.15 |
| 6 cpr 24 r (new) | 1.144 s | 0.090 | 0.14 |
| 24-14 (24 rings, overlap 14) | 1.150 s | 0.023 | 0.14 |
| CFD (Cd 0.70-0.74) would give | 1.69-1.73 s | | 0.70-0.74 |

- The new pair differ by **0.010 s** (not 0.001 s). With 5 trials each the standard error of the difference is 0.060 s, which is about +-40% in Cd. The test can only say "similar"; it could not have detected a difference of the size the CFD predicts (1-4%). It neither confirms nor refutes the CFD.
- The two rows are not designs from the CFD batches (one is 24 rings, outside the 27-32 band), so this is not a check of the CFD predictions.
- The strongest physical signal in the sheet is 24-10 (1.322 s) against 24-14 (1.150 s): same rings and spacing, overlap 10 vs 14 degrees, 0.172 s apart = about 7 standard errors. The CFD screening never covered 24 rings, and its overlap parameter is a fraction rather than degrees.
- Measured Cds (0.14-0.31) are 2.3-5x below the CFD's 0.70.
- Short drops resolve Cd poorly (about 7% Cd per 0.01 s near 1.15 s, because the canopy never reaches terminal speed in 1.0-1.3 s).

## 13. Correction to sections 1 and 12: the drop times are timed at terminal speed

The team clarified that the sheet's times start after about 2 s of falling, so the canopy is already at terminal speed. Sections 1 and 12 assumed a fall from rest over the whole 4.937 m, which wrongly inflated the speed and made the measured Cd look 2.5-5x too low. Assuming the timed distance is 4.937 m (not yet confirmed), speed = 4.937 / time and Cd = 2 m g / (rho v^2 A):

| design | time | speed | Cd |
|---|---|---|---|
| 24-10 | 1.322 s | 3.73 m/s | 0.58 |
| 24-14 | 1.150 s | 4.29 m/s | 0.44 |
| 4cpr 31 r | 1.154 s | 4.28 m/s | 0.44 |
| 6 cpr 24 r | 1.144 s | 4.32 m/s | 0.43 |
| many rings (30 r) | 1.258 s | 3.92 m/s | 0.52 |
| CFD (Cd 0.70-0.74) would give | 1.45-1.50 s | | 0.70-0.74 |

- The CFD overshoots the drag by about 20-60% (equivalent drop time 1.45-1.50 s vs measured 1.14-1.32 s), not 2.5x. Finding 1 is therefore much milder than written; the remaining gap is plausibly the canopy not opening exactly like the model.
- Resolution is better than I said: about 1.7% in Cd per 0.01 s. The new pair (1.154 vs 1.144 s) is still not distinguishable (difference of the means 0.010 s, standard error of the difference 0.06 s), so "similar" is the only conclusion; it is consistent with, but too coarse to confirm, a 1-4% CFD difference.
- 24-10 vs 24-14 (0.172 s, about 7 standard errors, 26% in Cd) is real.
- Consequence for the code: `DROP_TEST_CORRECT_FOR_ACCELERATION` should be False for these tests. The seed Cd would become about 0.58 and the inlet speeds about 3.7 m/s instead of 5.19 m/s. Left unchanged for now so the 20+ existing CFD results stay comparable.
- Open caveat: the depth model ignores overlap, but measured depths show it matters (two 30-ring chutes hang 9.19 in and 10.62 in with different overlaps). The CFD pair is prepared with the model's depth for 24 rings (about 8.2 in, identical for both), so any depth difference between the real 24-10 and 24-14 chutes is not represented.

## 14. Addendum: third batch (batch_20261103_221441) and what the model predicts

Ten more model-proposed designs at fineness 6, default numerics. Six gave a Cd, four failed in the mesher (cost 0). Batch cost 42.0 CPU h; ledger total about 257 CPU h of 800. Data: `review/fineness6_results.csv`.

| design | rings | cuts | exp | overlap | r_in | Cd |
|---|---|---|---|---|---|---|
| 0071 | 27 | 7 | 0.88 | 1.00 | 0.51 | 0.7017 |
| 0069 | 28 | 5 | 1.38 | 0.32 | 0.94 | 0.7015 |
| 0067 | 31 | 4 | 1.18 | 0.31 | 1.01 | 0.7009 |
| 0070 | 32 | 8 | 1.36 | 0.48 | 0.89 | 0.7008 |
| 0074 | 32 | 7 | 1.08 | 0.83 | 0.50 | 0.6987 |
| 0075 | 29 | 7 | 1.23 | 0.94 | 0.87 | 0.6970 |

- **The six new Cds span 0.697-0.7017, under 1%**, although the designs differ widely (4-8 cuts, overlap 0.31-1.00, inner radius 0.5-1.0). That is tighter than the numerics noise and tighter than the earlier batches. With 22 valid results (excluding 0066): mean 0.7012, standard deviation 1.5%; without 0049, mean 0.6998, standard deviation 1.2%. 0049 (0.7312) is +4.5% above that mean and is still the only outlier.
- **Hypothesis (medium confidence):** in this rigid-geometry model the honeycomb acts nearly like a closed cup of fixed diameter and depth, so Cd is about 0.70 whatever the cut/overlap pattern; the larger scatter in earlier batches would then be mostly mesh and numerics noise. The physical drop tests show large differences (24-10 vs 24-14: about 26% in Cd) that a rigid model cannot produce, which suggests the real difference comes from how the canopy opens and hangs (depth and shape in flight), not from the rigid pattern.
- **What the optimizer's model predicts.** Gaussian process on 22 points (Matern, fitted noise level high). Highest predicted Cd: **5 cuts, overlap 0.38, inner radius about 0.71-0.73, rings 29-31**, predicted 0.722 +- 0.006. Rings and spacing exponent have no influence (fitted length scales at their limit). This is simply the neighbourhood of 0049 (0049 itself: 0.7312 observed, 0.7115 predicted when left out). The peak rests on two points sharing overlap 0.38 and inner radius 0.74 (0044: 0.711, 0049: 0.731).
- **The model has no real predictive skill.** Leave-one-out R-squared is -0.19: predicting each held-out design with the model is slightly worse than predicting the average. Its "best design" is a restatement of 0049, not an independent forecast.
- **Conclusion:** CFD says 0049's shape (29 rings, 5 cuts, spacing 1.30, overlap 0.38, inner radius 0.74) is the best found, with 0057 (0.7154) the runner-up of the second batch and 0065 (0.6867) near the bottom, so 0049 vs 0065 is the CFD's widest-spread pair for the drop test (about 7%).

## 15. Addendum: drop tests of 0049, 0057 and 0065 (reported 2026-11-16) and the ranking bug

Physical result (from the team; times are in their sheet): **0057 best, 0049 close behind, 0065 by far the worst of everything tested so far.**

| design | CFD Cd (fineness 6) | CFD order | physical order |
|---|---|---|---|
| 0049 | 0.7312 | 1 | 2 (close behind 0057) |
| 0057 | 0.7154 | 2 | 1 |
| 0065 | 0.6867 | 3 | 3, far behind |

- The CFD got the clear call right: the lowest-Cd design was by far the worst chute. The top two are 2% apart in the CFD (inside its ~1.5-3% noise) and "close" in the drops, so their swap is not a contradiction. This is the first physical evidence that the CFD ranks something correctly, but with three designs it is weak evidence (6 possible orderings).
- Not yet compared: the physical best from the earlier tests (24-10, 1.322 s), because it was not dropped in the same session. "Better than the earlier tests" needs 24-10 (or whichever earlier chute) as a same-session control.

**Why design_0023 ranked first in the sheet's `results` tab.** `sheets/results.py` ranked only runs whose settings equal a hard-coded `DEFAULT_SETTINGS = "fineness 4.5; 500 it; default numerics"`. After the switch to fineness 6 (sections 7-8) that constant was never updated, so every fineness-6 run, including 0049 and 0057, was filed under "different settings: not comparable", and the ranked list consisted of the old coarse-mesh runs, with 0023 (0.7863) at the top. At fineness 6 the same design is 0.7111 (design_0044), 3rd of the 22 like-for-like results. Fixed: the comparable group now follows `config.SIMSCALE`, coarse-mesh runs sit in a separate section labelled "Cd runs 4-10% too high", and `exports/all_runs.csv` / `all_runs.xlsx` (script `review/export_all_runs.py`) hold every run with build, mesh and numerics columns plus a like-for-like ranking tab. The Google Sheet's `results` tab has not been regenerated yet.

## 16. Addendum: drop-test times of 0057, 0049 and 0065, results tab regenerated (2026-11-16)

Raw trials are in `data/drop_tests.csv`; the Google Sheet `results` tab was regenerated from the ledger and now has the corrected ranking plus two drop-test columns.

| design | trials (s) | mean | std | standard error | speed (m/s)* | Cd equivalent* | CFD Cd | physical / CFD |
|---|---|---|---|---|---|---|---|---|
| 0057 (0.69 in, 4 cuts, 28 rings) | 1.42 1.19 1.21 1.53 1.36 | 1.342 | 0.143 | 0.064 | 3.68 | 0.60 | 0.715 | 0.83 |
| 0049 (0.74 in, 5 cuts, 29 rings) | 1.29 1.40 1.25 1.41 1.32 | 1.334 | 0.069 | 0.031 | 3.70 | 0.59 | 0.731 | 0.81 |
| 0065 (1.11 in, 4 cuts, 28 rings) | 1.02 0.92 0.90 1.07 0.82 | 0.946 | 0.099 | 0.044 | 5.22 | 0.30 | 0.687 | 0.43 |
| 24-10 (earlier best, other session) | | 1.322 | 0.049 | 0.022 | 3.73 | 0.58 | | |

\* assumes the timed distance is 4.937 m at terminal speed (section 13); the distance is not yet confirmed.

- **0057 vs 0049:** difference 0.008 s, standard error 0.071 s. A tie. The CFD's 2% gap between them is also inside its noise.
- **Both vs 0065:** 0.39-0.40 s, 5-7 standard errors. Real, and the CFD did put 0065 last.
- **Both vs the earlier best 24-10:** +0.020 s (0057) and +0.012 s (0049) against standard errors of 0.04-0.07 s, i.e. about 0.3 standard errors. They match 24-10, they do not beat it. Their means are the highest in the team sheet, but by far less than the noise, and 24-10 was measured in another session.
- **The CFD gets the order but not the size.** Its spread across the three is 6% (0.687-0.731); the physical Cd equivalent spreads by a factor of 2 (0.30-0.60). 0065 is the outlier: the CFD says 0.687, the drops say about 0.30 (43%). Its 36.6 deg outer overlap with a 1.11 in inner radius is the most extreme shape the search proposed; a rigid model probably misses what the real sheet does there.
- A single trial's scatter for 0057 (std 0.143 s) is about 10% in time, so 5 trials resolve about +-10% in Cd (one standard error). Separating 0057, 0049 and 24-10 needs about 10-15 trials each in one session.

## 17. Addendum: overlap vs drop time, and predictions for further contenders (no sims run)

Mean overlap is the average of `actual_overlap_degrees` over all rings in the generator report. Physical results (terminal-speed drop times) of the five designs with known generator settings:

| design | mean overlap | outer overlap | cuts | rings | inner radius | drop time |
|---|---|---|---|---|---|---|
| 0057 | 7.2 deg | 7.8 | 4 | 28 | 0.69 | 1.342 s |
| 24-10 | 10.2 | 13.1 | 8 | 24 | 0.75 | 1.322 s |
| 0049 | 10.6 | 11.5 | 5 | 29 | 0.74 | 1.334 s |
| 24-14 | 14.0 | 14.0 | 8 | 24 | 0.75 | 1.150 s |
| 0065 | 33.8 | 36.5 | 4 | 28 | 1.11 | 0.946 s |

- Drop time falls with mean overlap (correlation -0.95, n = 5, three different design families): flat at about 1.32-1.34 s for 7-11 deg, then 1.15 s at 14 deg and 0.95 s at 34 deg. The CFD shows no such trend (its Cd is flat over overlap fraction 0.2-1.0), so this is a physical effect the rigid model does not capture.
- Caveats: five points; overlap is confounded with inner radius (0065 has both the largest overlap and the largest inner radius) and with cuts/rings; the 24-ring chutes come from another session.
- Prediction: designs with mean overlap up to about 11 deg should tie the current best (about 1.30-1.35 s); designs above about 12-13 deg should lose time (about 1.15-1.25 s at 13-14 deg, 1.0-1.1 s at 17-24 deg). Nothing in the data points to a region clearly above about 1.35-1.40 s, a gain smaller than 5-trial noise.
- Already-simulated shapes worth a physical test (mean overlap, inner radius): 0044 (8.5 deg, 0.74, 6 cuts), 0069 (8.9 deg, 0.94, 5 cuts), 0063 (9.7 deg, 1.18, 4 cuts; separates inner radius from overlap, because 0065 had both).

## 18. Correction to section 17: the overlap trend does not hold across the whole drop-test sheet

Section 17 reported a correlation of -0.95 between overlap and drop time over five designs. Adding the 23 older rows of the `geo testing` tab that have an overlap range (outer overlap taken from the range; values transcribed from a screenshot, so approximate):

| set | n | correlation (outer overlap vs time) |
|---|---|---|
| the five designs (24-10, 24-14, 0057, 0049, 0065) | 5 | -0.94 |
| older sheet rows only | 23 | -0.02 |
| everything | 28 | -0.46 |
| everything except 0065 | 27 | -0.30 |

- Older chutes with outer overlap of 14 deg or less average 1.13 s (range 1.04-1.25), well below the 1.33 s of the three newest low-overlap chutes (0057, 0049, 24-10). Overlap alone does not explain why those three are about 0.2 s faster-falling-slower than older chutes with similar overlap.
- Candidates for the difference (not tested): 4-5 cuts with 28-29 rings, a different test session or timing method, or the build (printed vs cut sheet). The older rows may also have been timed differently (not known).
- So the overlap effect is real at the extreme (0065 at 36 deg is by far the worst) and between 24-10 and 24-14, but there is no evidence for a smooth overlap trend, and the "plateau up to 11 deg" is a hypothesis based on three designs. The predictions in section 17 should be read with that in mind.

## 19. Addendum: overlap-sweep drop tests (new drop area, compare within this session only)

Raw trials: `data/drop_tests_final_session.csv`. Testers Bart, Anirud, Archie. Different drop area than all earlier data, terminal speed reached; times are NOT comparable with sections 13-17. No 0057 control was dropped in this session. Trials marked "x" in the sheet were not counted (ov18 and ov26 have two valid trials).

| chute | overlap range | n | mean (s) | sd | SE |
|---|---|---|---|---|---|
| in10 | 1.0-7.8 | 5 | 0.876 | 0.023 | 0.010 |
| in25 | 2.5-7.8 | 5 | 1.164 | 0.029 | 0.013 |
| in40 | 4.0-7.8 | 5 | 1.182 | 0.026 | 0.012 |
| in78 | 7.8-7.8 | 5 | 1.194 | 0.042 | 0.019 |
| ov12 | 2.0-12 | 5 | 1.122 | 0.023 | 0.010 |
| ov18 | 3.0-18 | 2 | 0.975 | 0.007 | 0.005 |
| ov26 | 4.33-26 | 2 | 0.925 | 0.021 | 0.015 |

- Measurement noise is much lower than in the first session: pooled per-trial sd 0.028 s (was 0.087), so 5 trials give a standard error of about 0.013 s.
- **Outer overlap matters and lower is better.** Outer 7.8 (in25/in40/in78, about 1.18 s) > 12 (1.122) > 18 (0.975) > 26 (0.925): a monotone decline, steepest between 12 and 18 (-0.147 s, 6 standard errors). ov18/ov26 rest on only two trials each.
- **Inner overlap does not matter between 2.5 and 7.8** (1.164, 1.182, 1.194; the largest gap is 1.7 standard errors).
- **in10 (innermost 1.0 deg) is far worse than everything else**: 0.288 s below in25 (16 standard errors). This contradicts the earlier-session result that 0057 (innermost 1.3 deg) was among the best, and a real effect of 0.3 deg is implausible: on ring 1 (radius 0.689 in) 1.0 deg is 0.31 mm of arc, 1.3 deg is 0.40 mm, so in10 and 0057 differ by about 0.09 mm, below normal cutting tolerance, and the geometry of in10 is within 0.3 deg of 0057 on every ring. A build defect in that specimen (tear, mis-cut, crease) is the more likely explanation; the single physical chute per design means specimen quality is confounded with design.
- Not tested: outer overlap below 7.8 deg (ov04 was dropped by the 1 deg rule), the 0057 control in this session, and replicate chutes.

## 20. Correction to section 19: in10 was observed not to open, so it is a design effect (not a build defect)

The team watched the drops: the 1.0 deg chute (in10) behaved like plain paper and barely stretched. The build-defect explanation in section 19 is withdrawn; the direct observation outranks my inference from arc lengths, which also ignored that a tiny geometric change can flip a mechanical state (open or closed).

- Reading: stretching of the pattern is gated by the innermost ring. If the first ring's overlap is too small, the centre cannot open and the rest of the sheet stays closed. Between 2.5 and 7.8 deg the innermost overlap no longer matters (1.164-1.194 s). A threshold lies between 1.0 deg (does not open) and 2.5 deg (opens); the first-session 0057 (1.3 deg, best of that session, other drop area) suggests it is between 1.0 and 1.3 deg, but that is not verified within a session.
- in10 (0.876 s) is therefore an empirical "paper-like" reference for this session. Opening score = (t - 0.876) / (1.18 - 0.876): in25 0.95, in40 1.0, in78 1.05, ov12 0.81, ov18 0.33 (2 trials), ov26 0.16 (2 trials). At outer overlap 18-26 deg the chute is close to paper-like behaviour.
- The team's 1 deg floor sits exactly on the failure edge; 1.0 deg fails. Safe tested floor: 2.5 deg. A 0057 control re-drop in this drop area would show whether 1.3 deg opens (threshold between 1.0 and 1.3) or not (threshold between 1.3 and 2.5).

## 21. Correction to section 20: ov18 and ov26 over-opened (they are not "closer to paper")

The team observed that ov18 and ov26 opened a lot (too much). Section 20 read their low times as near-paper behaviour and called the score an "opening score"; that reading is wrong for the high-overlap chutes.

- Two failure modes, one on each side of a working window:
  - too little overlap at the innermost ring (1.0 deg, in10): the pattern barely stretches and falls like paper (0.876 s);
  - too much outer overlap (18 and 26 deg, ov18/ov26): the pattern opens too much and the chute performs poorly (0.975 s and 0.925 s, two trials each). Likely mechanisms (untested): larger gaps let air through, or the chute elongates and narrows.
- Working window found so far: innermost overlap about 2.5 deg or more (flat from 2.5 to 7.8 deg: 1.164-1.194 s) and outer overlap at or below roughly 8-12 deg (ov12 1.122 s, already slightly below the 7.8 deg chutes).
- The "score" in section 20 is a performance index relative to in10 and in78, not an opening measure; do not read it as degree of opening.
- Not yet tested: the low side of outer overlap (below 7.8 deg with the innermost ring at 2.5 deg or more). That is where the optimum of the outer-overlap curve lies, and the part of the parabola the team wanted that is still missing. The rigid CFD cannot show either failure mode, because it never changes the opened shape.

## 22. Addendum: quadratic fits to the overlap sweeps (figure: `exports/overlap_quadratic_fits.png`)

Least-squares quadratics on the session means (error bars = 1 standard error; ov18/ov26 use the pooled sd 0.028 s over sqrt(2)):

| fit | points | result |
|---|---|---|
| A. inner overlap (outer fixed 7.8 deg): (1, .876) (2.5, 1.164) (4, 1.182) (7.8, 1.194) | 4 points, 3 parameters, 1 dof | y = -0.01736 x^2 + 0.19517 x + 0.7224; vertex at x = 5.6 deg, y = 1.271 s; R2 0.909 |
| B. outer overlap: (12, 1.122) (18, .975) (26, .925) | 3 points, exact fit, 0 dof | y = 0.00130 x^2 - 0.06361 x + 1.6976; opens UPWARD: a minimum at 24.4 deg (0.922 s), no maximum |
| C. outer overlap plus the 7.8 deg level (mean of in25/in40/in78, 1.180 s) | 4 points, 1 dof | opens upward: minimum at 30.1 deg (0.911 s), no maximum |

- A: the parabola's peak (1.271 s) is higher than every measurement (best 1.194 s), the curve misses the points at 2.5 and 4.0 deg, and the data are a cliff at about 1 deg followed by a plateau, not a parabola. The vertex at 5.6 deg is effectively the middle of the plateau, not a measured optimum. Resampling the points within their error bars moves the vertex only between 5.4 and 5.9 deg, but that spread reflects measurement noise inside a model of the wrong shape and should not be read as the uncertainty of the optimum.
- B and C: all tested outer-overlap levels are on the falling side of the curve (time decreases monotonically from 7.8 to 26 deg), so a quadratic through them has no peak. The outer-overlap optimum, if it exists, lies below 7.8 deg, which has not been tested.

## 23. Addendum: inner overlap refit without the 1 deg chute, and the flipped outer parabola (figure: `exports/overlap_fits_v2.png`)

- Inner overlap without in10 (the chute that did not open): points (2.5, 1.164) (4, 1.182) (7.8, 1.194); an exact quadratic (3 points, 0 dof), y = -0.00167 x^2 + 0.02284 x + 1.1173, vertex at 6.8 deg, 1.196 s (0.1% above the best measurement). Within the error bars the vertex is unstable (opens downward in 72% of resamples; median 6.2 deg, 5-95% range 4.9 to 14.9 deg). Practical reading: the curve is almost flat from 2.5 to 7.8 deg; no optimum is resolved.
- Outer overlap, "flipping the parabola": the fit through (12, 1.122) (18, .975) (26, .925) is a bowl with its minimum at 24.4 deg (0.922 s). Mirroring it (y -> 2*0.922 - y, or any negation) turns the minimum into a maximum at the same 24.4 deg, so it cannot point to a better overlap, and the mirrored curve misses the measurements (0.72 s at 12 deg against 1.122 s measured). It carries no information about where the best outer overlap is. The data say time falls with outer overlap across 7.8-26 deg; the outer optimum, if any, lies below 7.8 deg.

## 24. Addendum: downward-facing (constrained) parabola regression on the outer-overlap points (figure: `exports/outer_overlap_concave_fit.png`)

Least squares for y = a x^2 + b x + c with the constraint a <= 0 (the curve must bend downward):

- (12, 1.122) (18, .975) (26, .925): the unconstrained fit has a > 0 (a bowl, exact through 3 points), so the constrained optimum lies on the boundary a = 0: a straight line, time = 1.262 - 0.0136 x (slope -0.0136 s per degree), misfit SSE 0.0026. No vertex exists.
- Adding the 7.8 deg level (1.180 s): again a = 0, time = 1.285 - 0.0147 x, SSE 0.0028.
- Forcing a peak at x_v (best concave parabola with its vertex at x_v): with the 3 points the misfit grows as the peak moves right: SSE 0.0036 (peak far left), 0.0042 (peak at 0 deg), 0.0046 (4 deg), 0.0054 (7.8 deg), 0.0072 (12 deg); peak heights 1.137, 1.112, 1.090, 1.069 s. With the 4 points it grows faster (0.0062 at 0 deg to 0.0177 at 12 deg). At 7.8 deg the forced parabola gives a peak of 1.09-1.13 s while the measured 7.8 deg level is 1.18 s.
- Reading: the data contain only the falling side of the outer-overlap curve, so no peak position is supported; the least-misfit concave curve is a straight line. A peak below 7.8 deg cannot be located without measurements there.

## 25. Addendum: where the outer-overlap trend meets "just paper" (figure: `exports/outer_overlap_paper_floor.png`)

Reference for "paper-like": in10 (innermost overlap 1.0 deg), which the team observed barely stretched, 0.876 s in the overlap-sweep session. Note it is an observed stand-in, not a measured flat uncut disk.

- The straight lines fitted to the outer-overlap points reach the paper-like level at 28.3 deg (12/18/26 points) and 27.8 deg (with the 7.8 deg level). The highest measured outer overlap (26 deg, 0.925 s) is already within 0.05 s (6%) of that level.
- A decay-to-a-floor model (plateau fixed at 1.18 s) could not identify a floor: the fit ran to its lower bound (floor 0.5 s, decay length 37 deg), so the data do not show whether the decline flattens or keeps going. ov18 and ov26 rest on two trials each.
- Cross-session hint (crude): the first-session chute 0065 (outer overlap 36.5 deg, other differences too) fell at 0.71 of that session's plateau, against 0.74 for in10 in this session; rescaled to this session that is about 0.84 s, at or below the paper-like level and above the straight-line extrapolation (0.76 s at 36.5 deg). So beyond about 28 deg the chute is paper-like or worse, and the decline may slow down.
- The two ends of the working window fail differently: too little innermost overlap is a cliff (1.0 deg: does not open); too much outer overlap is a slope of about 1.2% of the plateau per degree from roughly 8 deg upward (ov12 already 5% below the plateau), reaching paper-like performance near 28 deg.
- Trust range of the straight line: the measured 8 to 26 deg only. Do not extrapolate it past about 26-28 deg (beyond it, performance is paper-like, not linearly worse) or below 8 deg (no data).

## 26. Addendum: rescaling the earlier-session chutes onto the overlap-sweep session (figure: `exports/overlap_combined_scaled.png`)

Question from the team's whiteboard: the inner-overlap fit peaks at about 6.8 deg (their hand value 6.846); where does the chute start acting like paper above 7.8 deg? Data above 7.8 deg exist from the earlier session (other drop area), so the times have to be put on the same scale.

- Both sessions reached terminal speed, so time is proportional to the timed distance: scaling the times is the same as converting each to speed (distance / time). The distance of the new session is not recorded, so the scale factor was anchored on the plateau chutes: earlier session 0057, 0049 and 24-10 average 1.333 s; this session in25/in40/in78 average 1.180 s; factor 0.885. Implied timed distance in the new area if the plateau speed is equal in both: about 4.37 m (earlier 4.937 m). This anchor assumes the two plateau groups perform alike; the plateau agreement below is therefore built in.
- Rescaled earlier chutes (outer overlap, new-session time): 0057 7.8 deg 1.188 s; 24-10 10 deg 1.171 s; 0049 11.5 deg 1.181 s; 24-14 14 deg 1.018 s; 0065 36.5 deg 0.838 s.
- Independent consistency check: the rescaled 24-14 (1.018 s at 14 deg) against this session's outer-overlap sweep interpolated at 14 deg (1.073 s): within 0.055 s (5%).
- Combined picture: flat from 7.8 to about 11.5 deg, a knee between 11.5 and 14 deg (0049 at 11.5 deg 1.181 s vs ov12 at 12 deg 1.122 s are 5% apart, so the knee position is uncertain by roughly that much), then a slide reaching the paper-like level (0.876 s) at roughly 28 deg; 0065 at 36.5 deg rescales to 0.838 s.
- "Inner overlap above 7.8 deg" cannot be separated from outer overlap in practice (raising the inner value above 7.8 deg either inverts the ramp or raises the whole pattern); the uniform-overlap chutes 24-10 (10 deg) and 24-14 (14 deg) are the only data above 7.8 deg inner, and they follow the same curve as the outer-overlap sweep.
- Caveats: the scale factor rests on one assumption (no chute was dropped in both sessions), 24-10 and 24-14 were rebuilt with assumed non-overlap settings, the 5% scatter above is the practical uncertainty. Closing the gap needs the timed distance of each session, or one chute (for example 0057) dropped in both drop areas.

## 27. Addendum: exact conversion with the real timed distances (supersedes the plateau-anchored scaling in section 26) (figure: `exports/overlap_speed_exact.png`)

Timed distance today (overlap-sweep session): 13 ft = 3.962 m. Earlier session: 4.937 m. Terminal speed = distance / time; Cd-equivalent = 2 m g / (rho v^2 A) with the same assumptions as before (23.8 g, 75 in^2 reference area, rho 1.196), which are assumptions for today's chutes.

| session | chute | time | speed | Cd-equivalent |
|---|---|---|---|---|
| today | in10 (paper-like) | 0.876 s | 4.52 m/s | 0.39 |
| today | in25 / in40 / in78 (plateau) | 1.164 / 1.182 / 1.194 s | 3.40 / 3.35 / 3.32 m/s | 0.70 / 0.72 / 0.73 |
| today | ov12 / ov18 / ov26 | 1.122 / 0.975 / 0.925 s | 3.53 / 4.06 / 4.28 m/s | 0.65 / 0.49 / 0.44 |
| earlier | 0057 / 0049 / 24-10 (plateau) | 1.342 / 1.334 / 1.322 s | 3.68 / 3.70 / 3.73 m/s | 0.60 / 0.59 / 0.58 |
| earlier | 24-14 | 1.150 s | 4.29 m/s | 0.44 |
| earlier | 0065 | 0.946 s | 5.22 m/s | 0.30 |

- The earlier plateau is 10.3% faster (3.705 m/s) than today's plateau (3.358 m/s). Section 26 had anchored the sessions on equal plateau speed (implied distance 4.37 m); the real distance is 3.96 m, so that assumption forced the plateaus to agree and hid a 10% session-to-session difference (different chute copies, material, testers, payload or air are all possible; not identified). Use about 10% as the cross-session uncertainty.
- Speed trend today, 12/18/26 deg: v = 2.983 + 0.0523 x; it reaches the paper-like speed (in10, 4.52 m/s) at 29.4 deg (28.3 deg in time units; same conclusion).
- 0065 (earlier session, outer 36.5 deg) falls at 5.22 m/s, 15% faster than the paper-like chute, and still 4.73 m/s (5% faster) after allowing the 10% session gap: beyond about 29 deg the chute performs at or below the paper-like level.
- 24-14 at 14 deg (4.29 m/s) sits about 16% above what today's sweep gives at 14 deg (about 3.7 m/s by interpolation): 10% session gap plus a residual of about 5%.
- Today's plateau Cd-equivalent (0.70-0.73) matches the CFD range (0.70-0.73 at fineness 6), while the earlier session's plateau gives 0.59. This is an observation under the stated mass and area assumptions, not proof the CFD level is right; it needs the real payload and canopy mass of today's chutes and confirmation that 13 ft is the timed segment in the same sense as 4.937 m.

## 28. Addendum: the overlap-sweep session was indoors (still air); earlier sessions were outdoors

Confirmed by the team: 13 ft is the timed segment (same meaning as 4.937 m), payload masses are the same, today's drops were indoors, the earlier sessions outdoors. Consequences:

- The 10% faster fall of the earlier plateau chutes (3.70 vs 3.36 m/s) is plausibly an air effect (it corresponds to about 0.35 m/s of average vertical air motion), together with the larger scatter outdoors (per-trial sd 0.087 s vs 0.028 s indoors). It cannot be separated from other differences (chute copies, material, testers) because no chute was dropped in both settings.
- The indoor session is therefore the cleanest physical data. Its plateau Cd-equivalent is 0.70-0.73 (75 in^2 reference) or 0.71-0.75 (73.25 in^2, the CFD's projected area), against 0.70-0.73 from the CFD at fineness 6: agreement within about 3-5%. This replaces the statement in sections 1 and 13 that the CFD overshoots the drag by 20-60%; that gap came from the outdoor data. Caveats: the area of the real deployed chute is unmeasured, and chute masses beyond the common payload are assumed; the over-opened chutes (ov18, ov26) probably have a smaller projected area, so their lower Cd-equivalents are not purely lower drag.
- Outdoor results are kept as supporting, qualitative evidence with a systematic uncertainty of about 10% and about three times the scatter.
- A clean way to measure the air offset without going outside: re-drop two of the earlier chutes indoors (0057 and 24-10 if they still exist) at 13 ft and compare with their outdoor speeds.

## 29. Addendum: where the inner overlap reaches the paper-like level above 7.8 deg (figure: `exports/inner_overlap_paper_cutoff.png`)

Paper-like reference: in10, 0.876 s. Inner overlap above 7.8 deg cannot be varied alone (the outer rings would stay at 7.8 deg), so above 7.8 deg the relevant chutes are uniform (inner = outer).

- Parabola through (2.5, 1.164), (4, 1.182), (7.8, 1.194) (vertex 6.8 deg), extended to the right: it falls to 0.876 s at 20.7 deg.
- Straight line through the uniform chutes on today's scale: in78 (7.8 deg, 1.194 s) and the earlier outdoor 24-10 (10 deg, 1.171 s) and 24-14 (14 deg, 1.018 s) divided by the 10.3% session offset: time = 1.4406 - 0.02953 x, reaching 0.876 s at 19.1 deg (17.7 deg with only the two earlier chutes; 20.9 deg when the same points are fitted in speed units).
- Estimated paper-like cutoff for uniform overlap: about 19-21 deg (range 18-21 deg across fits). This sits below the outer-overlap cutoff of about 29 deg, because the outer-overlap chutes keep small overlaps on the inner rings; in mean overlap over all rings the two cutoffs are about 21 deg (uniform) and about 27 deg (outer ramp), so the true limit in mean overlap is somewhere between about 20 and 27 deg.
- Caveats: the line rests on two outdoor chutes (rebuilt with assumed non-overlap settings) and a 10% session offset; the parabola is an exact three-point fit extrapolated far beyond its data. No chute has been measured between 14 and 26 deg uniform overlap. The practical safe limit is much lower, at about 10-12 deg (the knee, section 26).

## 30. Addendum: straight-line regression on the inner overlap and its cutoff (figure: `exports/inner_overlap_linear_cutoff.png`)

- Linear regression through today's inner-overlap chutes (2.5, 4.0, 7.8 deg; times 1.164, 1.182, 1.194 s): time = 1.1553 + 0.00517 x, slope +0.0052 +- 0.0019 s per degree (0.44% per degree), R2 = 0.88 (3 points). Nearly flat: the inner overlap hardly changes the time between 2.5 and 7.8 deg.
- Falling side: the only chutes with inner overlap above 7.8 deg are the uniform chutes 24-10 (10 deg) and 24-14 (14 deg), outdoor, put on today's scale (x 0.885): line through them time = 1.5513 - 0.03807 x (-0.038 s per degree), reaching the paper-like level (0.876 s) at 17.7 deg.
- Cutoff (peak) where the rising and falling lines meet: 9.2 deg (1.203 s); within the error bars plus 4% session uncertainty, median 9.1 deg, 5-95% range 6.7 to 11.4 deg.
- The older sheet rows with inner-overlap numbers (22 rows, scaled x 0.885) do not give an independent measure of the inner overlap: correlation with the inner value is -0.08, and they sit about 6% below today's outer-overlap curve at their own outer overlap (12-27 deg), i.e. their lower times are explained by their large outer overlaps, which already lie past the knee. The cutoff above therefore rests on the two uniform outdoor chutes; no indoor chute has inner overlap between 7.8 and 26 deg.

## 31. Addendum: does equal inner and outer overlap give "width = length" or 45 deg ribbons? (team theory)

Generator numbers for 0057 / in78 (4 cuts, 28 rings, radii 0.69-4.75 in): the radial ring pitch is 0.08 in (ring 1) to 0.18 in (outer), the cut length is 0.5 to 4.2 in, so the ribbons are 7-24 times longer than wide; equal overlap does not change that.

- Overlap region = overlap arc (r x overlap angle) by the radial ring pitch. With a uniform 7.8 deg overlap its arc/pitch ratio is 1.2 at rings 1-5 (nearly square) and grows to 3.5 at the outermost ring; 0049 (11.5 deg) reaches 4.9. An angle constant across the rings is therefore square only near the centre. A square overlap region on every ring would need a decreasing angle (6.7 deg at ring 1, 4.7 deg at ring 10, 2.2 deg at ring 27), the reverse of the ramps used so far; not tested (it also means outer overlap below 7.8 deg, where there is no data).
- Ring 1 arc/pitch of the inner-overlap chutes: in10 0.15 (did not open), in25 0.37, in40 0.60, in78 1.16 (all open); ov12 0.30 (open). The opening threshold lies between about 0.15 and 0.3 in this measure (equivalent to 1.0-2.0 deg at ring 1).
- Over 11 chutes (in10 excluded) the fall speed correlates +0.96 with the outer overlap angle and +0.94 with the arc/pitch ratio (median or outermost): all chutes share almost the same ring geometry, so the data cannot say which of the two is the real driver.
- Deployed ribbon slope from the depth model (0.3582 in of depth per ring): 82 deg from horizontal at ring 1 to 63 deg at the outer ring, 68 deg on average (depth 10 in over a radius of 4 in). A 45 deg ribbon needs depth about equal to the radius (about 4 in, roughly 12-14 rings at the present depth per ring); it is set by ring count and spacing, not by overlap. For a flat plate in a flow the drag peaks broadside (90 deg to the flow), so 45 deg is not a known drag optimum; a shallow dome is a hypothesis to test (older 14- and 18-ring sheet rows, 1.05-1.13 s outdoors with outer overlaps of 8-12 deg, were not better, but are confounded).

## 32. Addendum: the 45 degree test chute (`exports/dxf_45deg/design_45deg_r13_c10.dxf`)

13 rings, 10 cuts per ring, ring spacing exponent 1.0 (equal pitch 0.333 in), inner radius 0.75 in, overlap 10 deg on rings 1-10 and 12 deg on rings 11-13 (the generator raises the outer rings to the maximum its 6 deg minimum gap allows), no clamping. Chosen so that depth per ring (about 0.346 in, from the 18-ring measurement) is close to the ring pitch: predicted ribbon slope 46 deg (44-51 deg), predicted stretch height 10.5 cm (9.7-12.7 cm). Width = length cannot hold on all rings (cut length 0.37-2.5 in against a 0.333 in pitch). Ring-1 overlap arc / pitch is 0.39, above the opening threshold seen so far. The depth per ring comes from 8-cut chutes; the real slope is known only after measuring the stretch height. Support for the theory: a drop time clearly above the 28-ring plateau chutes in the same indoor session.

## 33. Addendum: uniform-overlap test chutes (`exports/uniform_overlap_tests.zip`)

Uniform overlap (inner = outer) on the 0057 layout (28 rings, 4 cuts): 9, 10, 11, 12 and 14 deg, plus a theory chute whose overlap falls from 6.7 to 2.2 deg so the overlap region is about square on every ring (arc/pitch 0.85-1.21). All DXFs validated (112 arcs, 10 x 10 in, no clamping). Predicted indoor times (13 ft) from the section 30 lines: 9 deg 1.20 s, 10 deg 1.17 s, 11 deg 1.13 s, 12 deg 1.09 s, 14 deg 1.02 s (about +-0.05 s); no prediction for the square chute.

## 34. Addendum: final test set decided by the team (`exports/final_test_set.zip`)

Uniform overlap 9, 10, 11, 12 and 13 deg (28 rings, 4 cuts; 13 deg added now, all DXFs validated, no clamping), the 13-ring 45 deg chute, and in78 (uniform 7.8 deg) as control. Predicted indoor times from the section 30 lines: 1.20, 1.17, 1.13, 1.09, 1.06 s (about +-0.05 s). With 8 trials per chute (indoor per-trial sd 0.028 s) the trend over the five uniform chutes is measured to about +-0.004 s per degree against an expected -0.038 s per degree; neighbouring chutes 1 deg apart are not separable one by one (difference uncertainty 0.014 s against 0.038 s expected).

## 35. Addendum: is "max overlap minus min overlap = 0" (uniform overlap) the criterion? (team question, before the final tests)

No. Indoor chutes in25/in40/in78/ov12/ov18/ov26 (in10 excluded; weighted fits): time = 1.295 - 0.0150 x outer overlap fits better (chi2 9.7 on 4 dof) than time = 1.234 - 0.0137 x range (chi2 18.2). With both, outer overlap -0.0115 +- 0.0064 s per deg and range -0.0034 +- 0.0059 s per deg: range adds nothing significant (outer overlap and range are collinear in these chutes). Clean comparison at fixed outer overlap 7.8 deg: uniform (range 0) 1.194 s vs range 5.3 deg 1.164 s, +0.030 s, about 1.3 standard errors: a hint, not a result. A uniform chute can be bad at any level (uniform 14 deg predicted about 1.02 s; a uniform chute at 1 deg would not open), so the criterion is the overlap level (about 2.5 to 9 deg on all rings), not the range. The planned uniform 9-13 deg drops discriminate: if range 0 were the cause of good performance they would all stay near the plateau (about 1.19 s); if level matters they fall from about 1.20 to 1.06 s.

## 36. Addendum: indoor drops of the uniform chutes (`data/drop_tests_uniform_session.csv`)

Indoor, 13 ft timed segment, uniform overlap on the 0057 layout (28 rings, 4 cuts). Control in78 3 trials, the others 5. Pooled per-trial sd 0.032 s (22 dof), so each chute mean has a standard error of 0.014 s (control 0.019 s). The 45 deg chute and its stretch height were not part of this data.

| chute | trials | mean (s) | predicted (s) | observed - predicted | speed (m/s) | Cd equivalent |
|---|---|---|---|---|---|---|
| in78 (control) | 3 | 1.177 | 1.19 | -0.013 | 3.37 | 0.71 |
| uni 9 | 5 | 1.172 | 1.20 | -0.028 | 3.38 | 0.70 |
| uni 10 | 5 | 1.144 | 1.17 | -0.026 | 3.46 | 0.67 |
| uni 11 | 5 | 1.108 | 1.13 | -0.022 | 3.58 | 0.63 |
| uni 12 | 5 | 1.110 | 1.09 | +0.020 | 3.57 | 0.63 |
| uni 13 | 5 | 1.128 | 1.06 | +0.068 | 3.51 | 0.65 |

- **9 deg is as good as 7.8 deg**: 1.172 vs 1.177 s, difference -0.005 +- 0.024 s. Going below 9 deg buys nothing measurable (7.8 to 9 deg slope -0.004 +- 0.021 s per deg), which agrees with the earlier plateau at 2.5 to 7.8 deg. The plateau now reaches 9 deg.
- **Above 9 deg the time falls, then stops falling.** 10 deg is 0.028 +- 0.020 s below 9 deg (1.4 standard errors, not separable), 11 deg is 0.064 +- 0.020 s below (3.1 standard errors, real). 11, 12 and 13 deg are level (1.108, 1.110, 1.128 s; slope +0.010 +- 0.009 s per deg), so the straight line of section 30 (predicted 1.06 s at 13 deg) was too steep: observed 13 deg is 0.068 s above it (4.7 standard errors).
- **A straight line through all six chutes** has slope -0.0128 +- 0.0038 s per deg (expected -0.038). A flat-then-falling hinge fits no better than the line (RSS 0.0298 vs 0.0297); with three levels at 11 to 13 deg the data are better described as a step: 7.8 to 9 deg about 1.174 s, 11 to 13 deg about 1.115 s, 10 deg between.
- **Consequences.** The 19 to 21 deg paper-like cutoff for uniform overlap (section 30) rested on the straight line and should be treated as lower-confidence: the uniform chutes at 13 deg are 0.25 s above the paper-like reference (0.876 s), not close to it. The earlier outer-overlap result (12 deg outer, inner 4 to 7.8, 1.122 s) matches the uniform 12 deg chute (1.110 s), so one outer overlap level gives about the same time whatever the inner overlap. The Cd equivalents here drop from 0.71 to 0.63, about 11%.
- **Recommendation supported by the data:** 9 deg is the largest uniform overlap that still performs like the plateau, which is the sense in which it is the reasonable choice; 7.8 deg is no better. A choice between 9 and 10 deg needs more trials (difference 1.4 standard errors). The data do not say whether more stretch itself helps, because no stretch heights were measured.

## 37. Validation batch: six indoor chutes simulated (2026-12-13)

Only 4 of the 44 dropped chutes had been modelled and none of the indoor ones, so six indoor chutes were run (fineness 6, 500 iterations, 9 CPU h cap each; geometries renamed `2026-12-13_01` to `_06`). All six finished, 25.5 CPU h in total (about 4.2 each; batch cap 54). Record: `snapshot/batch/batch_20261213_val6/`, `snapshot/ledger_20261213.json`, logs in `logs/val6/` (`run_part1.log`, `run_part2.log`). The first process was stopped at the 30 min background limit while OV26 was running; a first restart started a duplicate OV26 simulation by mistake (stopped during meshing, an empty `design_0082` simulation remains in the SimScale project), and the original run was then resumed from restored state and finished normally.

| Chute | Design | CFD Cd | Indoor drop Cd | CFD error |
|---|---|---|---|---|
| in78 (uniform 7.8 deg) | design_0077 | 0.715 | 0.74 | -4% |
| in25 (inner 2.5, outer 7.8) | design_0078 | 0.715 | 0.71 | 0% |
| OV12 | design_0079 | 0.715 | 0.66 | +8% |
| uni11 | design_0082 | 0.716 | 0.65 | +11% |
| OV18 | design_0080 | 0.706 | 0.50 | +41% |
| OV26 | design_0081 | 0.698 | 0.45 | +55% |

Reading: the rigid CFD barely responds to the overlap angle (Cd 0.70 to 0.72), while the measured drag falls steadily, so the error is within about 10% up to 12 deg and 41 to 55% at 18 to 26 deg. This agrees with the earlier finding (0065) that the CFD cannot capture over-opening. Drop Cd uses 3.962 m, m = 23.8 g, the run's reference area, and the pooled indoor sd of 0.032 s for chutes with fewer than 5 trials (OV18, OV26 have 2). The CFD inlet speed (about 5.2 m/s) differs from the indoor fall speeds (3.4 to 4.3 m/s); Cd is dimensionless so the comparison is kept, with a footnote. Figures: `exports/poster_figures/fig6a_indoor_validation.*` and `fig6b_outdoor_validation.*` (data in `fig6_cfd_vs_drop_tests.csv`); data builder `review/build_validation_indoor.py`.
