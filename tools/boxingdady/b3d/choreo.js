// Choreographed fight: Bivol (blue gloves) vs Smith (red gloves). ?shot=N reads shots2.json; ?test=... for checks.
import {Boxer} from './boxer.js';
const wait = () => new Promise(r => { const i = setInterval(() => { if (window.libReady) { clearInterval(i); r(); } }, 50); });
await wait();
const {makeFighter, renderer, scene, camera, THREE} = window.api;
const Q = new URLSearchParams(location.search);
const LOOK = {
  bivol: {name: 'bivol', height: 1.83, skin: 0xc68a60, trunks: 0xc8ccd4, band: 0x2a55c8, glove: 0x2a55c8, boots: 0x18181c},
  smith: {name: 'smith', height: 1.91, skin: 0xb07a55, trunks: 0x0e0e10, band: 0xc0282a, glove: 0xc0282a, boots: 0x18181c}};
const bf = makeFighter(LOOK.bivol), sf = makeFighter(LOOK.smith);
const B = new Boxer(bf, LOOK.bivol), S = new Boxer(sf, LOOK.smith);
B.opp = S; S.opp = B;
const fightDef = await (await fetch('fight.json')).json();
function load(bx, d) {
  bx.center0.set(...d.c0); bx.basePsi = d.psi;
  for (const m of d.moves || []) bx.move(...m);
  for (const p of d.pend || []) bx.pendulum(p[0], p[1], p[2] || {});
  for (const a of d.acts || []) bx.at(a[0], a[1], a[2] || {});
}
load(B, fightDef.bivol); load(S, fightDef.smith);
// automatic reactions: a punch that lands at full extension rocks the other man
window.B = B; window.S = S;
const shots = await (await fetch(Q.get('shots') || 'shots2.json')).json();
const N = +(Q.get('shot') || 0); const SH = shots[N];
// ---------- impacts: sweat spray + shock ring at the point of contact ----------
const impacts = [];
for (const [who, bx] of [['smith', S], ['bivol', B]]) for (const a of (fightDef[who].acts || []))
  if (a[1] === 'hitHead' || a[1] === 'hitBody') impacts.push({t: a[0], bx, body: a[1] === 'hitBody', k: a[2].k ?? 1, lab: a[2].lab});
const marks = [];
for (const [who, bx] of [['smith', S], ['bivol', B]]) for (const a of (fightDef[who].acts || [])) if (a[1] === 'mark') marks.push({t: a[0], bx, lab: a[2].lab});
const NP = 60, dropGeo = new THREE.SphereGeometry(1, 8, 6);
const dropMat = new THREE.MeshPhysicalMaterial({color: 0xffffff, roughness: 0.05, metalness: 0, transmission: 0.6, transparent: true, opacity: 0.85, thickness: 0.01});
const ringMat = new THREE.MeshBasicMaterial({color: 0xfff4e8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide});
const pool = [];
for (let i = 0; i < 3; i++) { const m = new THREE.InstancedMesh(dropGeo, dropMat, NP); m.frustumCulled = false; m.count = 0; scene.add(m);
  const r = new THREE.Mesh(new THREE.RingGeometry(0.8, 1, 48), ringMat.clone()); r.visible = false; scene.add(r); pool.push({m, r}); }
