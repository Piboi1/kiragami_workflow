"""Joins the six indoor validation-batch CFD runs to their indoor drop-test trials.

Writes data/validation_batch_indoor.json, read by validation_and_trend_figures.py.
CFD side: the ledger record of each design (Cd, reference area, mass). Drop side: the team sheet export
(data/kirigami_data_geo_testing_*.csv) and data/drop_tests_uniform_session.csv.

Usage: python build_validation_indoor.py [ledger.json]
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "state" / "ledger.json")

# design -> (label, role, overlap description, drop-test source rows)
CHUTES = {
    "design_0077": ("in78", "Uniform 7.8°, baseline layout", "7.8° inner/outer", ["in 78", "Control(7.8)"]),
    "design_0078": ("in25", "Inner 2.5°, outer 7.8°", "2.5° → 7.8°", ["in 25"]),
    "design_0079": ("OV12", "Outer overlap 12°", "outer 12°", ["OV12"]),
    "design_0080": ("OV18", "Outer overlap 18°", "outer 18°", ["OV18"]),
    "design_0081": ("OV26", "Outer overlap 26°", "outer 26°", ["OV26"]),
    "design_0082": ("uni11", "Uniform 11°", "11° inner/outer", ["uni 11"]),
}


def sheet_trials():
    path = sorted((ROOT / "data").glob("kirigami_data_geo_testing_*.csv"))[-1]
    out = {}
    for row in csv.reader(open(path)):
        if not row or not row[0]:
            continue
        name = row[0].strip().strip('"')
        vals = []
        for c in row[7:12]:
            try:
                vals.append(float(c))
            except ValueError:
                pass
        out[name.lower()] = vals
    return out


def main():
    trials = sheet_trials()
    ledger = json.loads(LEDGER.read_text())
    recs = {r["design_id"]: r for r in ledger["records"]}
    out = []
    for d, (label, role, overlap, src) in CHUTES.items():
        r = recs.get(d)
        if r is None or r.get("cd") is None:
            print(f"{d} ({label}): no finished CFD result, skipped")
            continue
        t = [x for s in src for x in trials[s.lower()]]
        out.append(dict(design_id=d, label=label, role=role, overlap=overlap, cd=r["cd"],
                        reference_area_in2=r["solid"]["reference_area_in2"], mass_kg=r["velocity"]["mass_kg"] if "velocity" in r else 0.0238003,
                        trials_s=t, status=r["status"], core_hours=(r.get("simscale") or {}).get("run_core_hours") or (r.get("simscale") or {}).get("core_hours")))
        print(d, label, "Cd %.4f" % r["cd"], "trials", t)
    (ROOT / "data" / "validation_batch_indoor.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
