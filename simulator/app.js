/* Kirigami Drop Lab UI. Depends on physics.js (window.KP) and three.js r128. */
{
const K = window.KP;
const $ = id => document.getElementById(id);
const fmt = (x, n = 2) => (x == null || !isFinite(x)) ? "–" : Number(x).toFixed(n);
const cssProbe = document.createElement("i"); cssProbe.style.display = "none"; document.body.appendChild(cssProbe);
const css = v => { cssProbe.style.color = `var(${v})`; return getComputedStyle(cssProbe).color; };
const rgbOf = v => (css(v).match(/[\d.]+/g) || [0, 0, 0]).slice(0, 3).map(Number);
const store = {
  get(k, d) { try { const v = localStorage.getItem("kdl:" + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("kdl:" + k, JSON.stringify(v)); } catch (e) {} },
};

// ------------------------------------------------------------------ state
const SEARCH = [
  { key: "NUM_RINGS", label: "Rings", min: 16, max: 36, step: 1, int: true },
  { key: "CUTS_PER_RING", label: "Cuts per ring", min: 4, max: 12, step: 1, int: true },
  { key: "RING_SPACING_EXPONENT", label: "Spacing exponent", min: 0.6, max: 1.5, step: 0.01 },
  { key: "RING_OVERLAP_FRACTION", label: "Overlap fraction", min: 0.2, max: 1, step: 0.01 },
  { key: "INNER_RADIUS", label: "Inner radius (in)", min: 0.5, max: 1.25, step: 0.01 },
];
const FLIGHT = [
  { key: "payloadG", label: "Payload (g)", min: 2, max: 80, step: 0.5, def: 20 },
  { key: "gsm", label: "Paper (gsm)", min: 40, max: 200, step: 1, def: 75 },
  { key: "heightM", label: "Drop height (m)", min: 1, max: 60, step: 0.1, def: 4.937 },
  { key: "altM", label: "Site altitude (m)", min: 0, max: 3000, step: 10, def: 0 },
  { key: "tempC", label: "Air temp (°C)", min: -10, max: 40, step: 0.5, def: 21.5 },
  { key: "wind", label: "Wind (m/s)", min: 0, max: 8, step: 0.1, def: 0 },
  { key: "gust", label: "Gustiness (m/s)", min: 0, max: 3, step: 0.05, def: 0 },
  { key: "tiltDeg", label: "Release tilt (°)", min: 0, max: 45, step: 1, def: 3 },
];
let design = Object.assign({}, K.PRESETS.run11);
let flight = {}; FLIGHT.forEach(f => flight[f.key] = f.def);
flight.release = "hang";
Object.assign(flight, store.get("flight", {}));
const savedDesign = store.get("design", null);
if (savedDesign) design = savedDesign;
let dropTests = store.get("dropTests", null) || K.DROP_TESTS_DEFAULT.map(t => Object.assign({}, t, { params: Object.assign({}, K.PRESETS[t.preset]) }));

let D = null, TERM = null, SIM = null, GHOST = null, colorMode = "paper";
const rho = () => K.airDensity(flight.altM, flight.tempC);

function overlapFraction(p) {
  const r = K.resolveParams(p), avail = 180 / r.CUTS_PER_RING - r.MIN_GAP_DEGREES;
  return avail > 0 ? Math.min(1, r.RING_OVERLAP_DEGREES / avail) : 0;
}

// ------------------------------------------------------------------ controls
function sliderRow(def, value, onInput) {
  const id = "in_" + def.key;
  const row = document.createElement("label");
  row.className = "ctl";
  row.innerHTML = `<span class="ctl-l">${def.label}</span><output id="${id}_o"></output>
    <input type="range" id="${id}" min="${def.min}" max="${def.max}" step="${def.step}">`;
  const inp = row.querySelector("input"), out = row.querySelector("output");
  const show = v => out.textContent = def.int ? String(Math.round(v)) : (def.step < 0.1 ? Number(v).toFixed(2) : Number(v).toFixed(def.step < 1 ? 1 : 0));
  inp.value = value; show(value);
  inp.addEventListener("input", () => { show(+inp.value); onInput(+inp.value); });
  return row;
}
function buildControls() {
  const dc = $("designCtl"); dc.innerHTML = "";
  SEARCH.forEach(s => {
    const val = s.key === "RING_OVERLAP_FRACTION" ? (design.RING_OVERLAP_FRACTION ?? overlapFraction(design)) : (design[s.key] ?? K.DEFAULT_PARAMS[s.key]);
    dc.appendChild(sliderRow(s, val, v => {
      if (s.key === "RING_OVERLAP_FRACTION") {
        design.RING_OVERLAP_FRACTION = v; if (design.INNER_OVERLAP_RATIO == null) design.INNER_OVERLAP_RATIO = 2.5 / 15;
      } else design[s.key] = s.int ? Math.round(v) : v;
      $("preset").value = "custom";
      schedule();
    }));
  });
  const fc = $("flightCtl"); fc.innerHTML = "";
  FLIGHT.forEach(f => fc.appendChild(sliderRow(f, flight[f.key], v => { flight[f.key] = v; schedule(); })));
  $("release").value = flight.release;
}
$("preset").addEventListener("change", e => {
  const k = e.target.value; if (!K.PRESETS[k]) return;
  design = Object.assign({}, K.PRESETS[k]); buildControls(); recompute(true);
});
$("release").addEventListener("change", e => { flight.release = e.target.value; recompute(true); });
$("resetFlight").addEventListener("click", () => { FLIGHT.forEach(f => flight[f.key] = f.def); flight.release = "hang"; buildControls(); recompute(true); });

let pending = null;
function schedule() { clearTimeout(pending); pending = setTimeout(() => recompute(true), 60); }

// ------------------------------------------------------------------ recompute
function recompute(resetPlay) {
  store.set("design", design); store.set("flight", flight);
  D = K.buildDesign(design, { gsm: flight.gsm });
  TERM = K.terminal(D, flight.payloadG, rho());
  if (SIM) GHOST = { samples: SIM.samples, label: lastLabel };
  SIM = D.feasible ? K.simulateDrop(D, Object.assign({ rho: rho(), height: flight.heightM, seed: 11 }, flight)) : null;
  lastLabel = describe();
  renderStats(); buildCanopy(); drawPattern(); drawCharts(); drawExplorer(); drawPlanner();
  if (resetPlay) { play.t = 0; play.running = false; setPlayLabel(); }
}
let lastLabel = "";
function describe() { const p = D.p; return `${p.NUM_RINGS}r × ${p.CUTS_PER_RING}c, s${p.RING_SPACING_EXPONENT.toFixed(2)}, ov ${p.RING_OVERLAP_DEGREES.toFixed(1)}°`; }

function renderStats() {
  const ok = D.feasible;
  $("infeasible").hidden = ok;
  const hang = K.shape(D, flight.payloadG / 1000 * K.G, "hang");
  const vals = {
    st_v: fmt(TERM.v, 2), st_t: SIM ? fmt(SIM.time, 2) : "–", st_cd: fmt(TERM.cd, 3), st_cdr: fmt(TERM.cdRigid, 3),
    st_depth: fmt(TERM.depthIn, 1), st_hang: fmt(hang.depthIn, 1), st_phi: fmt(TERM.porosity * 100, 1),
    st_sf: fmt(TERM.safety, 1), st_stab: TERM.stability, st_alpha: fmt(TERM.alpha, 0), st_mass: fmt(TERM.mass * 1000, 1),
    st_uz: fmt(-TERM.v, 3), st_drift: SIM ? fmt(SIM.drift, 2) : "–", st_rho: fmt(rho(), 3),
    st_clamp: String(D.clamped), st_desc: describe(),
  };
  for (const k in vals) { const el = $(k); if (el) el.textContent = vals[k]; }
  $("st_sf").parentElement.dataset.warn = TERM.safety < 1.5 ? "1" : "";
  $("st_stab").parentElement.dataset.warn = TERM.stability === "Tumbles" ? "1" : "";
  $("heroTime").textContent = SIM ? `${fmt(SIM.time, 2)} s` : "–";
  $("heroH").textContent = fmt(flight.heightM, 2); $("heroV").textContent = fmt(TERM.v, 2);
  $("calibLine").textContent = `η = ${fmt(K.MODEL.ETA, 3)} · stiffness × ${fmt(K.MODEL.STIFF_MULT, 2)} · ${dropTests.length} drop test${dropTests.length === 1 ? "" : "s"}`;
}

// ------------------------------------------------------------------ 3D view
const view = $("view");
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
view.prepend(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 1, 0.5, 5000);
scene.add(new THREE.HemisphereLight(0xffffff, 0x5a6a8a, 0.9));
const sun = new THREE.DirectionalLight(0xffffff, 0.75); sun.position.set(40, 80, 30); scene.add(sun);
const world = new THREE.Group(); scene.add(world);
const rig = new THREE.Group(); world.add(rig);          // follows the parachute
const tiltG = new THREE.Group(); rig.add(tiltG);
const canopyMat = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.85, metalness: 0 });
let canopyMesh = null, canopyGeo = null, strips = [];
const payload = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.9, 0.9), new THREE.MeshStandardMaterial({ color: 0x1240e0, roughness: 0.5 }));
tiltG.add(payload);
const stringGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, -1, 0)]);
tiltG.add(new THREE.Line(stringGeo, new THREE.LineBasicMaterial({ color: 0x333333 })));
payload.position.y = -1.6;

