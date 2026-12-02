# Kirigami Drop Lab

A browser simulator for the kirigami parachute. Open `index.html` (or serve this folder) to use it.

- **Geometry**: exact JS port of `kirigami-optimizer/generator/pattern.py` (same rings, arcs, clamping). Exports DXF, report JSON, the deployed shape as STL, and drop time-series as CSV.
- **Mechanics**: each ribbon segment is a fixed-guided paper beam (`k = E b t^3 / l^3`, with a stiffening tangent law). Calibrated on the Run 11 hang test (10.62 in under 20 g). Nominal paper properties land within 15%.
- **Aero**: rigid-lattice Cd pinned to SimScale Run 11 (1.083). Real Cd = η · Cd_rigid · (1 − porosity)^1.5, where η is fitted to drop tests (default: 24-10, 4.937 m in 1.322 s, giving Cd 0.307, the same value as `velocity/estimator.py`).
- **Tools**: a live 3D drop with ligament stress colouring, a design-space heatmap, a model-based candidate search, a drop-tower planner (can your timing resolve two designs?), Monte Carlo scatter, and a calibration workbench where you log real drops and refit the model.

`physics.js` also runs in Node: `node -e "const K=require('./physics.js'); K.calibrate(); console.log(K.terminal(K.buildDesign(K.PRESETS.run11),20,1.196))"`.
