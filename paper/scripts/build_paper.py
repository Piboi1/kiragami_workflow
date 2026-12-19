from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = "/home/user/kiragami_workflow/paper/figures/"
doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(1); sec.top_margin = sec.bottom_margin = Inches(1)
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15

BODY = []  # for character count
def para(text, indent=True, italic=False, align=None, size=None, bold=False, count=True):
    p = doc.add_paragraph()
    if indent: p.paragraph_format.first_line_indent = Inches(0.5)
    if align: p.alignment = align
    # simple *italic* markup
    parts = text.split("*")
    for i, part in enumerate(parts):
        r = p.add_run(part); r.italic = italic or (i % 2 == 1); r.bold = bold
        if size: r.font.size = Pt(size)
    if count: BODY.append(text.replace("*", ""))
    return p
def head(text, level=1):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text); r.bold = True; r.font.size = Pt(13 if level == 1 else 12)
    if level == 2: r.italic = True
    BODY.append(text)
def figure(path, caption, width=6.5):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width))
    c = doc.add_paragraph(); c.paragraph_format.space_after = Pt(10)
    lab, rest = caption.split(".", 1)
    r = c.add_run(lab + "."); r.bold = True; r.font.size = Pt(10)
    r = c.add_run(rest); r.font.size = Pt(10)
    BODY.append(caption)
def table(caption, rows, widths):
    c = doc.add_paragraph(); c.paragraph_format.keep_with_next = True
    lab, rest = caption.split(".", 1)
    r = c.add_run(lab + "."); r.bold = True; r.font.size = Pt(10)
    r = c.add_run(rest); r.font.size = Pt(10)
    BODY.append(caption)
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j); cell.width = Inches(widths[j]); cell.text = ""
            r = cell.paragraphs[0].add_run(val); r.font.size = Pt(9.5); r.bold = (i == 0)
            BODY.append(val)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

# ---------------- Title block ----------------
para("Kirigami Parachutes for Model Rocket Recovery: Geometry, Computational Drag Prediction, and Reduced Wind Drift", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=17, bold=True, count=False)
para("Riley Bartholic, Saiarchish Mudunuri, and Anirud Senthil", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, count=False)
para("North Carolina School of Science and Mathematics, Durham, NC", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, size=11, count=False)

head("Abstract")
para("Conventional parachutes carry model rockets downwind, and vehicles are often lost. Kirigami sheets, thin films patterned with rings of cuts, morph in airflow into porous canopies that fall with little lateral motion. This study adapted that concept to rocket recovery. A parametric cut-pattern generator was coupled to automated computational fluid dynamics (CFD) through the Onshape and SimScale application programming interfaces, and 22 comparable designs were ranked by predicted drag coefficient (Cd). Paper and ballistic-nylon prototypes were then drop-tested on video. Inner cut radius (*p* = 0.0001) and cuts per ring (*p* < 0.001) significantly changed descent time, whereas ring length did not (*p* = 0.40). The top-ranked design, design_0049, produced a measured Cd of 0.73 in nylon against a predicted 0.731. In a same-diameter drift test from 8.72 m, the kirigami canopy drifted 50.8 cm on average versus 197.4 cm for a conventional canopy, about 3.9 times less (Mann–Whitney *p* = 0.008). Measured Cd fell from 0.80 to 0.63 as load increased, and CFD agreed with drop tests only below about 12° of ring overlap, indicating that canopy deformation, not cut shape alone, governs drag. Flight testing of 22 in competition-scale canopies is the next step.", indent=False)
p = para("*Keywords:* kirigami, parachute, model rocketry, computational fluid dynamics, drag coefficient, wind drift", indent=False)