// ground + metre ruler
const groundTex = (() => {
  const c = document.createElement("canvas"); c.width = c.height = 256; const g = c.getContext("2d");
  g.fillStyle = "#cfd8c4"; g.fillRect(0, 0, 256, 256); g.strokeStyle = "#a9b79c"; g.lineWidth = 2;
  for (let i = 0; i <= 256; i += 32) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke(); g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(40, 40); return t;
})();
const ground = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.MeshStandardMaterial({ map: groundTex, roughness: 1 }));
ground.rotation.x = -Math.PI / 2; world.add(ground);
const ruler = new THREE.Group(); world.add(ruler);
function label(text) {
  const c = document.createElement("canvas"); c.width = 128; c.height = 48; const g = c.getContext("2d");
  g.font = "600 30px Inter, sans-serif"; g.fillStyle = "#0b1020"; g.fillText(text, 6, 34);
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthTest: false }));
  s.scale.set(10, 3.75, 1); return s;
}
function buildRuler() {
  while (ruler.children.length) ruler.remove(ruler.children[0]);
  const H = flight.heightM, IN = 39.37;
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, H * IN, 8), new THREE.MeshStandardMaterial({ color: 0x1240e0 }));
  pole.position.set(-22, H * IN / 2, 0); ruler.add(pole);
  const step = H > 20 ? 5 : 1;
  for (let m = 0; m <= H + 1e-6; m += step) {
    const tick = new THREE.Mesh(new THREE.BoxGeometry(4, 0.3, 0.3), new THREE.MeshStandardMaterial({ color: 0x0b1020 }));
    tick.position.set(-22, m * IN, 0); ruler.add(tick);
    const l = label(m + " m"); l.position.set(-30, m * IN + 1, 0); ruler.add(l);
  }
  const plat = new THREE.Mesh(new THREE.BoxGeometry(6, 0.4, 6), new THREE.MeshStandardMaterial({ color: 0x8a94a8 }));
  plat.position.set(-22, H * IN + 14, 0); ruler.add(plat);
}

// air streaks (relative wind)
const NSTREAK = 260, streakPos = new Float32Array(NSTREAK * 6), streakSeed = [];
const streakGeo = new THREE.BufferGeometry(); streakGeo.setAttribute("position", new THREE.BufferAttribute(streakPos, 3));
const streaks = new THREE.LineSegments(streakGeo, new THREE.LineBasicMaterial({ color: 0x1240e0, transparent: true, opacity: 0.35 }));
rig.add(streaks);
{ const r = K.rng(5); for (let i = 0; i < NSTREAK; i++) { const a = r() * Math.PI * 2, rr = 3 + Math.sqrt(r()) * 26; streakSeed.push([Math.cos(a) * rr, (r() - 0.5) * 90, Math.sin(a) * rr]); } }
function updateStreaks(v, dt) {
  const len = Math.min(14, v * 1.6);
  for (let i = 0; i < NSTREAK; i++) {
    const s = streakSeed[i]; s[1] += v * 39.37 * dt * 0.35; if (s[1] > 45) s[1] -= 90;
    streakPos.set([s[0], s[1], s[2], s[0], s[1] - len, s[2]], i * 6);
  }
  streakGeo.attributes.position.needsUpdate = true;
  streaks.visible = v > 0.05;
}

function buildCanopy() {
  if (canopyMesh) { tiltG.remove(canopyMesh); canopyGeo.dispose(); }
  strips = [];
  const rings = D.rings, n = D.p.CUTS_PER_RING, seg = 360 / n, half = seg / 2, N = rings.length;
  if (!D.feasible) { canopyMesh = null; return; }
  const r = rings.map(x => x.radius_inches), gap = rings.map(x => x.actual_gap_degrees);
  const kerf = 0.85, w = k => k < N - 1 ? (r[k + 1] - r[k]) * kerf : (r[N - 1] - r[N - 2]) * kerf;
  const add = (o) => strips.push(o);
  for (let k = 0; k < N; k++) {
    const wb = w(k) + (k > 0 ? w(k - 1) : w(k)), stg = k % 2 === 0 ? 0 : half;
    for (let i = 0; i < n; i++) {
      const thc = i * seg + stg, thL = thc - gap[k] / 2, thR = thc + gap[k] / 2;
      add({ a: k, b: k, wa: wb, wb: wb, t1: thL, t2: thR, segs: 2, layer: -1, stressLayer: Math.min(k, N - 2) });
      if (k === 0 || k === N - 1) add({ a: k, b: k, wa: wb, wb: wb, t1: thR, t2: (i + 1) * seg + stg - gap[k] / 2, segs: 4, layer: -1, stressLayer: Math.min(k, N - 2) });
      if (k < N - 1) {
        add({ a: k + 1, b: k, wa: w(k + 1), wb: w(k), t1: thc - half + gap[k + 1] / 2, t2: thL, segs: 4, layer: k, stressLayer: k });
        add({ a: k, b: k + 1, wa: w(k), wb: w(k + 1), t1: thR, t2: thc + half - gap[k + 1] / 2, segs: 4, layer: k, stressLayer: k });
      }
    }
  }
  // rim band and centre cap
  const capR = Math.max(0.05, r[0] - w(0));
  add({ ring: true, rIn: r[N - 1] + w(N - 1) * 0.5, rOut: D.R, a: N - 1, segs: 64, layer: -1, stressLayer: N - 2 });
  add({ ring: true, rIn: 0.0, rOut: capR, a: 0, segs: 48, layer: -1, stressLayer: 0 });
  let nv = 0, ni = 0;
  for (const s of strips) { s.v0 = nv; nv += 2 * (s.segs + 1); ni += 6 * s.segs; }
  canopyGeo = new THREE.BufferGeometry();
  canopyGeo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(nv * 3), 3));
  canopyGeo.setAttribute("color", new THREE.BufferAttribute(new Float32Array(nv * 3), 3));
  const idx = new (nv > 65535 ? Uint32Array : Uint16Array)(ni); let q = 0;
  for (const s of strips) for (let j = 1; j <= s.segs; j++) {
    const v = s.v0 + j * 2; idx.set([v - 2, v - 1, v, v - 1, v + 1, v], q); q += 6;
  }
  canopyGeo.setIndex(new THREE.BufferAttribute(idx, 1));
  canopyMesh = new THREE.Mesh(canopyGeo, canopyMat); tiltG.add(canopyMesh);
  setShape(K.shape(D, flight.payloadG / 1000 * K.G, flight.release === "flat" ? "flight" : "hang"), flight.release === "flat" ? 0 : 1);
}

