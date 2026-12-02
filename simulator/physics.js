/* Kirigami parachute physics core.
 * Geometry: exact port of kirigami-optimizer/generator/pattern.py (inches, degrees).
 * Mechanics, aero and flight: semi-empirical model calibrated to
 *   - hang test: r30_open_s115 (Run 11 design) is 10.62 in deep under a 20 g payload
 *   - CFD: Kiragami_CFD Run 11, Cd = 1.083 (rigid, untwisted lattice, A = 74.95 in^2)
 *   - drop test: 24-10 fell 4.937 m in 1.322 s with a 20 g payload on 75 gsm paper
 * Works in the browser (window.KP) and in Node (module.exports).
 */
(function (root) {
  const G = 9.80665, IN = 0.0254, DEG = Math.PI / 180;

  const DEFAULT_PARAMS = {
    PARACHUTE_DIAMETER: 10.0, RIM_WIDTH: 0.25, INNER_RADIUS: 0.75, NUM_RINGS: 24,
    RING_SPACING_MODE: "parabolic", RING_SPACING_EXPONENT: 0.75, CUTS_PER_RING: 8,
    MIN_CUT_LENGTH: 0.05, MAX_CUT_LENGTH: 2.95, PARABOLIC_EXPONENT: 1.75,
    ENFORCE_RING_OVERLAP: true, RING_OVERLAP_DEGREES: 15.0, INNER_RING_OVERLAP_DEGREES: 2.5,
    INNER_RING_COUNT: 5, MIN_GAP_DEGREES: 6.0, INNER_GAP_DEGREES: 20.0, INNER_GAP_RING_COUNT: 5,
    RING_OVERLAP_FRACTION: null, INNER_OVERLAP_RATIO: null,
  };

  const PRESETS = {
    run11: { label: "Run 11 (CFD baseline)", NUM_RINGS: 30, CUTS_PER_RING: 8, RING_SPACING_EXPONENT: 1.15,
      INNER_RADIUS: 0.75, RING_OVERLAP_DEGREES: 16, INNER_RING_OVERLAP_DEGREES: 14, INNER_RING_COUNT: 6,
      INNER_GAP_DEGREES: 6, RING_OVERLAP_FRACTION: null, INNER_OVERLAP_RATIO: null },
    drop2410: { label: "24-10 (drop test)", NUM_RINGS: 24, CUTS_PER_RING: 8, RING_SPACING_EXPONENT: 1.15,
      INNER_RADIUS: 0.75, RING_OVERLAP_DEGREES: 10, RING_OVERLAP_FRACTION: null, INNER_OVERLAP_RATIO: null },
    gendefault: { label: "Generator default", RING_OVERLAP_FRACTION: null, INNER_OVERLAP_RATIO: null },
  };

  function resolveParams(params) {
    const p = Object.assign({}, DEFAULT_PARAMS, params || {});
    for (const k of ["NUM_RINGS", "CUTS_PER_RING", "INNER_RING_COUNT", "INNER_GAP_RING_COUNT"]) p[k] = Math.round(p[k]);
    if (p.RING_OVERLAP_FRACTION != null) {
      const avail = 180 / p.CUTS_PER_RING - p.MIN_GAP_DEGREES;
      p.RING_OVERLAP_DEGREES = Math.max(0, avail) * p.RING_OVERLAP_FRACTION;
    }
    if (p.INNER_OVERLAP_RATIO != null) p.INNER_RING_OVERLAP_DEGREES = p.INNER_OVERLAP_RATIO * p.RING_OVERLAP_DEGREES;
    p.OUTER_RADIUS = p.PARACHUTE_DIAMETER / 2;
    return p;
  }

  function ringRadius(p, i) {
    const maxR = p.OUTER_RADIUS - p.RIM_WIDTH;
    if (p.NUM_RINGS === 1) return p.INNER_RADIUS;
    let t = i / (p.NUM_RINGS - 1);
    if (p.RING_SPACING_MODE.toLowerCase() === "parabolic") t = Math.pow(t, p.RING_SPACING_EXPONENT);
    return p.INNER_RADIUS + (maxR - p.INNER_RADIUS) * t;
  }
  function cutLength(p, r) {
    const maxR = p.OUTER_RADIUS - p.RIM_WIDTH;
    let t = maxR === p.INNER_RADIUS ? 0 : Math.max(0, Math.min(1, (r - p.INNER_RADIUS) / (maxR - p.INNER_RADIUS)));
    return p.MIN_CUT_LENGTH + (p.MAX_CUT_LENGTH - p.MIN_CUT_LENGTH) * Math.pow(t, p.PARABOLIC_EXPONENT);
  }
  function ringOverlap(p, i) {
    const c = p.INNER_RING_COUNT;
    if (c <= 1 || i >= c - 1) return p.RING_OVERLAP_DEGREES;
    return p.INNER_RING_OVERLAP_DEGREES + (p.RING_OVERLAP_DEGREES - p.INNER_RING_OVERLAP_DEGREES) * (i / (c - 1));
  }
  function ringGap(p, i) {
    const c = p.INNER_GAP_RING_COUNT;
    if (c <= 1 || i >= c - 1) return p.MIN_GAP_DEGREES;
    return p.INNER_GAP_DEGREES + (p.MIN_GAP_DEGREES - p.INNER_GAP_DEGREES) * (i / (c - 1));
  }

  /** Same as generator.compute_rings: returns {rings, arcs}. */
  function computeRings(p) {
    const rings = [], arcs = [];
    for (let i = 0; i < p.NUM_RINGS; i++) {
      const r = ringRadius(p, i), L = cutLength(p, r);
      let cut = r > 0 ? (L / r) / DEG : 0;
      const seg = 360 / p.CUTS_PER_RING, nb = seg / 2;
      const reqOv = ringOverlap(p, i), minGap = ringGap(p, i);
      const required = nb + reqOv, maxAllowed = seg - minGap;
      if (p.ENFORCE_RING_OVERLAP) cut = Math.max(cut, required);
      cut = Math.min(cut, maxAllowed);
      rings.push({ ring_number: i + 1, radius_inches: r, actual_cut_angle_degrees: cut,
        actual_overlap_degrees: cut - nb, actual_gap_degrees: seg - cut, minimum_gap_degrees: minGap,
        requested_overlap_degrees: reqOv, actual_cut_length_inches: r * cut * DEG,
        actual_gap_length_inches: r * (seg - cut) * DEG,
        overlap_was_clamped: p.ENFORCE_RING_OVERLAP && required > maxAllowed });
      const off = (seg - cut) / 2, rot = i % 2 === 0 ? 0 : seg / 2;
      for (let c = 0; c < p.CUTS_PER_RING; c++) {
        const s = c * seg + rot + off;
        arcs.push([r, s, s + cut]);
      }
    }
    return { rings, arcs };
  }

  // ------------------------------------------------------------------
  // Model constants (physical defaults + calibration results)
  // ------------------------------------------------------------------
  const MODEL = {
    PAPER_DENSITY: 800,        // kg/m^3 -> 75 gsm = 0.094 mm
    PAPER_E: 3.5e9,            // Pa, nominal copy-paper modulus
    PAPER_STRENGTH: 45e6,      // Pa, ~4.5 kN/m for 0.1 mm copy paper
    LASER_KERF_IN: 0.008,      // material removed by each cut
    CD_FLAT: 1.17,             // flat disc normal to flow
    CD_CFD_RUN11: 1.083,       // Kiragami_CFD Run 11
    HANG_DEPTH_RUN11_IN: 10.62,
    HANG_PAYLOAD_G: 20,
    REF_AREA_RATIO: 74.95 / (Math.PI * 25), // CFD reference area / flat disc area
    POROSITY_EXP: 1.5,         // Cd ~ (1 - phi)^n for porous canopies
    ZETA: 0.35,                // damping ratio of the canopy "breathing" mode
    // filled in by calibrate():
    STIFF_MULT: 1, CD_SHAPE_A: 0.9, ETA: 1,
  };

  /** Everything about a design that does not depend on load. */
  function buildDesign(params, opts) {
    opts = opts || {};
    const p = resolveParams(params);
    const { rings, arcs } = computeRings(p);
    const gsm = opts.gsm != null ? opts.gsm : 75;
    const t = gsm / 1000 / MODEL.PAPER_DENSITY; // m
    const n = p.CUTS_PER_RING, half = 180 / n;
    const R = p.OUTER_RADIUS, Rcut = R - p.RIM_WIDTH;
    const capR = rings.length > 1 ? rings[0].radius_inches - (rings[1].radius_inches - rings[0].radius_inches) * 0.85 : 0;
    const feasible = rings.length > 1 && capR >= 0.05;
    const layers = [];
    for (let k = 0; k < rings.length - 1; k++) {
      const r1 = rings[k].radius_inches, r2 = rings[k + 1].radius_inches;
      const g1 = rings[k].actual_gap_degrees, g2 = rings[k + 1].actual_gap_degrees;
      const rm = (r1 + r2) / 2, dr = r2 - r1;
      const lIn = Math.max(0.02, rm * (half - g1 / 2 - g2 / 2) * DEG); // free ligament length
      const bIn = Math.max(0.004, dr - MODEL.LASER_KERF_IN);
      const l = lIn * IN, b = bIn * IN;
      const K = 2 * n * MODEL.PAPER_E * b * t ** 3 / l ** 3; // fixed-guided beams in parallel
      layers.push({ k, r1, r2, rm, dr, lIn, bIn, l, b, K, area: Math.PI * (r2 * r2 - r1 * r1) });
    }
    const flatAreaM2 = Math.PI * (R * IN) ** 2;
    const canopyMassKg = gsm * flatAreaM2 / 1000;
    const refAreaM2 = MODEL.REF_AREA_RATIO * flatAreaM2;
    return { p, rings, arcs, layers, t, gsm, R, Rcut, capR, feasible, canopyMassKg, refAreaM2,
      maxDepthIn: layers.reduce((s, L) => s + L.lIn, 0), clamped: rings.filter(r => r.overlap_was_clamped).length };
  }

  /** Layer extension (m) under tension T (N): stiffening tangent law, saturates at ligament length. */
  function layerDelta(L, T) {
    if (T <= 0) return 0;
    const K = L.K * MODEL.STIFF_MULT;
    return (2 * L.l / Math.PI) * Math.atan(Math.PI * T / (2 * K * L.l));
  }

  /**
   * Static shape under a load case.
   *  mode "hang": rim held, payload at centre -> every layer carries T0.
   *  mode "flight": uniform aerodynamic pressure -> T(r) = T0 * (1 - (r/R)^2).
   */
  function shape(d, T0, mode) {
    const z = [0]; let depth = 0, wOpen = 0, Atot = Math.PI * d.R * d.R;
    let maxStress = 0, maxStressLayer = -1;
    const theta = [], stress = [];
    for (const L of d.layers) {
      const T = mode === "hang" ? T0 : T0 * Math.max(0, 1 - (L.rm / d.R) ** 2);
      const dl = layerDelta(L, T);
      depth += dl; z.push(depth / IN);
      const th = Math.asin(Math.min(1, dl / L.l));
      theta.push(th);
      wOpen += L.area * (1 - Math.cos(th));
      const F = T / (2 * d.p.CUTS_PER_RING);
      const s = 3 * F * L.l * Math.cos(th) / (L.b * d.t * d.t) + F * Math.sin(th) / (L.b * d.t);
      stress.push(s);
      if (s > maxStress) { maxStress = s; maxStressLayer = L.k; }
    }
    return { zIn: z, depthIn: depth / IN, theta, stress, porosity: wOpen / Atot, maxStress, maxStressLayer };
  }

  /** >0 stable (restoring), <0 tumbles. alpha = cone half-angle in degrees. */
  function stabilityMargin(alpha) { return Math.max(-0.6, Math.min(1, (82 - alpha) / 30)); }
  function stabilityLabel(alpha) {
    return alpha < 50 ? "Very stable" : alpha < 68 ? "Stable" : alpha < 82 ? "Marginal" : "Tumbles";
  }
  function halfAngle(d, depthIn) { return Math.atan2(d.Rcut, Math.max(depthIn, 1e-6)); }
  function cdRigid(d, depthIn) {
    const s = Math.sin(halfAngle(d, depthIn));
    return MODEL.CD_FLAT * (MODEL.CD_SHAPE_A + (1 - MODEL.CD_SHAPE_A) * s * s);
  }
  function cdReal(d, depthIn, porosity) {
    return MODEL.ETA * cdRigid(d, depthIn) * Math.pow(Math.max(0, 1 - porosity), MODEL.POROSITY_EXP);
  }

  /** Steady descent (closed form: at terminal, drag = total weight). */
  function terminal(d, payloadG, rho) {
    const m = payloadG / 1000 + d.canopyMassKg;
    const Tp = (payloadG / 1000) * G; // T(r) = (D - Wc)(1-(r/R)^2) = Wp(1-(r/R)^2)
    const s = shape(d, Tp, "flight");
    const cd = cdReal(d, s.depthIn, s.porosity);
    const v = Math.sqrt(2 * m * G / (rho * cd * d.refAreaM2));
    const alpha = halfAngle(d, s.depthIn) / DEG;
    return { v, cd, cdRigid: cdRigid(d, s.depthIn), mass: m, ...s, alpha, stability: stabilityLabel(alpha),
      safety: MODEL.PAPER_STRENGTH / Math.max(1, s.maxStress) };
  }

  function airDensity(altM, tempC) {
    const p = 101325 * Math.pow(1 - 2.25577e-5 * altM, 5.25588);
    return p / (287.05 * (tempC + 273.15));
  }

  function rng(seed) { let s = (seed >>> 0) % 2147483647 || 1; return () => (s = s * 16807 % 2147483647) / 2147483647; }
  function gauss(r) { return Math.sqrt(-2 * Math.log(r() + 1e-12)) * Math.cos(2 * Math.PI * r()); }

  /**
   * Time-domain drop. State: height y, vertical speed v (down +), lateral x/vx,
   * canopy depth D (m) with 2nd-order breathing dynamics, tilt angle psi.
   */
  function simulateDrop(d, o) {
    const rho = o.rho, mp = o.payloadG / 1000, mc = d.canopyMassKg, m = mp + mc;
    const A = d.refAreaM2, etaMul = o.etaMul || 1, r = rng(o.seed || 7);
    const dt = 0.002, out = [];
    // Precompute flight depth vs tension for quick lookup
    const Tmax = 6 * mp * G + 0.05, NT = 120, table = [];
    for (let i = 0; i <= NT; i++) { const T = Tmax * i / NT; const s = shape(d, T, "flight"); table.push([T, s.depthIn * IN, s.porosity]); }
    const look = T => {
      const f = Math.min(NT, Math.max(0, T / Tmax * NT)), i = Math.min(NT - 1, Math.floor(f)), a = f - i;
      return [table[i][1] * (1 - a) + table[i + 1][1] * a, table[i][2] * (1 - a) + table[i + 1][2] * a];
    };
    // porosity as a function of depth (monotone in T) for the dynamic state
    const porAt = D => {
      for (let i = 1; i <= NT; i++) if (table[i][1] >= D) {
        const a = (D - table[i - 1][1]) / Math.max(1e-12, table[i][1] - table[i - 1][1]);
        return table[i - 1][2] + a * (table[i][2] - table[i - 1][2]);
      }
      return table[NT][2];
    };
    // breathing frequency from small-load stiffness of the flight shape
    const T1 = mp * G, D1 = look(T1)[0];
    const kEff = T1 / Math.max(D1, 1e-4);
    const omega = Math.min(60, Math.max(4, Math.sqrt(kEff / (0.5 * mc + 0.15 * mp))));
    let y = o.height, v = 0, x = 0, vx = 0, t = 0, psi = (o.tiltDeg || 0) * DEG, dpsi = 0;
    let D = o.release === "flat" ? 0 : (shape(d, mp * G, "hang").depthIn * IN), dD = 0;
    let gust = 0;
    const tauG = 0.6;
    while (y > 0 && t < 120) {
      const Din = D / IN;
      const phi = porAt(D);
      const cd = cdReal(d, Din, phi) * etaMul;
      const drag = 0.5 * rho * cd * A * v * Math.abs(v);
      // lateral: wind with Ornstein-Uhlenbeck gusts
      gust += (-gust / tauG) * dt + (o.gust || 0) * Math.sqrt(2 * dt / tauG) * gauss(r);
      const wind = (o.wind || 0) + gust;
      const rel = wind - vx;
      const sideA = Math.max(A * 0.15, 2 * d.Rcut * IN * Din * 0.5 + 0.1 * A);
      const fx = 0.5 * rho * 1.0 * sideA * rel * Math.abs(rel) * (1 - phi);
      // canopy breathing: tension target from current drag
      const Ttarget = Math.max(0, drag - mc * G) + 0; // load carried through the lattice
      const Deq = look(Ttarget)[0];
      const ddD = omega * omega * (Deq - D) - 2 * MODEL.ZETA * omega * dD;
      // tilt: restoring moment from the cone (CP above CG); shallow cones lose it and tumble
      const alpha = halfAngle(d, Din) / DEG;
      const marg = stabilityMargin(alpha);
      const arm = (0.35 * D + 0.02) * marg;
      const Ipsi = m * (0.25 * (d.R * IN) ** 2 + 0.01);
      const kPsi = drag * arm / Ipsi;
      const ddpsi = -kPsi * Math.sin(psi) - 0.3 * Math.sqrt(Math.abs(kPsi) + 4) * dpsi
        + 0.15 * gauss(r) * (o.gust || 0) / Math.sqrt(dt) * 0.02;
      // drag drops and the canopy glides when tilted
      const fPsi = Math.cos(psi) ** 2 + 0.35 * Math.sin(psi) ** 2;
      const dragV = drag * fPsi;
      const glide = drag * 0.5 * Math.sin(2 * psi) * 0.5;
      // integrate (semi-implicit Euler)
      const a = G - dragV / m;
      v += a * dt; y -= v * dt;
      vx += (fx + glide) / m * dt; x += vx * dt;
      dD += ddD * dt; D = Math.max(0, D + dD * dt);
      dpsi += ddpsi * dt; psi += dpsi * dt;
      psi = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, psi));
      t += dt;
      if (out.length === 0 || t - out[out.length - 1].t >= 0.01 - 1e-9 || y <= 0)
        out.push({ t, y: Math.max(0, y), v, x, D: D / IN, cd: cd * (Math.cos(psi) ** 2 + 0.35 * Math.sin(psi) ** 2), phi, psi, wind });
    }
    return { samples: out, time: t, drift: x, omega };
  }

  // ------------------------------------------------------------------
  // Calibration
  // ------------------------------------------------------------------
  function bisect(f, lo, hi, iters, logScale) {
    for (let i = 0; i < (iters || 80); i++) {
      const mid = logScale ? Math.sqrt(lo * hi) : 0.5 * (lo + hi);
      if (f(mid) > 0) hi = mid; else lo = mid;
    }
    return logScale ? Math.sqrt(lo * hi) : 0.5 * (lo + hi);
  }

  const DROP_TESTS_DEFAULT = [
    { name: "24-10", preset: "drop2410", payloadG: 20, gsm: 75, heightM: 4.937, timeS: 1.322 },
  ];

  function calibrate(dropTests) {
    // 1) stiffness multiplier from the Run 11 hang test
    const d11 = buildDesign(PRESETS.run11, { gsm: 75 });
    const Th = MODEL.HANG_PAYLOAD_G / 1000 * G;
    MODEL.STIFF_MULT = bisect(sm => { MODEL.STIFF_MULT = sm; return MODEL.HANG_DEPTH_RUN11_IN - shape(d11, Th, "hang").depthIn; }, 1e-4, 1e4, 120, true);
    // 2) rigid-lattice shape factor so the CFD shape gives Run 11's Cd
    const s = Math.sin(halfAngle(d11, MODEL.HANG_DEPTH_RUN11_IN));
    MODEL.CD_SHAPE_A = (MODEL.CD_CFD_RUN11 / MODEL.CD_FLAT - s * s) / (1 - s * s);
    // 3) real-world efficiency eta from drop tests (least squares on time)
    const tests = (dropTests || DROP_TESTS_DEFAULT).filter(t => t.heightM > 0 && t.timeS > 0);
    const err = eta => {
      MODEL.ETA = eta; let e = 0;
      for (const tt of tests) {
        const d = buildDesign(tt.params || PRESETS[tt.preset], { gsm: tt.gsm });
        const sim = simulateDrop(d, { rho: tt.rho || 1.196, payloadG: tt.payloadG, height: tt.heightM, release: "hang", tiltDeg: 0 });
        e += (sim.time - tt.timeS) ** 2;
      }
      return e;
    };
    if (tests.length) {
      // golden-section search on eta in [0.05, 3]
      let a = 0.05, b = 3, gr = (Math.sqrt(5) - 1) / 2;
      let c = b - gr * (b - a), dd = a + gr * (b - a), fc = err(c), fd = err(dd);
      for (let i = 0; i < 60; i++) {
        if (fc < fd) { b = dd; dd = c; fd = fc; c = b - gr * (b - a); fc = err(c); }
        else { a = c; c = dd; fc = fd; dd = a + gr * (b - a); fd = err(dd); }
      }
      MODEL.ETA = 0.5 * (a + b);
      MODEL.FIT_RMS = Math.sqrt(err(MODEL.ETA) / tests.length);
    }
    return Object.assign({}, MODEL);
  }

  /** Same as velocity/estimator.terminal_velocity_from_drop (fall from rest, quadratic drag). */
  function terminalFromDrop(h, t) {
    if (t <= Math.sqrt(2 * h / G)) return Infinity;
    const dropTime = vt => { const x = G * h / vt / vt; return x > 700 ? h / vt : (vt / G) * Math.acosh(Math.exp(x)); };
    let lo = 1e-3, hi = 1e3;
    for (let i = 0; i < 200; i++) { const mid = 0.5 * (lo + hi); if (dropTime(mid) > t) lo = mid; else hi = mid; }
    return 0.5 * (lo + hi);
  }

  const api = { G, IN, DEG, DEFAULT_PARAMS, PRESETS, MODEL, DROP_TESTS_DEFAULT, resolveParams, computeRings,
    buildDesign, shape, stabilityMargin, stabilityLabel, cdRigid, cdReal, terminal, simulateDrop, calibrate, airDensity, terminalFromDrop, rng, gauss, halfAngle };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.KP = api;
})(typeof window !== "undefined" ? window : globalThis);