# ---------------- 1. Introduction ----------------
head("1. Introduction")
para("Recovery systems return a model rocket to the ground slowly enough to prevent damage, typically by deploying a nylon or plastic parachute near apogee (Stine & Stine, 2004). Because a conventional canopy presents a large, closed surface to the wind, it drifts with any crosswind for the full length of its descent; a rocket descending at 7 m/s from 200 m spends nearly 30 s in the air, and a light breeze can carry it beyond the boundaries of a launch field. Lost rockets are a practical cost for students and competition teams, including those entered in the American Rocketry Challenge (ARC), where vehicles must be recovered intact to score. Classical parachute design trades drag against stability: solid canopies produce high drag but oscillate and glide, whereas porous or slotted canopies are steadier but less efficient (Knacke, 1992).")
para("Kirigami, the patterning of thin sheets with arrays of cuts, offers a different route to this trade-off. When a cut sheet is loaded, its ligaments rotate and buckle out of plane, so that a flat film becomes a three-dimensional surface whose shape is programmed by the cut geometry (Rafsanjani & Bertoldi, 2017). Lamoureux et al. (2025) applied this principle to parachutes: a disc cut with concentric rings of staggered slits stretched under a hanging payload into a bell-shaped, porous canopy. Their kirigami parachutes fell along nearly straight paths, and the authors attributed this behavior to flow passing through the open cuts, which suppressed the vortex shedding that drives oscillation in solid canopies. The same work showed that drag and stability depended strongly on cut geometry, but it was conducted at small scale with light payloads, and it did not address packing into a rocket airframe, ejection loads, or comparison with the parachutes used in rocketry.")
para("This project, a continuation of prior-year work in which kirigami canopies achieved a stable 26.7 ft/s descent (R² = 0.999) and eight successful deployments across 11 flights, therefore asked two questions. First, how do the individual parameters of a kirigami cut pattern affect drag, and can CFD predict which pattern performs best? Second, does a kirigami parachute reduce horizontal drift relative to a conventional parachute of the same diameter? The engineering objective was a canopy that fits BT70/BT80 body tubes and descends at 23–27 ft/s with a 400–600 g payload, consistent with ARC recovery requirements.")

