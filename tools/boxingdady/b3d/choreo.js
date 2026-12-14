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
  const c = SH.cam; const cu = c.ease === 'lin' ? t / SH.dur : ease(t / SH.dur);
  const ax = S.centreAt(ft).sub(B.centreAt(ft)).setY(0).normalize(); const az = new THREE.Vector3(-ax.z, 0, ax.x).multiplyScalar(-1);
  const rel = (v) => mid.clone().addScaledVector(ax, v[0]).add(new THREE.Vector3(0, v[1], 0)).addScaledVector(az, v[2]);
  const pos = rel(lerpV(c.p0, c.p1 || c.p0, cu)), look = rel(lerpV(c.l0, c.l1 || c.l0, cu));
  if (c.shake) { const k = c.shake * Math.max(0, Math.sin(t * 2.1)); pos.x += k * Math.sin(t * 37); pos.y += k * Math.sin(t * 29); }
  camera.fov = lerp(c.fov0 || 40, c.fov1 || c.fov0 || 40, cu);
  { const cw = renderer.domElement.width, ch = renderer.domElement.height; camera.setViewOffset(cw, ch, 0, -(c.yoff ?? 0.13) * ch, cw, ch); }
  camera.updateProjectionMatrix();
  camera.position.copy(pos); camera.lookAt(look);
  const jolt = drawImpacts(ft); if (jolt) { camera.position.x += jolt * Math.sin(ft * 90); camera.position.y += jolt * Math.cos(ft * 70); }
  renderer.render(scene, camera);
  // screen positions of fresh impacts / misses for the overlay (0..1 coords)
  const out = []; const proj = p => { const v = p.clone().project(camera); return [(v.x + 1) / 2, (1 - v.y) / 2, v.z < 1]; };
  for (const im of impacts) if (ft >= im.t && ft < im.t + 0.9 && im.lab) { const [x, y, ok] = proj(im.p); if (ok) out.push({x, y, lab: im.lab, age: ft - im.t, hit: 1, k: im.k}); }
  for (const m of marks) if (ft >= m.t && ft < m.t + 0.8) { const hp = m.bx.b.Head.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, 0.08, 0)); const [x, y, ok] = proj(hp); if (ok) out.push({x, y, lab: m.lab, age: ft - m.t, hit: 0}); }
  return out;
};
window.ready = true;