const shapeCache = { T: [], S: [] };
function shapeForDepth(depthIn) {
  // flight-mode shape whose total depth matches depthIn (bisection on tension)
  let lo = 0, hi = 2;
  let s = K.shape(D, hi, "flight"); let it = 0;
  while (s.depthIn < depthIn && it++ < 8) { hi *= 3; s = K.shape(D, hi, "flight"); }
  for (let i = 0; i < 28; i++) { const m = 0.5 * (lo + hi); s = K.shape(D, m, "flight"); if (s.depthIn > depthIn) hi = m; else lo = m; }
  return s;
}

const tmpC = new THREE.Color();
function stressColor(x, out) {
  // 0..1+ of strength: paper white -> cobalt -> red
  const a = Math.min(1, x / 0.66);
  if (x < 0.66) out.setRGB(0.95 - 0.88 * a, 0.96 - 0.71 * a, 0.98 - 0.1 * a);
  else { const b = Math.min(1, (x - 0.66) / 0.34); out.setRGB(0.07 + 0.88 * b, 0.25 - 0.1 * b, 0.88 - 0.7 * b); }
  return out;
}
function setShape(s, factor) {
  if (!canopyGeo) return;
  const pos = canopyGeo.attributes.position.array, col = canopyGeo.attributes.color.array;
  const z = s.zIn.map(v => v * factor), th = s.theta, r = D.rings.map(x => x.radius_inches), N = r.length;
  const zAt = rr => { // interpolate height at a radius between rings (cap/rim use the ring height)
    if (rr <= r[0]) return z[0]; if (rr >= r[N - 1]) return z[N - 1];
    let k = 0; while (k < N - 2 && r[k + 1] < rr) k++; const a = (rr - r[k]) / (r[k + 1] - r[k]); return z[k] + a * (z[k + 1] - z[k]);
  };
  for (const s2 of strips) {
    const st = (s.stress[s2.stressLayer] || 0) / K.MODEL.PAPER_STRENGTH;
    if (colorMode === "stress") stressColor(st, tmpC); else tmpC.setRGB(0.97, 0.96, 0.93);
    if (s2.layer >= 0 && colorMode === "paper") tmpC.setRGB(0.93, 0.92, 0.88);
    for (let j = 0; j <= s2.segs; j++) {
      const t = j / s2.segs, base = (s2.v0 + 2 * j) * 3;
      let p1, p2;
      if (s2.ring) {
        const ang = t * Math.PI * 2, y = s2.rIn === 0 ? z[0] : zAt(s2.rIn);
        p1 = [s2.rIn * Math.cos(ang), y, s2.rIn * Math.sin(ang)]; p2 = [s2.rOut * Math.cos(ang), y, s2.rOut * Math.sin(ang)];
      } else {
        const ra = r[s2.a], rb = r[s2.b], rr = ra + t * (rb - ra), y = z[s2.a] + t * (z[s2.b] - z[s2.a]);
        const ang = (s2.t1 + t * (s2.t2 - s2.t1)) * Math.PI / 180, ww = (s2.wa + t * (s2.wb - s2.wa)) / 2;
        const tw = s2.layer >= 0 ? (th[s2.layer] || 0) * factor : 0;
        const cx = rr * Math.cos(ang), cz = rr * Math.sin(ang), dx = Math.cos(ang) * Math.cos(tw), dy = Math.sin(tw), dz = Math.sin(ang) * Math.cos(tw);
        p1 = [cx - dx * ww, y - dy * ww, cz - dz * ww]; p2 = [cx + dx * ww, y + dy * ww, cz + dz * ww];
      }
      pos.set(p1, base); pos.set(p2, base + 3);
      col.set([tmpC.r, tmpC.g, tmpC.b], base); col.set([tmpC.r, tmpC.g, tmpC.b], base + 3);
    }
  }
  canopyGeo.attributes.position.needsUpdate = true; canopyGeo.attributes.color.needsUpdate = true;
  canopyGeo.computeVertexNormals();
  const top = z[0];
  payload.position.y = top - 1.6;
  stringGeo.attributes.position.setXYZ(0, 0, top, 0); stringGeo.attributes.position.setXYZ(1, 0, top - 1.2, 0);
  stringGeo.attributes.position.needsUpdate = true;
}

// camera orbit
const cam = { th: 0.7, ph: 1.25, r: 42, auto: true };
let drag = null;
view.addEventListener("pointerdown", e => { if (e.target.closest("button,select,.playbar")) return; drag = { x: e.clientX, y: e.clientY }; view.setPointerCapture(e.pointerId); cam.auto = false; });
view.addEventListener("pointermove", e => { if (!drag) return; cam.th -= (e.clientX - drag.x) * 0.008; cam.ph = Math.max(0.15, Math.min(2.9, cam.ph - (e.clientY - drag.y) * 0.008)); drag = { x: e.clientX, y: e.clientY }; });
view.addEventListener("pointerup", () => drag = null);
view.addEventListener("wheel", e => { e.preventDefault(); cam.r = Math.max(14, Math.min(400, cam.r * Math.exp(e.deltaY * 0.001))); }, { passive: false });

// playback
const play = { t: 0, running: false, speed: 1 };
function setPlayLabel() { $("playBtn").textContent = play.running ? "Pause" : (play.t > 0 && SIM && play.t < SIM.time ? "Resume" : "Drop it"); }
$("playBtn").addEventListener("click", () => {
  if (!SIM) return;
  if (!play.running && play.t >= SIM.time) play.t = 0;
  play.running = !play.running; setPlayLabel();
});
$("restartBtn").addEventListener("click", () => { play.t = 0; play.running = true; setPlayLabel(); });
document.querySelectorAll("[data-speed]").forEach(b => b.addEventListener("click", () => {
  play.speed = +b.dataset.speed; document.querySelectorAll("[data-speed]").forEach(x => x.setAttribute("aria-pressed", x === b));
}));
$("colorMode").addEventListener("change", e => { colorMode = e.target.value; frame(0, true); });