# ---------------- 2. Methods ----------------
head("2. Materials and Methods")
head("2.1 Parametric Cut Pattern", 2)
para("Each canopy was defined by seven geometric parameters: overall diameter, uncut rim width, inner cut radius, number of rings, cuts per ring, a ring-spacing exponent that controls how ring radii are distributed between the inner radius and the rim, and the angular overlap between cuts in neighboring rings (Fig. 1a). Within a ring, each cut spans an angle equal to half the segment angle (360° divided by cuts per ring) plus the overlap, and alternate rings are rotated by half a segment, so that adjacent cuts overlap and leave uncut hinges between them. The overlap can be ramped from an inner value to an outer value over the first five rings. A Python generator converted each parameter set into a DXF cut file for fabrication and an exact ring-by-ring geometry report.")
head("2.2 Automated CAD and CFD Pipeline", 2)
para("To evaluate many designs, the generator was linked to Onshape for computer-aided design and to SimScale for CFD through their application programming interfaces. For each design, the pipeline built the deployed canopy as a watertight solid, enclosed it in a flow domain extending 3.1 diameters upstream, 7 diameters downstream, and 2.6 diameters to each side, and ran an incompressible, steady external-flow simulation with the inlet speed set to the predicted terminal velocity. Cd was extracted from the force-coefficient history after 500 iterations, and every result was logged to a shared spreadsheet. A Gaussian-process Bayesian optimizer (scikit-optimize) proposed each next design by searching five parameters: rings, cuts per ring, spacing exponent, overlap, and inner radius. After early batches, the search was narrowed to 27–32 rings and 4–8 cuts per ring.")
para("A mesh study on a single geometry showed that the coarse mesh setting (fineness 4.5) overestimated Cd by 4–10% (for one design, 0.786 at fineness 4.5 versus 0.711 at fineness 6), so only the 22 runs completed at fineness 6 with default numerics were ranked. Each run required approximately 4–8 CPU hours. Because the solver treats the canopy as rigid, its deployed depth had to be prescribed. Depth was estimated from ring count alone as 0.358 in × (rings − 1), a relation fitted to five paper canopies photographed under a 20 g load; a 29-ring canopy therefore had a modeled depth of about 10.0 in.")
head("2.3 Fabrication", 2)
para("Prototypes were laser-cut (Glowforge) from printer paper for geometry screening, because paper is inexpensive, uniform, and allowed many patterns to be compared quickly. The highest-ranked design was then cut from 1050-denier coated ballistic nylon, whose heat-sealed laser edges resist fraying. Earlier screening also considered polypropylene, cardstock, 6 mil Mylar, two-layer printed thermoplastic polyurethane, and neoprene.")
head("2.4 Drop Tests", 2)
para("Geometry series were first dropped outdoors from 4.937 m in calm conditions, then indoors from 3.96 m (13 ft) to remove wind as a variable. Paper canopies carried a 20 g payload, including the attachment clip, and each design was dropped five times (two to three times for a few designs). Descents were recorded at 120 frames per second, and fall times were read from the video. Because the timing window of some outdoor drops could not be verified to span the full height, fall times were compared only within a test series and were not converted to absolute velocities. The nylon design_0049 canopy (9 in, 23 g) carried a 20 g payload and was released 10.5 ft above a 14 ft timed segment so that it reached a steady speed before timing began. Its Cd was calculated as Cd = 2mg / (ρv²A), where *m* is total falling mass, *v* the measured terminal speed, ρ = 1.2 kg/m³, and *A* the flat canopy area. Separately, a small canopy (5.9 g, A = 0.049 m²) was dropped 3.05 m with zero to five 7.4 g washers, three drops per load, to measure Cd as a function of load.")
head("2.5 Drift Test", 2)
para("To isolate the effect of canopy type on drift, a 48 cm kirigami canopy and a 48 cm conventional canopy were each released six times from 8.72 m, and the horizontal distance from the point directly beneath the release to the landing point was measured, along with its compass direction. Trial 1 of each canopy used a 200 g payload and was treated as a sensitivity check; trials 2–6 used the primary 100 g payload. Wind speed was not measured with an instrument, but it remained below 8 mph (3.6 m/s) during every drop.")
head("2.6 Material Tensile Test", 2)
para("A 50 mm × 200 mm strip of the ballistic nylon was loaded in a Vernier materials tester to determine whether the canopy material, rather than the cut pattern, would limit strength at competition-scale loads.")
head("2.7 Statistical Analysis", 2)
para("Within each geometry series, mean fall times were compared by one-way analysis of variance (ANOVA), with Tukey–Kramer pairwise comparisons, and 95% confidence intervals were computed from the Student *t* distribution. Drift distances were compared with an exact two-sided Mann–Whitney U test, chosen because five observations per group cannot establish normality, with Welch's *t*-test reported for reference. Agreement between CFD and drop-test rankings was summarized with Spearman's rank correlation. A significance level of α = 0.05 was used throughout.")
head("2.8 Use of Artificial Intelligence", 2)
para("A large language model was used as a coding assistant to write and debug the pattern generator, the CAD and CFD pipeline, and the spreadsheet formulas used for statistical analysis, and to help draft and edit this manuscript. All experiments, measurements, and design decisions were made by the authors, and every reported value was checked against the recorded data. No images in this paper were created by generative AI; Figures 1–3 were plotted from the measured data.")

# ---------------- Figures ----------------
figure(FIG + "fig1_pattern_drift.png", "Fig. 1. (a) Flat cut pattern of design_0049 (29 rings, 5 cuts per ring, 0.736 in inner radius), rendered from the generator output; staggered arcs leave uncut hinges that rotate open under load. (b) Horizontal drift of same-diameter (48 cm) kirigami and conventional canopies released from 8.72 m with a 100 g payload. Each marker is one drop (n = 5 per canopy, small vertical jitter added for visibility); black bars mark means. Every kirigami drop landed closer to the release point than every conventional drop (Mann–Whitney U = 0, p = 0.008).")

