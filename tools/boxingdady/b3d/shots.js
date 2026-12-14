// renders one shot from shots.json: ?shot=N
const wait = () => new Promise(r => { const i = setInterval(() => { if (window.libReady) { clearInterval(i); r(); } }, 50); });
await wait();
const {makeFighter, loadBVH, drive, renderer, scene, camera, THREE} = window.api;
const shots = await (await fetch('shots.json')).json();
const N = +(new URLSearchParams(location.search).get('shot'));
const S = shots[N];
const LOOK = {
  bivol: {name: 'bivol', height: 1.83, skin: 0xc68a60, rough: 0.5, metal: 0, trunks: 0xc8ccd4, band: 0x2a55c8, glove: 0x2a55c8, boots: 0x18181c, wrap: 0x2a55c8},
  smith: {name: 'smith', height: 1.91, skin: 0xc08860, rough: 0.5, metal: 0, trunks: 0x0e0e10, band: 0xc0282a, glove: 0xc0282a, boots: 0x18181c, wrap: 0xc0282a}};
const F = {};
for (const fd of S.fighters) { F[fd.who] = makeFighter(LOOK[fd.who]); fd.src = await loadBVH(fd.clip); }
const z = window.zone;
const ease = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
const lerp = (a, b, u) => a + (b - a) * u, lerpV = (a, b, u) => a.map((v, i) => lerp(v, b[i], u));
window.DUR = S.dur;
window.renderAt = function (t) {
  const u = ease(t / S.dur);
  for (const fd of S.fighters) {
    const sp = fd.speed ?? 1; const tt = fd.t0 + t * sp;
    let x = fd.x, zz = fd.z;
    if (fd.x1 !== undefined) { x = lerp(fd.x, fd.x1, ease((t - (fd.mt0 ?? 0)) / ((fd.mt1 ?? S.dur) - (fd.mt0 ?? 0)))); }
    if (fd.z1 !== undefined) { zz = lerp(fd.z, fd.z1, ease((t - (fd.mt0 ?? 0)) / ((fd.mt1 ?? S.dur) - (fd.mt0 ?? 0)))); }
    drive(F[fd.who], fd.src, tt, x, zz, fd.yaw, {travel: fd.travel ?? 0.3, anchorT: fd.t0, lock: fd.lock ?? 0.85, maxR: fd.maxR ?? 0.6});
  }
  // range zone on the canvas
  if (S.zone) { const a = ease((t - (S.zone.t0 ?? 0.3)) / 0.6);
    z.zone.position.set(S.zone.x, 0.006, S.zone.z); z.zoneEdge.position.set(S.zone.x, 0.008, S.zone.z);
    z.zone.scale.setScalar(S.zone.r); z.zoneEdge.scale.setScalar(S.zone.r); z.zoneMat.opacity = 0.18 * a; z.zoneEdgeMat.opacity = 0.95 * a; }
  const c = S.cam; const cu = c.ease === 'lin' ? t / S.dur : u;
  const pos = lerpV(c.p0, c.p1 || c.p0, cu), look = lerpV(c.l0, c.l1 || c.l0, cu);
  if (c.shake) { const k = c.shake * Math.max(0, Math.sin(t * 2.1)); pos[0] += k * Math.sin(t * 37); pos[1] += k * Math.sin(t * 29); }
  camera.fov = lerp(c.fov0 || 40, c.fov1 || c.fov0 || 40, cu) * (c.fovk ?? 1.12);
  { const cw = renderer.domElement.width, ch = renderer.domElement.height; camera.setViewOffset(cw, ch, 0, -(c.yoff ?? 0.15) * ch, cw, ch); }
  camera.updateProjectionMatrix();
  camera.position.set(...pos); camera.lookAt(...look);
  renderer.render(scene, camera);
};
window.ready = true;