function sampleAt(t) {
  const S = SIM.samples; if (!S.length) return null;
  if (t <= S[0].t) return S[0];
  let lo = 0, hi = S.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (S[m].t < t) lo = m; else hi = m; }
  const a = (t - S[lo].t) / Math.max(1e-9, S[hi].t - S[lo].t), o = {};
  for (const k in S[lo]) o[k] = S[lo][k] + a * (S[hi][k] - S[lo][k]);
  return o;
}
let lastShapeDepth = -1, lastNow = performance.now(), idleSpin = 0;
function frame(dt, force) {
  const IN = 39.37;
  let y = flight.heightM, v = 0, depth = null, psi = (flight.tiltDeg || 0) * Math.PI / 180, x = 0, sm = null;
  if (SIM) {
    if (play.running) { play.t += dt * play.speed; if (play.t >= SIM.time) { play.t = SIM.time; play.running = false; setPlayLabel(); } }
    sm = sampleAt(play.t);
    if (sm && (play.t > 0)) { y = sm.y; v = sm.v; depth = sm.D; psi = sm.psi; x = sm.x; }
  }
  rig.position.set(x * IN, y * IN + (depth == null ? 0 : 0), 0);
  tiltG.rotation.z = psi;
  if (D && D.feasible) {
    if (depth == null) { if (force || lastShapeDepth !== -2) { buildCanopyShapeIdle(); lastShapeDepth = -2; } }
    else if (Math.abs(depth - lastShapeDepth) > 0.01 || force) { setShape(shapeForDepth(depth), 1); lastShapeDepth = depth; }
  }
  // canopy origin: put the cap at the payload height, lift so rim sits above
  tiltG.position.y = 1.6;
  updateStreaks(v, dt);
  if (cam.auto && !play.running) idleSpin += dt * 0.15;
  const target = new THREE.Vector3(rig.position.x, rig.position.y + 4, 0);
  const th = cam.th + idleSpin;
  camera.position.set(target.x + cam.r * Math.sin(cam.ph) * Math.cos(th), target.y + cam.r * Math.cos(cam.ph), target.z + cam.r * Math.sin(cam.ph) * Math.sin(th));
  camera.lookAt(target);
  // HUD
  $("hud_t").textContent = fmt(play.t, 2); $("hud_y").textContent = fmt(y, 2); $("hud_v").textContent = fmt(v, 2);
  $("hud_d").textContent = depth == null ? "–" : fmt(depth, 1); $("hud_cd").textContent = sm && play.t > 0 ? fmt(sm.cd, 3) : "–";
  $("hud_psi").textContent = fmt(Math.abs(psi) * 180 / Math.PI, 0);
  if (play.running || force) drawCursor();
}
function buildCanopyShapeIdle() {
  const hang = flight.release !== "flat";
  setShape(K.shape(D, flight.payloadG / 1000 * K.G, hang ? "hang" : "flight"), hang ? 1 : 0);
}
function resize() {
  const w = view.clientWidth, h = view.clientHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(view);
function bgColors() {
  const dark = matchMedia("(prefers-color-scheme: dark)").matches && document.documentElement.dataset.theme !== "light" || document.documentElement.dataset.theme === "dark";
  scene.background = new THREE.Color(dark ? 0x0e1426 : 0xdfe7ff);
  scene.fog = new THREE.Fog(dark ? 0x0e1426 : 0xdfe7ff, 300, 1600);
}
bgColors();
function loop(now) {
  const dt = Math.min(0.05, (now - lastNow) / 1000); lastNow = now;
  frame(dt, false); renderer.render(scene, camera); requestAnimationFrame(loop);
}

// ------------------------------------------------------------------ charts
function canvasCtx(c) {
  const dpr = Math.min(2, window.devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight;
  if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
  const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h); return { g, w, h };
}
const CHARTS = [
  { id: "ch_y", key: "y", label: "Height (m)" },
  { id: "ch_v", key: "v", label: "Speed (m/s)" },
  { id: "ch_D", key: "D", label: "Cone depth (in)" },
  { id: "ch_cd", key: "cd", label: "Real Cd" },
];
function niceMax(x) { const p = Math.pow(10, Math.floor(Math.log10(x || 1))); for (const m of [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= x) return m * p; return 10 * p; }
function drawLineChart(c, series, opt) {
  const { g, w, h } = canvasCtx(c), L = 40, R = 10, T = 10, B = 22;
  const ink = css("--ink"), mute = css("--mute"), rule = css("--rule");
  let xmax = opt.xmax, ymax = opt.ymax, ymin = opt.ymin || 0;
  if (xmax == null) xmax = niceMax(Math.max(...series.map(s => s.pts.length ? s.pts[s.pts.length - 1][0] : 0)));
  if (ymax == null) ymax = niceMax(Math.max(1e-3, ...series.flatMap(s => s.pts.map(p => p[1]))));
  const X = x => L + (w - L - R) * x / xmax, Y = y => T + (h - T - B) * (1 - (y - ymin) / (ymax - ymin));
  g.font = "12px Inter, system-ui, sans-serif"; g.fillStyle = mute; g.strokeStyle = rule; g.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const yv = ymin + (ymax - ymin) * i / 4; g.beginPath(); g.moveTo(L, Y(yv)); g.lineTo(w - R, Y(yv)); g.stroke();
    g.textAlign = "right"; g.fillText(+yv.toPrecision(3), L - 5, Y(yv) + 4);
  }
  g.textAlign = "center";
  const xs = w < 300 ? 2 : 4;
  for (let i = 0; i <= xs; i++) { const xv = xmax * i / xs; g.fillText(+xv.toPrecision(3) + (i === xs ? (opt.xunit || " s") : ""), X(xv), h - 6); }
  for (const s of series) {
    g.strokeStyle = s.color; g.lineWidth = s.width || 2; g.setLineDash(s.dash || []); g.beginPath();
    s.pts.forEach((p, i) => i ? g.lineTo(X(p[0]), Y(p[1])) : g.moveTo(X(p[0]), Y(p[1]))); g.stroke(); g.setLineDash([]);
    if (s.dots) { g.fillStyle = s.color; s.pts.forEach(p => { g.beginPath(); g.arc(X(p[0]), Y(p[1]), s.dots, 0, 7); g.fill(); }); }
  }
  if (opt.hlines) for (const hl of opt.hlines) {
    g.strokeStyle = hl.color; g.setLineDash([4, 4]); g.lineWidth = 1; g.beginPath(); g.moveTo(L, Y(hl.y)); g.lineTo(w - R, Y(hl.y)); g.stroke(); g.setLineDash([]);
    g.fillStyle = hl.color; g.textAlign = "right"; g.fillText(hl.label, w - R - 2, Y(hl.y) - 4);
  }
  return { X, Y, L, R, T, B, w, h, g };
}
const chartState = {};
function drawCharts() {
  const acc = css("--acc"), ghost = css("--ghost");
  for (const ch of CHARTS) {
    const series = [];
    if (GHOST) series.push({ pts: thin(GHOST.samples).map(s => [s.t, s[ch.key]]), color: ghost, width: 1.5 });
    if (SIM) series.push({ pts: thin(SIM.samples).map(s => [s.t, s[ch.key]]), color: acc });
    const all = [...(SIM ? SIM.samples : []), ...(GHOST ? GHOST.samples : [])];
    const xmax = niceMax(Math.max(0.1, ...all.map(s => s.t)));
    const ymax = niceMax(Math.max(1e-3, ...all.map(s => s[ch.key])));
    chartState[ch.id] = drawLineChart($(ch.id), series, { xmax, ymax, hlines: ch.key === "v" && TERM ? [{ y: TERM.v, label: "terminal " + fmt(TERM.v, 2), color: css("--mute") }] : null });
    chartState[ch.id].img = chartState[ch.id].g.getImageData(0, 0, $(ch.id).width, $(ch.id).height);
  }
  $("ghostKey").hidden = !GHOST; $("ghostLabel").textContent = GHOST ? GHOST.label : "";
}
function thin(S) { const n = Math.ceil(S.length / 400); return S.filter((_, i) => i % n === 0 || i === S.length - 1); }
function drawCursor() {
  if (!SIM) return;
  for (const ch of CHARTS) {
    const st = chartState[ch.id]; if (!st || !st.img) continue;
    const g = st.g; g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.putImageData(st.img, 0, 0); g.restore();
    if (play.t <= 0) continue;
    const sm = sampleAt(play.t); g.strokeStyle = css("--ink"); g.lineWidth = 1;
    g.beginPath(); g.moveTo(st.X(play.t), st.T); g.lineTo(st.X(play.t), st.h - st.B); g.stroke();
    g.fillStyle = css("--acc"); g.beginPath(); g.arc(st.X(play.t), st.Y(sm[ch.key]), 4, 0, 7); g.fill();
  }
}

// ------------------------------------------------------------------ flat pattern
function drawPattern() {
  const svg = $("pattern"), R = D.R, pad = 0.15;
  const arcs = D.arcs.map(([r, a1, a2]) => {
    const p = a => [r * Math.cos(a * Math.PI / 180), -r * Math.sin(a * Math.PI / 180)];
    const [x1, y1] = p(a1), [x2, y2] = p(a2), large = (a2 - a1) > 180 ? 1 : 0;
    return `M${x1.toFixed(4)} ${y1.toFixed(4)}A${r.toFixed(4)} ${r.toFixed(4)} 0 ${large} 0 ${x2.toFixed(4)} ${y2.toFixed(4)}`;
  }).join("");
  svg.setAttribute("viewBox", `${-R - pad} ${-R - pad} ${2 * R + 2 * pad} ${2 * R + 2 * pad}`);
  svg.innerHTML = `<circle r="${R}" class="pat-sheet"/><circle r="${R - D.p.RIM_WIDTH}" class="pat-rim"/>
    <path d="${arcs}" class="pat-cut"/><g id="patHi"></g>`;
  $("pat_n").textContent = D.arcs.length;
  $("pat_len").textContent = fmt(D.rings.reduce((s, r) => s + r.actual_cut_length_inches * D.p.CUTS_PER_RING, 0), 0);
  $("pat_cap").textContent = fmt(D.capR, 2);
  $("pat_max").textContent = fmt(D.maxDepthIn, 1);
}
$("pattern").addEventListener("pointermove", e => {
  const svg = $("pattern"), b = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
  const x = vb.x + (e.clientX - b.left) / b.width * vb.width, y = vb.y + (e.clientY - b.top) / b.height * vb.height, rr = Math.hypot(x, y);
  let best = null, bd = 1e9; D.rings.forEach(r => { const dd = Math.abs(r.radius_inches - rr); if (dd < bd) { bd = dd; best = r; } });
  if (!best || bd > 0.4) { $("patHi").innerHTML = ""; $("patTip").textContent = "Hover a ring for its numbers."; return; }
  $("patHi").innerHTML = `<circle r="${best.radius_inches}" class="pat-hi"/>`;
  const L = D.layers[Math.min(best.ring_number - 1, D.layers.length - 1)];
  $("patTip").textContent = `Ring ${best.ring_number}: r ${fmt(best.radius_inches, 3)} in · cut ${fmt(best.actual_cut_angle_degrees, 1)}° (${fmt(best.actual_cut_length_inches, 2)} in) · overlap ${fmt(best.actual_overlap_degrees, 1)}° · bridge ${fmt(best.actual_gap_degrees, 1)}°${best.overlap_was_clamped ? " · clamped" : ""} · ligament ${fmt(L.lIn, 2)} in × ${fmt(L.bIn, 3)} in`;
});
$("pattern").addEventListener("pointerleave", () => { $("patHi").innerHTML = ""; $("patTip").textContent = "Hover a ring for its numbers."; });

// exports
function dxfText() {
  const L = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "1", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
    "0", "CIRCLE", "8", "OUTLINE", "62", "3", "10", "0", "20", "0", "30", "0", "40", String(D.R)];
  for (const [r, a1, a2] of D.arcs) L.push("0", "ARC", "8", "CUTS", "62", "1", "10", "0", "20", "0", "30", "0", "40", r.toFixed(6), "50", a1.toFixed(6), "51", a2.toFixed(6));
  L.push("0", "ENDSEC", "0", "EOF"); return L.join("\n");
}
function reportJSON() {
  return JSON.stringify({ schema_version: 1, report_type: "exact_generator_metadata", source_program: "Kirigami Drop Lab (port of generator/pattern.py)",
    units: "inches", parameters: D.p, rings: D.rings, summary: { ring_count: D.rings.length, clamped_ring_count: D.clamped, max_cut_radius_inches: D.Rcut },
    simulation: { model: Object.assign({}, K.MODEL), flight, terminal_speed_mps: TERM.v, suggested_simscale_uz_mps: -TERM.v, cd_real: TERM.cd, cd_rigid: TERM.cdRigid,
      flight_depth_in: TERM.depthIn, porosity: TERM.porosity, safety_factor: TERM.safety, stability: TERM.stability, descent_time_s: SIM && SIM.time } }, null, 2);
}
function stlText() {
  const pos = canopyGeo.attributes.position.array, idx = canopyGeo.index.array, out = ["solid kirigami_deployed_inches"];
  for (let i = 0; i < idx.length; i += 3) {
    out.push(" facet normal 0 0 0", "  outer loop");
    for (let j = 0; j < 3; j++) { const v = idx[i + j] * 3; out.push(`   vertex ${pos[v].toFixed(5)} ${(-pos[v + 2]).toFixed(5)} ${pos[v + 1].toFixed(5)}`); }
    out.push("  endloop", " endfacet");
  }
  out.push("endsolid kirigami_deployed_inches"); return out.join("\n");
}
function csvText() { return "t_s,height_m,speed_mps,drift_m,depth_in,cd,porosity,tilt_deg\n" + (SIM ? SIM.samples.map(s => [s.t, s.y, s.v, s.x, s.D, s.cd, s.phi, s.psi * 57.2958].map(v => v.toFixed(4)).join(",")).join("\n") : ""); }
function fileName(ext) { const p = D.p; return `kirigami_R${p.NUM_RINGS}_C${p.CUTS_PER_RING}_s${p.RING_SPACING_EXPONENT.toFixed(2)}_ov${p.RING_OVERLAP_DEGREES.toFixed(1)}.${ext}`; }
function download(text, name) {
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/plain" })); a.download = name;
  document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}