# ---------------- 3. Results ----------------
head("3. Results")
head("3.1 Effects of Cut Geometry", 2)
para("Cut geometry significantly changed descent in most series (Table 1). Inner cut radius produced the strongest effect: designs with 0.69 in and 0.74 in inner radii fell in 1.34 s and 1.33 s, whereas a 1.11 in inner radius fell in 0.95 s, about 29% faster (F(2, 12) = 21.8, *p* = 0.0001; Fig. 2a). Cuts per ring was also significant (F(4, 20) = 7.42, *p* < 0.001), with four and six cuts per ring producing the slowest descents (Fig. 2b), while ring length had no detectable effect (F(3, 16) = 1.05, *p* = 0.40). Indoor drops were considerably more repeatable than outdoor drops: the trial-to-trial coefficient of variation of a single canopy averaged 2.8% indoors versus 6.7% outdoors.")
table("Table 1. One-way ANOVA of mean fall time within each geometry series. Outdoor series were dropped from 4.937 m and indoor series from 3.96 m with a 20 g payload. Significant results (p < 0.05) are marked with an asterisk.",
      [["Series", "Setting", "Designs", "Drops", "F (df)", "p"],
       ["Inner cut radius", "Outdoor", "3", "15", "21.8 (2, 12)", "0.0001*"],
       ["Cuts per ring", "Outdoor", "5", "25", "7.42 (4, 20)", "0.0008*"],
       ["Ring length", "Outdoor", "4", "20", "1.05 (3, 16)", "0.40"],
       ["Cut overlap range", "Outdoor", "3", "15", "11.2 (2, 12)", "0.002*"],
       ["Inner/outer overlap sweep", "Indoor", "7", "29", "91.2 (6, 22)", "< 0.001*"],
       ["Uniform overlap, 7.8–13°", "Indoor", "6", "28", "3.70 (5, 22)", "0.014*"]],
      [1.9, 0.8, 0.7, 0.6, 1.1, 0.8])
para("The indoor overlap sweeps clarified how the overlap between rings controls opening (Fig. 2c). An inner overlap of only 1.0° (in10) prevented the canopy from opening fully and gave the fastest descent in the sweep (0.88 s), while inner overlaps of 2.5° or more opened reliably. Outer overlaps of 18° and 26° over-stretched the canopy into a narrow, elongated shape and shortened fall time to 0.98 s and 0.93 s. Between 7.8° and 13°, fall time changed only slightly: the 7.8° control fell in 1.18 s and the 9° uniform design in 1.17 s, a difference within measurement noise. Across all indoor canopies, outer overlap predicted fall time better than any other single geometric variable, including the difference between outer and inner overlap. Because 9° produced visibly less lateral motion than 7.8° with no measurable loss of drag, 9° was selected for subsequent designs.")
figure(FIG + "fig2_geometry.png", "Fig. 2. Mean fall time (± 95% confidence interval) of 9–10 in paper canopies with a 20 g payload as single geometric parameters were varied; a longer fall time indicates more drag. (a) Inner cut radius and (b) cuts per ring, outdoor drops from 4.937 m. (c) Outer ring overlap, indoor drops from 3.96 m; blue circles vary inner and outer overlap at four cuts per ring, orange squares use a uniform overlap, and the open circle is a canopy with a 1.0° inner overlap that did not open fully. Asterisks denote a significant one-way ANOVA within the series (p < 0.05). The 18° and 26° designs have two drops each.")
head("3.2 CFD Ranking and Validation", 2)
para("The 22 comparable CFD runs predicted Cd values between 0.684 and 0.731, a spread of only 6.8%. No single design parameter was significantly rank-correlated with predicted Cd (all |ρ| ≤ 0.38, *p* ≥ 0.07), indicating a nearly flat design landscape within the narrowed search space. The top-ranked design, design_0049 (29 rings, 5 cuts per ring, 0.736 in inner radius), had a predicted Cd of 0.731 (Table 2). When fabricated in ballistic nylon, it fell through the 14 ft timed segment in 0.89 ± 0.04 s, a terminal speed of 4.84 m/s and a measured Cd of 0.73, in close agreement with the prediction (Fig. 3a). In paper, the same design fell in 1.334 ± 0.069 s over five outdoor drops, the slowest of all outdoor designs except the nearly identical design_0057.")
table("Table 2. CFD-predicted drag coefficient for the three designs that were also drop-tested outdoors, out of 22 comparable runs (fineness 6, 500 iterations). Drop times are mean ± standard deviation of five paper drops from 4.937 m.",
      [["Design", "Rings", "Cuts/ring", "Inner radius (in)", "CFD rank", "CFD Cd", "Paper drop time (s)"],
       ["design_0049", "29", "5", "0.736", "1", "0.731", "1.334 ± 0.069"],
       ["design_0057", "28", "4", "0.689", "2", "0.715", "1.342 ± 0.143"],
       ["design_0065", "28", "4", "1.106", "21", "0.687", "0.946 ± 0.099"]],
      [1.1, 0.6, 0.8, 1.1, 0.8, 0.7, 1.3])