let rs = 1; const rnd = () => (rs = (rs * 16807) % 2147483647) / 2147483647;
function impactPoint(im) {   // pose the fight at the moment of impact and read where the glove met the target
  if (im.p) return;
  S.pose(im.t); B.pose(im.t); S.pose(im.t); B.pose(im.t);
  const v = im.bx, other = v === S ? B : S;
  const tgt = im.body ? v.b.Spine.getWorldPosition(new THREE.Vector3()).addScaledVector(v.cache.rt, 0.12) : v.b.Head.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, 0.07, 0));
  const from = other.cache.c.clone(); from.y = tgt.y;
  im.p = tgt; im.dir = tgt.clone().sub(from).setY(0).normalize();
  rs = Math.floor(im.t * 1000) + 7; im.drops = [];
  for (let i = 0; i < NP; i++) { const sp = new THREE.Vector3(rnd() - 0.5, rnd() * 0.9 - 0.2, rnd() - 0.5).multiplyScalar(1.6);
    im.drops.push({v: im.dir.clone().multiplyScalar(1.2 + rnd() * 2.2).add(sp).multiplyScalar(im.k), r: 0.006 + rnd() * 0.009}); }
}
const _m = new THREE.Matrix4();
function drawImpacts(ft) {
  const live = impacts.filter(im => ft >= im.t && ft < im.t + 0.7).slice(0, 3);
  pool.forEach((pl, i) => { pl.m.count = 0; pl.r.visible = false; });
  live.forEach((im, i) => { impactPoint(im); const dt = ft - im.t, pl = pool[i];
    const fade = 1 - dt / 0.7; pl.m.material.opacity = 0.85 * fade;
    im.drops.forEach((d, j) => { const p = im.p.clone().addScaledVector(d.v, dt).add(new THREE.Vector3(0, -4.9 * dt * dt, 0));
      _m.makeScale(d.r, d.r, d.r).setPosition(p); pl.m.setMatrixAt(j, _m); });
    pl.m.count = NP; pl.m.instanceMatrix.needsUpdate = true;
    const u = dt / 0.22; if (u < 1) { pl.r.visible = true; pl.r.position.copy(im.p); pl.r.lookAt(camera.position); pl.r.scale.setScalar(0.04 + 0.22 * u * im.k); pl.r.material.opacity = 0.35 * (1 - u); }
  });
  // camera jolt on clean shots
  const last = impacts.filter(im => ft >= im.t && ft < im.t + 0.35 && im.k >= 0.8).pop();
  return last ? (1 - (ft - last.t) / 0.35) * 0.025 * last.k : 0;
}
const ease = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
const lerp = (a, b, u) => a + (b - a) * u, lerpV = (a, b, u) => a.map((v, i) => lerp(v, b[i], u));
const z = window.zone;
// ---------- camera + automatic framing (both fighters fully inside the Reels safe area) ----------
let LOOKNOW = null;
function setCam(t, ft, k = 1, fk = 1, off = null, fovAbs = null) {
  const mid = B.centreAt(ft).add(S.centreAt(ft)).multiplyScalar(0.5);
  const c = SH.cam; const cu = c.ease === 'lin' ? t / SH.dur : ease(t / SH.dur);
  const ax = S.centreAt(ft).sub(B.centreAt(ft)).setY(0).normalize(); const az = new THREE.Vector3(-ax.z, 0, ax.x).multiplyScalar(-1);
  const rel = (v) => mid.clone().addScaledVector(ax, v[0]).add(new THREE.Vector3(0, v[1], 0)).addScaledVector(az, v[2]);
  const look = rel(lerpV(c.l0, c.l1 || c.l0, cu)); if (off) look.add(off); LOOKNOW = look;
  let pos = rel(lerpV(c.p0, c.p1 || c.p0, cu));
  pos = look.clone().add(pos.clone().sub(look).multiplyScalar(k));
  if (pos.y < 2.4) {   // stay inside the ropes unless the camera is well above them
    const lim = 2.6, d = pos.clone().sub(look); let u = 1;
    for (const a of ['x', 'z']) if (Math.abs(pos[a]) > lim && Math.abs(d[a]) > 1e-6) u = Math.min(u, ((d[a] > 0 ? lim : -lim) - look[a]) / d[a]);
    pos = look.clone().addScaledVector(d, Math.max(0.2, u)); }
  if (c.shake) { const kk = c.shake * Math.max(0, Math.sin(t * 2.1)); pos.x += kk * Math.sin(t * 37); pos.y += kk * Math.sin(t * 29); }
  camera.fov = fovAbs ?? Math.min(80, lerp(c.fov0 || 40, c.fov1 || c.fov0 || 40, cu) * fk);
  { const cw = renderer.domElement.width, ch = renderer.domElement.height; camera.setViewOffset(cw, ch, 0, -(c.yoff ?? 0.13) * ch, cw, ch); }
  camera.updateProjectionMatrix();
  camera.position.copy(pos); camera.lookAt(look); camera.updateMatrixWorld(true);
}
const KEY = ['Head', 'LeftHand', 'RightHand', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'Hips', 'LeftLeg', 'RightLeg'];
function fits() {   // every key point of both men inside x 4-96%, head tops below the title (y>19%), knees above the bottom
  for (const bx of [B, S]) for (const n of KEY) {
    const p = bx.b[n].getWorldPosition(new THREE.Vector3()); if (n === 'Head') p.y += 0.2;
    if (n.endsWith('Hand')) { const g = 0.07; for (const dx of [-g, g]) { const q = p.clone(); q.x += dx; q.z += dx; const v = q.project(camera); if (v.x < -0.86 || v.x > 0.86 || v.z > 1) return false; } }
    const v = p.clone().project(camera); const sx = (v.x + 1) / 2, sy = (1 - v.y) / 2;
    if (v.z > 1 || sx < 0.09 || sx > 0.91 || sy < 0.19 || sy > 0.97) return false;
  }
  return true;
}
const FIT = {k: 1, fk: 1, n: 0};
// per-moment framing: re-aim at the centre of both fighters and set the lens so both fit the safe area, then smooth
const NS = Math.max(8, Math.round(SH.dur * 4)); const SAMP = [];
function bbox() {
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  for (const bx of [B, S]) for (const n of KEY) { const p = bx.b[n].getWorldPosition(new THREE.Vector3()); if (n === 'Head') p.y += 0.15;
    const pad = n.endsWith('Hand') ? 0.08 : (n === 'Hips' ? 0.18 : 0.12);
    for (const dx of [-pad, pad]) { const q = p.clone(); q.x += dx; q.z += dx * 0.3; const v = q.project(camera); const sx = (v.x + 1) / 2, sy = (1 - v.y) / 2;
      x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy); } }
  return {x0, x1, y0, y1};
}
if (!SH.nofit) {
  for (let i = 0; i <= NS; i++) {
    const t = SH.dur * i / NS, ft = SH.t0 + t * (SH.speed ?? 1);
    S.pose(ft); B.pose(ft); S.pose(ft); B.pose(ft);
    const off = new THREE.Vector3(); let fov = null;
    for (let it = 0; it < 6; it++) {
      setCam(t, ft, 1, 1, off, fov); const bb = bbox();
      const dist = camera.position.distanceTo(LOOKNOW); const vf = camera.fov * Math.PI / 180, th = Math.tan(vf / 2), tw = th * camera.aspect;
      const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
      const cx = (bb.x0 + bb.x1) / 2, cy = (bb.y0 + bb.y1) / 2;
      off.addScaledVector(right, (cx - 0.5) * 2 * tw * dist).addScaledVector(up, -(cy - 0.6) * 2 * th * dist);
      const need = Math.max((bb.x1 - bb.x0) / 0.8, (bb.y1 - bb.y0) / 0.74);
      fov = Math.max(26, Math.min(88, 2 * Math.atan(th * need * 1.0) * 180 / Math.PI));
    }
    SAMP.push({off, fov});
  }
  // smooth: widen to the max of neighbours, then average (no sudden zooms)
  for (let pass = 0; pass < 2; pass++) { const f = SAMP.map((s, i) => Math.max(...SAMP.slice(Math.max(0, i - 2), i + 3).map(q => q.fov))); f.forEach((v, i) => SAMP[i].fov = v); }
  for (let pass = 0; pass < 4; pass++) { const c = SAMP.map(s => ({off: s.off.clone(), fov: s.fov}));
    for (let i = 1; i < SAMP.length - 1; i++) { SAMP[i].off = c[i - 1].off.clone().multiplyScalar(0.25).addScaledVector(c[i].off, 0.5).addScaledVector(c[i + 1].off, 0.25); SAMP[i].fov = 0.25 * c[i - 1].fov + 0.5 * c[i].fov + 0.25 * c[i + 1].fov; } }
}
function fitAt(t) { if (!SAMP.length) return {off: new THREE.Vector3(), fov: null}; const x = Math.max(0, Math.min(NS, t / SH.dur * NS)), i = Math.min(NS - 1, Math.floor(x)), u = x - i;
  return {off: SAMP[i].off.clone().lerp(SAMP[i + 1].off, u), fov: lerp(SAMP[i].fov, SAMP[i + 1].fov, u)}; }