const EXPORTS = { dxf: [dxfText, "dxf"], json: [reportJSON, "report.json"], stl: [stlText, "deployed.stl"], csv: [csvText, "drop.csv"] };
document.querySelectorAll("[data-export]").forEach(b => b.addEventListener("click", () => {
  const [fn, ext] = EXPORTS[b.dataset.export]; download(fn(), fileName(ext)); $("exportNote").textContent = `Saved ${fileName(ext)}. If nothing downloaded (embedded preview), use Copy.`;
}));
document.querySelectorAll("[data-copy]").forEach(b => b.addEventListener("click", async () => {
  const [fn] = EXPORTS[b.dataset.copy];
  try { await navigator.clipboard.writeText(fn()); $("exportNote").textContent = "Copied to clipboard."; }
  catch (e) { $("exportNote").textContent = "Clipboard blocked here. Try the download button."; }
}));

// ------------------------------------------------------------------ explorer
const METRICS = {
  v: { label: "Terminal speed (m/s)", get: t => t.v, better: "low" },
  cd: { label: "Real Cd", get: t => t.cd, better: "high" },
  cdr: { label: "Rigid / CFD-style Cd", get: t => t.cdRigid, better: "high" },
  depth: { label: "Flight depth (in)", get: t => t.depthIn, better: "high" },
  sf: { label: "Tear safety factor", get: t => Math.min(10, t.safety), better: "high" },
};
function fillSelect(sel, opts, val) { sel.innerHTML = opts.map(o => `<option value="${o[0]}">${o[1]}</option>`).join(""); sel.value = val; }
fillSelect($("exX"), SEARCH.map(s => [s.key, s.label]), "NUM_RINGS");
fillSelect($("exY"), SEARCH.map(s => [s.key, s.label]), "CUTS_PER_RING");
fillSelect($("exM"), Object.entries(METRICS).map(([k, m]) => [k, m.label]), "v");
["exX", "exY", "exM"].forEach(id => $(id).addEventListener("change", drawExplorer));
let exGrid = null;
function evalDesign(over) {
  const p = Object.assign({}, design, over);
  if (p.RING_OVERLAP_FRACTION == null) { p.RING_OVERLAP_FRACTION = overlapFraction(design); p.INNER_OVERLAP_RATIO = 2.5 / 15; }
  const d = K.buildDesign(p, { gsm: flight.gsm });
  if (!d.feasible) return null;
  return K.terminal(d, flight.payloadG, rho());
}
function curVal(key) { return key === "RING_OVERLAP_FRACTION" ? (design.RING_OVERLAP_FRACTION ?? overlapFraction(design)) : (design[key] ?? K.DEFAULT_PARAMS[key]); }
function drawExplorer() {
  const sx = SEARCH.find(s => s.key === $("exX").value), sy = SEARCH.find(s => s.key === $("exY").value), M = METRICS[$("exM").value];
  if (sx === sy) { $("exNote").textContent = "Pick two different parameters."; return; }
  const nx = sx.int ? sx.max - sx.min + 1 : 32, ny = sy.int ? sy.max - sy.min + 1 : 32;
  const vals = []; let lo = Infinity, hi = -Infinity;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const xv = sx.int ? sx.min + i : sx.min + (sx.max - sx.min) * i / (nx - 1), yv = sy.int ? sy.min + j : sy.min + (sy.max - sy.min) * j / (ny - 1);
    const t = evalDesign({ [sx.key]: xv, [sy.key]: yv }); const v = t ? M.get(t) : null;
    vals.push({ i, j, xv, yv, v, tumble: t && t.stability === "Tumbles", weak: t && t.safety < 1.5 });
    if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  }
  { const vs = vals.filter(c => c.v != null).map(c => c.v).sort((a, b) => a - b);
    if (vs.length > 4) { lo = vs[Math.floor(vs.length * 0.05)]; hi = vs[Math.floor(vs.length * 0.95)]; } }
  exGrid = { sx, sy, nx, ny, vals, lo, hi, M };
  const c = $("explorer"), { g, w, h } = canvasCtx(c), L = 44, B = 30, T = 8, R = 8;
  const cw = (w - L - R) / nx, chh = (h - T - B) / ny;
  const c1 = rgbOf("--heat0"), c2 = rgbOf("--acc");
  const mix = (t) => `rgb(${c1.map((v, k) => Math.round(v + (c2[k] - v) * t)).join(",")})`;
  for (const cell of vals) {
    const x = L + cell.i * cw, y = T + (ny - 1 - cell.j) * chh;
    if (cell.v == null) { g.fillStyle = css("--rule"); g.fillRect(x, y, cw + 0.5, chh + 0.5); continue; }
    let t = Math.max(0, Math.min(1, (cell.v - lo) / Math.max(1e-9, hi - lo))); if (M.better === "low") t = 1 - t;
    g.fillStyle = mix(t); g.fillRect(x, y, cw + 0.5, chh + 0.5);
    if (cell.tumble || cell.weak) { g.fillStyle = css("--warn"); g.beginPath(); g.arc(x + cw / 2, y + chh / 2, Math.min(cw, chh) * 0.16, 0, 7); g.fill(); }
  }
  // current design marker
  const cx = L + ((curVal(sx.key) - sx.min) / (sx.max - sx.min)) * (w - L - R) * (nx - 1) / nx + cw / 2;
  const cy = T + (1 - (curVal(sy.key) - sy.min) / (sy.max - sy.min)) * (h - T - B) * (ny - 1) / ny + chh / 2;
  g.strokeStyle = css("--ink"); g.lineWidth = 2; g.strokeRect(cx - 7, cy - 7, 14, 14);
  g.fillStyle = css("--mute"); g.font = "12px Inter, system-ui, sans-serif"; g.textAlign = "center";
  [0, 0.5, 1].forEach(f => g.fillText(+(sx.min + (sx.max - sx.min) * f).toFixed(2), L + f * (w - L - R - cw) + cw / 2, h - 12));
  g.textAlign = "right"; [0, 0.5, 1].forEach(f => g.fillText(+(sy.min + (sy.max - sy.min) * f).toFixed(2), L - 6, T + (1 - f) * (h - T - B - chh) + chh / 2 + 4));
  $("exXl").textContent = sx.label; $("exYl").textContent = sy.label;
  $("exLo").textContent = fmt(M.better === "low" ? hi : lo, 2); $("exHi").textContent = fmt(M.better === "low" ? lo : hi, 2);
  $("exNote").textContent = `${M.label}. Darker is better. Dots mark designs that tumble or have a tear safety factor under 1.5; grey cells cannot be built. Click a cell to load it.`;
}
$("explorer").addEventListener("click", e => {
  if (!exGrid) return; const c = $("explorer"), b = c.getBoundingClientRect(), L = 44, B = 30, T = 8, R = 8;
  const i = Math.floor((e.clientX - b.left - L) / ((b.width - L - R) / exGrid.nx)), j = exGrid.ny - 1 - Math.floor((e.clientY - b.top - T) / ((b.height - T - B) / exGrid.ny));
  const cell = exGrid.vals.find(v => v.i === i && v.j === j); if (!cell) return;
  if (design.RING_OVERLAP_FRACTION == null) { design.RING_OVERLAP_FRACTION = overlapFraction(design); design.INNER_OVERLAP_RATIO = 2.5 / 15; }
  design[exGrid.sx.key] = exGrid.sx.int ? Math.round(cell.xv) : cell.xv; design[exGrid.sy.key] = exGrid.sy.int ? Math.round(cell.yv) : cell.yv;
  $("preset").value = "custom"; buildControls(); recompute(true);
});
$("explorer").addEventListener("mousemove", e => {
  if (!exGrid) return; const c = $("explorer"), b = c.getBoundingClientRect(), L = 44, B = 30, T = 8, R = 8;
  const i = Math.floor((e.clientX - b.left - L) / ((b.width - L - R) / exGrid.nx)), j = exGrid.ny - 1 - Math.floor((e.clientY - b.top - T) / ((b.height - T - B) / exGrid.ny));
  const cell = exGrid.vals.find(v => v.i === i && v.j === j); if (!cell) return;
  $("exHover").textContent = `${exGrid.sx.label} ${+cell.xv.toFixed(2)}, ${exGrid.sy.label} ${+cell.yv.toFixed(2)}: ${cell.v == null ? "infeasible" : fmt(cell.v, 3)}${cell.tumble ? " · tumbles" : ""}${cell.weak ? " · may tear" : ""}`;
});