para("CFD and drop tests agreed on which designs performed worst but not on the size of the differences. design_0065 ranked last among drop-tested designs in both, yet its CFD Cd was only 0.03 below the others while its paper drop-test Cd (0.30) was half theirs. For six indoor canopies simulated after testing, CFD was within about 10% of the drop-test Cd for designs with up to 12° of overlap but overestimated Cd by 41–55% for the 18° and 26° designs. The rank correlation between CFD and drop-test Cd was moderate (Spearman ρ = 0.60 indoors and 0.50 outdoors), although these values rest on six and three points, respectively.")
head("3.3 Wind Drift", 2)
para("The kirigami canopy drifted substantially less than the conventional canopy (Fig. 1b). With the 100 g payload, mean drift was 50.8 ± 12.6 cm for the kirigami canopy and 197.4 ± 100.5 cm for the conventional canopy, a ratio of 3.9. All five kirigami drops landed closer to the release point than all five conventional drops (Mann–Whitney U = 0, exact *p* = 0.008; Welch *t* = −3.24, *p* = 0.030). The conventional canopy's landing points were also far more scattered, ranging from 128 to 363 cm. Including the 200 g trials did not change the conclusion (n = 6 per canopy, 48.7 versus 206.0 cm, *p* = 0.002).")
head("3.4 Load Dependence and Scaling", 2)
para("Cd decreased steadily with load, from 0.80 at 0.068 N to 0.63 at 0.431 N (r = −0.94; Fig. 3b), consistent with heavier payloads stretching the canopy further. The tensile strip of ballistic nylon reached the 915 N limit of the tester without failing (at least 18.3 N per mm of width), so material strength is not expected to limit competition-scale canopies. Using the measured Cd, a 22 in canopy was sized for the ARC vehicle (83 cm long, 477 g with motor, simulated apogee of 722 ft on an F24-4 motor in OpenRocket). It was predicted to weigh about 137 g and to descend at 21–24 ft/s with a 481 g falling mass; the fabricated canopy weighed about 140 g. A 20 in kirigami drogue was likewise sized for a 65 ft/s descent of a 7.5 lb Level 2 high-power rocket.")
figure(FIG + "fig3_cfd_load.png", "Fig. 3. (a) Drop-test drag coefficient against CFD-predicted drag coefficient. Paper canopies (blue, indoor; orange, outdoor) fall below the 1:1 line, most strongly for high-overlap designs (OV18, OV26) and the large-inner-radius design_0065; the nylon design_0049 canopy (star) matches its prediction. (b) Drag coefficient of a small kirigami canopy against suspended weight, measured from 3.05 m drops; error bars propagate the timing margin of error, and the dashed line is a least-squares fit.")