window.FIT = FIT;
window.DUR = SH.dur;
window.renderAt = function (t) {
  const ft = SH.t0 + t * (SH.speed ?? 1);
  for (const im of impacts) if (ft >= im.t && ft < im.t + 0.9) impactPoint(im);
  S.pose(ft); B.pose(ft); S.pose(ft); B.pose(ft);   // twice so each sees the other's current pose
  const mid = B.centreAt(ft).add(S.centreAt(ft)).multiplyScalar(0.5);
  if (SH.zone) { const a = ease((t - (SH.zone.t0 ?? 0.3)) / 0.6); const sc = S.centreAt(ft);
    z.zone.position.set(sc.x, 0.006, sc.z); z.zoneEdge.position.set(sc.x, 0.008, sc.z);
    z.zone.scale.setScalar(SH.zone.r); z.zoneEdge.scale.setScalar(SH.zone.r); z.zoneMat.opacity = 0.18 * a; z.zoneEdgeMat.opacity = 0.95 * a; }
  // camera: positions relative to the midpoint of the fighters (follow cam), axis frame: x toward Smith
  { const fz = fitAt(t); setCam(t, ft, 1, 1, fz.off, fz.fov); }
  const jolt = drawImpacts(ft); if (jolt) { camera.position.x += jolt * Math.sin(ft * 90); camera.position.y += jolt * Math.cos(ft * 70); }
  renderer.render(scene, camera);
  // screen positions of fresh impacts / misses for the overlay (0..1 coords)
  const out = []; const proj = p => { const v = p.clone().project(camera); return [(v.x + 1) / 2, (1 - v.y) / 2, v.z < 1]; };
  for (const im of impacts) if (ft >= im.t && ft < im.t + 0.9 && im.lab) { const [x, y, ok] = proj(im.p); if (ok) out.push({x, y, lab: im.lab, age: ft - im.t, hit: 1, k: im.k}); }
  for (const m of marks) if (ft >= m.t && ft < m.t + 0.8) { const hp = m.bx.b.Head.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, 0.08, 0)); const [x, y, ok] = proj(hp); if (ok) out.push({x, y, lab: m.lab, age: ft - m.t, hit: 0}); }
  return out;
};
window.ready = true;