// optimizer
$("optBtn").addEventListener("click", () => {
  const obj = $("optObj").value, r = K.rng(Date.now() % 100000), out = [];
  const minSF = +$("optSF").value, stableOnly = $("optStable").checked;
  const score = t => obj === "slow" ? -t.v : t.cdRigid;
  const sample = () => { const p = {}; SEARCH.forEach(s => { const v = s.min + r() * (s.max - s.min); p[s.key] = s.int ? Math.round(v) : v; }); p.INNER_OVERLAP_RATIO = 2.5 / 15; return p; };
  const ok = t => t && t.safety >= minSF && (!stableOnly || t.stability !== "Tumbles" && t.stability !== "Marginal");
  const evalP = p => { const d = K.buildDesign(Object.assign({}, p), { gsm: flight.gsm }); if (!d.feasible) return null; return K.terminal(d, flight.payloadG, rho()); };
  for (let i = 0; i < 2500; i++) { const p = sample(), t = evalP(p); if (ok(t)) out.push({ p, t, s: score(t) }); }
  out.sort((a, b) => b.s - a.s);
  // local polish of the top few
  for (const cand of out.slice(0, 6)) for (let it = 0; it < 150; it++) {
    const p = Object.assign({}, cand.p); const s = SEARCH[Math.floor(r() * SEARCH.length)];
    const v = p[s.key] + (r() - 0.5) * (s.max - s.min) * 0.15; p[s.key] = Math.max(s.min, Math.min(s.max, s.int ? Math.round(v) : v));
    const t = evalP(p); if (ok(t) && score(t) > cand.s) { cand.p = p; cand.t = t; cand.s = score(t); }
  }
  out.sort((a, b) => b.s - a.s);
  const uniq = []; for (const c of out) if (!uniq.some(u => SEARCH.every(s => Math.abs(u.p[s.key] - c.p[s.key]) < (s.max - s.min) * 0.04))) uniq.push(c);
  window.__opt = uniq.slice(0, 5);
  $("optTable").innerHTML = window.__opt.length ? `<table><thead><tr><th>Rings</th><th>Cuts</th><th>Spacing</th><th>Overlap</th><th>Inner r</th><th>v (m/s)</th><th>Cd</th><th>Rigid Cd</th><th>SF</th><th></th></tr></thead><tbody>` +
    window.__opt.map((c, i) => `<tr><td>${c.p.NUM_RINGS}</td><td>${c.p.CUTS_PER_RING}</td><td>${fmt(c.p.RING_SPACING_EXPONENT, 2)}</td><td>${fmt(c.p.RING_OVERLAP_FRACTION, 2)}</td><td>${fmt(c.p.INNER_RADIUS, 2)}</td><td>${fmt(c.t.v, 2)}</td><td>${fmt(c.t.cd, 3)}</td><td>${fmt(c.t.cdRigid, 3)}</td><td>${fmt(c.t.safety, 1)}</td><td><button class="mini" data-load="${i}">Load</button></td></tr>`).join("") + "</tbody></table>"
    : `<p class="note">Nothing in the search space meets those limits. Loosen the safety factor or allow marginal stability.</p>`;
  document.querySelectorAll("[data-load]").forEach(b => b.addEventListener("click", () => {
    design = Object.assign({}, window.__opt[+b.dataset.load].p); $("preset").value = "custom"; buildControls(); recompute(true);
    $("sim").scrollIntoView({ behavior: "smooth" });
  }));
});