# ---------------- 4. Discussion ----------------
head("4. Discussion")
para("The geometry results and the CFD comparison point to the same conclusion: the drag of a kirigami parachute is set by how far the canopy deforms under load, not by the cut pattern alone. The largest effects in the drop tests came from parameters that control stretch. A larger inner radius and very high outer overlap both allowed the canopy to elongate into a narrow cone with a smaller frontal area, and an inner overlap that was too small kept it from opening at all. The decline of Cd with increasing load (Fig. 3b) is consistent with the same mechanism, since a heavier payload pulls the ligaments further open. This interpretation agrees with Lamoureux et al. (2025), who found that the deployed shape of a kirigami parachute emerges from the coupling between the sheet's elasticity and the aerodynamic load.")
para("This mechanism also explains where CFD succeeded and failed. The rigid-body simulation used a depth that depended only on ring count, so a 26° overlap canopy was simulated with the same opened shape as a 7.8° canopy. CFD therefore predicted nearly identical drag for designs that, in reality, stretched very differently, which compressed the predicted range to 6.8% and caused the 41–55% overestimates at high overlap. Within the 7.8–12° window used for the final design, the simulated and real shapes were similar, and the nylon validation agreed closely. The deformation limit therefore does not affect the selection of design_0049, because every design above 12° performed markedly worse in drop tests. A coupled fluid–structure model, or a depth relation fitted with overlap as a second variable, would be needed to rank high-overlap designs reliably. A further caution is that the drop-test Cd of the nylon canopy was referenced to its flat area, whereas the CFD normalizes by the simulated reference area. The two conventions should be reconciled before the near-exact agreement is treated as more than approximate.")
para("The reduction in drift is consistent with the porous-canopy mechanism proposed by Lamoureux et al. (2025). Air passing through the open cuts reduces the pressure difference across the canopy and the vortex shedding that makes solid canopies swing and glide, so the kirigami canopy tracked closer to vertical. The conventional canopy's drift was not only larger but also far more variable, which matters for recovery planning because the worst case, not the mean, determines whether a rocket leaves the field. The drift test nonetheless has limitations. The exact wind speed was not measured, only that it stayed below 8 mph, so gusts may have differed between drops; the two canopies were also not dropped simultaneously, and some of the difference may reflect a difference in descent speed, since a canopy that falls faster has less time to drift. Recording descent times from the video will allow drift to be expressed as a rate, separating these effects.")
para("Two further limitations apply to the geometry study. Outdoor drops were 2.4 times noisier than indoor drops, and the early outdoor series varied several parameters across designs; this is why the overlap study was repeated indoors. In addition, recorded fall times were compared within series rather than converted to terminal velocities, because the 4.9 m outdoor height was too short to confirm that every canopy reached a steady speed. Terminal velocities extracted from calibrated segments of the 120 fps footage will strengthen these comparisons.")

# ---------------- 5. Conclusion ----------------
head("5. Conclusion and Future Work")
para("This study showed that kirigami parachutes can be designed systematically for model rocket recovery and that they reduce wind drift relative to conventional parachutes of the same size. An automated pipeline linking a parametric pattern generator to CAD and CFD identified design_0049, whose measured drag coefficient of 0.73 in ballistic nylon matched the prediction of 0.731. Inner cut radius, cuts per ring, and ring overlap significantly changed descent, while ring length did not, and the kirigami canopy drifted about 3.9 times less than a conventional canopy (*p* = 0.008). The CFD's accuracy limit above 12° of overlap and the decline of Cd with load both indicate that canopy deformation governs kirigami parachute drag. Future work will fly the 22 in kirigami parachutes on ARC-scale rockets alongside a conventional parachute to measure in-flight descent rate and landing drift, complete pack-and-deploy durability cycles, and integrate the 20 in kirigami drogue into a Level 2 dual-deployment recovery system.")

head("Acknowledgments")
para("The authors thank Dr. Love, faculty sponsor and mentor, for guidance throughout this project, for supervising rocket flight testing, and for approving this work. The authors also thank Yatish Grandhe, Arnav Joshi, Havah Meitzen, and Connor Weiss for their help with fabrication, drop testing, and material research.")

head("References")
refs = [
 "Knacke, T. W. (1992). *Parachute recovery systems design manual*. Para Publishing.",
 "Lamoureux, D., Fillion, J., Ramananarivo, S., Gosselin, F. P., & Melancon, D. (2025). Kirigami-inspired parachutes with programmable reconfiguration. *Nature, 646*(8083), 88–94. https://doi.org/10.1038/s41586-025-09515-9",
 "Mann, H. B., & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. *The Annals of Mathematical Statistics, 18*(1), 50–60. https://doi.org/10.1214/aoms/1177730491",
 "National Association of Rocketry. (2024). *Model rocket safety code*. https://www.nar.org/safety-information/model-rocket-safety-code/",
 "Rafsanjani, A., & Bertoldi, K. (2017). Buckling-induced kirigami. *Physical Review Letters, 118*(8), 084301. https://doi.org/10.1103/PhysRevLett.118.084301",
 "Stine, G. H., & Stine, B. (2004). *Handbook of model rocketry* (7th ed.). Wiley.",
]
for r_ in refs:
    p = para(r_, indent=False, size=11)
    p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)

out = "/home/user/kiragami_workflow/paper/Kirigami_Broad_Street_Scientific_Paper.docx"
doc.save(out)
body = " ".join(BODY)
print("chars incl spaces:", len(body), " words:", len(body.split()))
ab = [b for b in BODY if b.startswith("Conventional parachutes")][0]
print("abstract words:", len(ab.split()))