// ------------------------------------------------------------------ test planner
fillSelect($("plRef"), Object.entries(K.PRESETS).map(([k, p]) => [k, p.label]), "drop2410");
["plRef", "plFps"].forEach(id => $(id).addEventListener("change", drawPlanner));
function timeAtHeights(d, Hmax) {
  const sim = K.simulateDrop(d, { rho: rho(), payloadG: flight.payloadG, height: Hmax, release: flight.release, tiltDeg: 0 });
  const S = sim.samples, res = []; let k = 0;
  for (let h = 0.5; h <= Hmax + 1e-9; h += 0.5) { while (k < S.length - 1 && Hmax - S[k].y < h) k++; res.push([h, S[k].t]); }
  return res;
}
function drawPlanner() {
  if (!D.feasible) return;
  const ref = K.buildDesign(K.PRESETS[$("plRef").value], { gsm: flight.gsm }), Hmax = 40;
  const a = timeAtHeights(D, Hmax), b = timeAtHeights(ref, Hmax);
  const diff = a.map((p, i) => [p[0], Math.abs(p[1] - b[i][1]) * 1000]);
  const fps = +$("plFps").value, frameMs = 1000 / fps;
  const ymax = niceMax(Math.max(frameMs * 3, ...diff.map(p => p[1])));
  drawLineChart($("planner"), [{ pts: diff, color: css("--acc") }], { xmax: Hmax, ymax, xunit: " m", hlines: [{ y: frameMs, label: `1 frame @ ${fps} fps`, color: css("--mute") }, { y: 2 * frameMs, label: "2 frames", color: css("--warn") }] });
  const at = diff.find(p => p[0] >= flight.heightM - 0.25) || diff[diff.length - 1];
  const need = diff.find(p => p[1] >= 2 * frameMs);
  const ta = K.terminal(D, flight.payloadG, rho()).v, tb = K.terminal(ref, flight.payloadG, rho()).v;
  $("plText").innerHTML = `At your ${fmt(flight.heightM, 1)} m drop, this design and <b>${K.PRESETS[$("plRef").value].label}</b> land <b>${fmt(at[1], 0)} ms</b> apart, which is ${fmt(at[1] / frameMs, 1)} frames of ${fps} fps video. ` +
    (need ? `To separate them by two frames, drop from at least <b>${fmt(need[0], 1)} m</b>.` : `Even from ${Hmax} m they stay within two frames: their terminal speeds (${fmt(ta, 2)} vs ${fmt(tb, 2)} m/s) are too close to tell apart by timing alone.`);
}

// ------------------------------------------------------------------ Monte Carlo
$("mcBtn").addEventListener("click", runMC);
function runMC() {
  if (!D.feasible) return;
  const N = +$("mcN").value, jit = +$("mcJit").value / 100, r = K.rng(1234), pts = [];
  for (let i = 0; i < N; i++) {
    const sim = K.simulateDrop(D, Object.assign({}, flight, { rho: rho(), height: flight.heightM, seed: 100 + i,
      etaMul: Math.max(0.3, 1 + jit * K.gauss(r)), tiltDeg: (flight.tiltDeg || 0) + 6 * K.gauss(r) }));
    pts.push([sim.drift, sim.time]);
  }
  const ts = pts.map(p => p[1]), mean = ts.reduce((a, b) => a + b, 0) / N, sd = Math.sqrt(ts.reduce((a, b) => a + (b - mean) ** 2, 0) / N);
  const drifts = pts.map(p => Math.abs(p[0])).sort((a, b) => a - b), d95 = drifts[Math.floor(0.95 * (N - 1))];
  const c = $("mc"), { g, w, h } = canvasCtx(c), L = 46, B = 26, T = 10, R = 12;
  const xmin = Math.min(0, ...pts.map(p => p[0])), xmax = Math.max(0.5, ...pts.map(p => p[0])) * 1.05;
  const ymin = Math.min(...ts) * 0.98, ymax = Math.max(...ts) * 1.02;
  const X = x => L + (w - L - R) * (x - xmin) / (xmax - xmin || 1), Y = y => T + (h - T - B) * (1 - (y - ymin) / (ymax - ymin || 1));
  g.font = "12px Inter, system-ui, sans-serif"; g.fillStyle = css("--mute"); g.strokeStyle = css("--rule");
  for (let i = 0; i <= 4; i++) { const yv = ymin + (ymax - ymin) * i / 4; g.beginPath(); g.moveTo(L, Y(yv)); g.lineTo(w - R, Y(yv)); g.stroke(); g.textAlign = "right"; g.fillText(yv.toFixed(2) + " s", L - 4, Y(yv) + 4); }
  g.textAlign = "center"; for (let i = 0; i <= 4; i++) { const xv = xmin + (xmax - xmin) * i / 4; g.fillText(xv.toFixed(1) + (i === 4 ? " m drift" : ""), X(xv), h - 6); }
  g.fillStyle = css("--acc"); g.globalAlpha = 0.7;
  for (const p of pts) { g.beginPath(); g.arc(X(p[0]), Y(p[1]), 4, 0, 7); g.fill(); }
  g.globalAlpha = 1;
  $("mcText").textContent = `${N} drops: descent ${fmt(mean, 2)} ± ${fmt(sd, 2)} s (1σ), 95% land within ${fmt(d95, 2)} m of the release point.`;
}

// ------------------------------------------------------------------ calibration workbench
function renderTests() {
  const rows = dropTests.map((t, i) => {
    const d = K.buildDesign(t.params, { gsm: t.gsm });
    const vt = K.terminalFromDrop(t.heightM, t.timeS);
    const cdMeas = isFinite(vt) ? 2 * (t.payloadG / 1000 + d.canopyMassKg) * K.G / (1.196 * vt * vt * d.refAreaM2) : NaN;
    const sim = d.feasible ? K.simulateDrop(d, { rho: t.rho || 1.196, payloadG: t.payloadG, height: t.heightM, release: "hang", tiltDeg: 0 }) : null;
    const p = d.p;
    return `<tr><td data-l="Test">${escapeHtml(t.name)}</td><td data-l="Design">${p.NUM_RINGS}r ${p.CUTS_PER_RING}c s${fmt(p.RING_SPACING_EXPONENT, 2)} ov${fmt(p.RING_OVERLAP_DEGREES, 1)}°</td>
      <td data-l="Payload">${fmt(t.payloadG, 1)} g</td><td data-l="Drop">${fmt(t.heightM, 2)} m</td><td data-l="Measured">${fmt(t.timeS, 3)} s</td>
      <td data-l="Model">${sim ? fmt(sim.time, 3) : "–"} s</td><td data-l="v terminal">${fmt(vt, 2)}</td><td data-l="Cd measured">${fmt(cdMeas, 3)}</td>
      <td data-l=""><button class="mini" data-del="${i}" ${dropTests.length < 2 ? "disabled" : ""}>Remove</button></td></tr>`;
  }).join("");
  $("testRows").innerHTML = rows;
  document.querySelectorAll("[data-del]").forEach(b => b.addEventListener("click", () => { dropTests.splice(+b.dataset.del, 1); store.set("dropTests", dropTests); renderTests(); }));
  $("mStiff").textContent = "×" + fmt(K.MODEL.STIFF_MULT, 2);
  $("fitLine").textContent = `Real-world efficiency η = ${fmt(K.MODEL.ETA, 3)}, timing RMS error ${fmt((K.MODEL.FIT_RMS || 0) * 1000, 1)} ms. Rigid-lattice Cd for Run 11's CFD shape = ${fmt(K.cdRigid(K.buildDesign(K.PRESETS.run11), K.MODEL.HANG_DEPTH_RUN11_IN), 3)} (CFD: 1.083).`;
}
function escapeHtml(s) { return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
$("addTest").addEventListener("submit", e => {
  e.preventDefault();
  const t = { name: $("tName").value || `Test ${dropTests.length + 1}`, params: Object.assign({}, design), payloadG: +$("tPay").value, gsm: flight.gsm, heightM: +$("tH").value, timeS: +$("tT").value };
  if (!(t.heightM > 0 && t.timeS > Math.sqrt(2 * t.heightM / K.G))) { $("tErr").textContent = "That time is faster than free fall from that height. Check the numbers."; return; }
  $("tErr").textContent = ""; dropTests.push(t); store.set("dropTests", dropTests); renderTests();
});
$("refit").addEventListener("click", () => { K.calibrate(dropTests); renderTests(); recompute(true); });
$("resetTests").addEventListener("click", () => {
  dropTests = K.DROP_TESTS_DEFAULT.map(t => Object.assign({}, t, { params: Object.assign({}, K.PRESETS[t.preset]) }));
  store.set("dropTests", dropTests); K.calibrate(dropTests); renderTests(); recompute(true);
});

// ------------------------------------------------------------------ boot
K.calibrate(dropTests);
buildControls(); buildRuler();
recompute(true); renderTests(); runMC();
$("preset").value = Object.keys(K.PRESETS).find(k => JSON.stringify(K.PRESETS[k]) === JSON.stringify(design)) || "custom";
const origRecompute = recompute;
window.addEventListener("resize", () => { drawCharts(); drawExplorer(); drawPlanner(); });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { bgColors(); drawCharts(); drawExplorer(); drawPlanner(); });
// rebuild ruler when drop height changes
let lastH = flight.heightM;
setInterval(() => { if (flight.heightM !== lastH) { lastH = flight.heightM; buildRuler(); } }, 300);
requestAnimationFrame(loop);
}
