// Procedural boxer: stance, pendulum footwork, punches, slips and hit reactions, solved with IK on the Mixamo rig.
// Units: metres, seconds. Angles in degrees unless noted. "Right-turn" positive for yaw offsets (chest turning to its right).
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0), D2R = Math.PI / 180;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const sstep = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, u) => a + (b - a) * u;
const qAxis = (ax, a) => new THREE.Quaternion().setFromAxisAngle(ax, a);

// envelope for a strike: fast out (0..pk), short hold, smooth return
function strikeEnv(u, pk = 0.38, hold = 0.1) {
  if (u <= 0 || u >= 1) return 0;
  if (u < pk) { const x = u / pk; return 1 - Math.pow(1 - x, 3); }
  if (u < pk + hold) return 1;
  return 1 - sstep((u - pk - hold) / (1 - pk - hold));
}
// smooth bump 0->1->0 with attack a and release r (fractions of dur)
function bump(u, a = 0.3, r = 0.4) {
  if (u <= 0 || u >= 1) return 0;
  if (u < a) return sstep(u / a);
  if (u > 1 - r) return sstep((1 - u) / r);
  return 1;
}

export class Boxer {
  constructor(f, opt) {
    this.f = f; this.b = f.bones; this.rest = f.rest; this.opt = opt;
    const R = this.rest;
    const L = R.LeftUpLeg.wp, Rr = R.RightUpLeg.wp;
    this.R0 = Rr.clone().sub(L).setY(0).normalize();          // character's right in rest
    this.F0 = V().crossVectors(UP, this.R0).normalize();        // forward in rest
    this.psi0 = Math.atan2(this.F0.x, this.F0.z);
    const d = (a, b) => R[a].wp.distanceTo(R[b].wp);
    this.L = {thigh: d('LeftUpLeg', 'LeftLeg'), shin: d('LeftLeg', 'LeftFoot'), upper: d('LeftArm', 'LeftForeArm'), fore: d('LeftForeArm', 'LeftHand')};
    this.hipY = R.Hips.wp.y; this.ankleY = R.LeftFoot.wp.y;
    this.shY = R.LeftArm.wp.y; this.headY = R.Head.wp.y;
    this.height = opt.height || 1.83;
    this.acts = []; this.moves = []; this.pend = [];
    this.center0 = V(); this.opp = null;
  }

  // ---------- timeline helpers ----------
  at(t, type, o = {}) { this.acts.push({t, type, ...o}); return this; }
  move(t, dur, df, dr, o = {}) { this.moves.push({t, dur, df, dr, ...o}); return this; }   // step in body frame (forward, right)
  pendulum(t, dur, o = {}) { this.pend.push({t, dur, amp: o.amp ?? 0.09, hz: o.hz ?? 1.7, ...o}); return this; }

  // stance centre at time t (world, on floor) and facing angle psi
  centreAt(t, depth = 0) {
    const c = this.center0.clone();
    for (const m of this.moves) {
      const u = sstep((t - m.t) / m.dur); if (u <= 0) continue;
      const psi = (m.psi !== undefined) ? m.psi : this.basePsi;
      const fw = V(Math.sin(psi), 0, Math.cos(psi)), rt = V().crossVectors(fw, UP);
      c.addScaledVector(fw, m.df * u).addScaledVector(rt, m.dr * u);
    }
    return c;
  }
  footCentre(t, lead) {   // the foot in the direction of travel moves first, the other follows; returns centre + lift
    const c = this.center0.clone(); let lift = 0;
    for (const m of this.moves) {
      const fwdMove = m.df > 0.02 || (Math.abs(m.df) <= 0.02 && m.dr * (lead ? -1 : 1) < 0);
      const first = lead ? fwdMove : !fwdMove;
      const t0 = m.t + (first ? 0 : m.dur * 0.3), d = m.dur * 0.7;
      const x = (t - t0) / d; const u = sstep(x); if (x <= 0) continue;
      if (x < 1) lift += 0.035 * Math.sin(Math.PI * x);
      const psi = (m.psi !== undefined) ? m.psi : this.basePsi;
      const fw = V(Math.sin(psi), 0, Math.cos(psi)), rt = V().crossVectors(fw, UP);
      c.addScaledVector(fw, m.df * u).addScaledVector(rt, m.dr * u);
    }
    return {c, lift};
  }
  pendAt(t) {   // forward offset of the bounce, vertical hop, phase
    let off = 0, hop = 0, ph = 0;
    for (const p of this.pend) {
      if (t < p.t || t > p.t + p.dur) continue;
      const w = Math.min(1, (t - p.t) / 0.35, (p.t + p.dur - t) / 0.35);
      ph = (t - p.t) * p.hz * 2 * Math.PI;
      // rhythmic in/out: sharpened sine (quick shift, brief settle) = the "invisible jump"
      const s = Math.sin(ph); const sh = Math.sign(s) * Math.pow(Math.abs(s), 0.6);
      off += p.amp * sh * w;
      hop += 0.022 * Math.pow(Math.abs(Math.cos(ph)), 3) * w;   // feet leave the floor at the switch
    }
    return {off, hop, ph};
  }
  faceAt(t) {
    if (!this.opp) return this.basePsi;
    const a = this.centreAt(t), b = this.opp.centreAt(t);
    return Math.atan2(b.x - a.x, b.z - a.z);
  }

  // ---------- full pose parameters at time t ----------
  params(t) {
    const P = {
      blade: 32, hipYaw: 38, drop: 0.075 * this.height / 1.83, fwd: 0.0, side: 0.01,
      lean: 9, roll: 0, headPitch: 10, headYaw: 0, headRoll: 0,
      lf: {f: 0.25, r: -0.13, lift: 0, yaw: 18, heel: 0}, rf: {f: -0.25, r: 0.16, lift: 0, yaw: 52, heel: 0.04},
      hands: {L: null, R: null}, poles: {L: null, R: null}, handBlend: {L: 0, R: 0},
      guardDrop: 0, react: 0,
    };
    // idle breathing / bounce
    P.drop += 0.008 * Math.sin(t * 2.4);
    P.guardBob = 0.015 * Math.sin(t * 2.4 + 1);
    const ph = this.height * 7.3; P.side += 0.025 * Math.sin(t * 0.9 + ph); P.blade += 4 * Math.sin(t * 1.3 + ph); P.fwd += 0.02 * Math.sin(t * 0.7 + ph * 2); P.headYaw += 3 * Math.sin(t * 1.1 + ph);
    // pendulum
    const pd = this.pendAt(t); P.fwd += pd.off; P.hopY = pd.hop;
    P.lf.lift += pd.hop; P.rf.lift += pd.hop;
    P.pendOff = pd.off;
    // actions
    for (const a of this.acts) {
      const u = (t - a.t) / (a.dur || 0.4); if (u <= 0 || u >= 1) continue;
      this['A_' + a.type](P, a, u, t);
    }
    return P;
  }

  // ---------- actions (each adds to P) ----------
  A_jab(P, a, u) {
    const e = strikeEnv(u, 0.36, 0.08);
    P.blade += 10 * e; P.hipYaw += 4 * e; P.fwd += 0.05 * e; P.lean += 3 * e;
    P.lf.f += 0.06 * sstep(u / 0.3) * (1 - sstep((u - 0.5) / 0.5)) * (a.step ? 1 : 0);
    P.hands.L = {tgt: a.low ? 'body' : 'head', e, kind: 'straight', side: 'L', t0: a.t, dur: a.dur || 0.4};
    P.headRoll -= 6 * e;
  }
  A_cross(P, a, u) {
    const e = strikeEnv(u, 0.38, 0.08);
    P.blade -= 48 * e; P.hipYaw -= 40 * e; P.fwd += 0.07 * e; P.lean += 6 * e; P.side -= 0.03 * e;
    P.rf.yaw -= 38 * e; P.rf.heel += 0.07 * e;
    P.hands.R = {tgt: a.low ? 'body' : 'head', e, kind: 'straight', side: 'R', t0: a.t, dur: a.dur || 0.4};
    P.headRoll += 4 * e;
  }
  A_hook(P, a, u) {
    // load (turn left a touch), then rip through to the right on the lead side
    const load = bump(u, 0.12, 0.2) * (u < 0.25 ? 1 : 0);
    const e = strikeEnv(u, 0.42, 0.08);
    P.blade += -10 * load + 26 * e; P.hipYaw += 26 * e; P.drop += 0.025 * e; P.side -= 0.02 * e;
    P.lf.yaw += 45 * e; P.lf.heel += 0.06 * e;
    P.hands.L = {tgt: 'head', e, kind: 'hook', side: 'L', t0: a.t, dur: a.dur || 0.4};
    P.roll -= 5 * e;
  }
  A_liver(P, a, u) {   // lead hook to the body: sit down on the lead leg, dip left, rip the hip
    const e = strikeEnv(u, 0.45, 0.1);
    P.drop += 0.11 * e; P.side -= 0.07 * e; P.roll -= 14 * e; P.lean += 10 * e;
    P.blade += 22 * e; P.hipYaw += 28 * e;
    P.lf.yaw += 40 * e; P.lf.heel += 0.05 * e;
    P.hands.L = {tgt: 'liver', e, kind: 'shovel', side: 'L', t0: a.t, dur: a.dur || 0.4};
    P.headPitch += 6 * e;
  }
  A_upper(P, a, u) {   // rear uppercut
    const e = strikeEnv(u, 0.42, 0.08); const dip = bump(u, 0.1, 0.25) * (u < 0.3 ? 1 : 0);
    P.drop += 0.08 * dip - 0.02 * e; P.blade -= 35 * e; P.hipYaw -= 30 * e; P.lean += 4 * e - 6 * dip; P.rf.heel += 0.07 * e; P.rf.yaw -= 30 * e;
    P.hands.R = {tgt: 'chin', e, kind: 'upper', side: 'R', t0: a.t, dur: a.dur || 0.4};
  }
  A_slipL(P, a, u) {   // head off the centre line to the left, weight onto the lead leg (loads the lead hook)
    const e = bump(u, 0.28, 0.35);
    P.roll -= 16 * e; P.side -= 0.11 * e; P.drop += 0.07 * e; P.lean += 8 * e; P.fwd += 0.04 * e; P.blade += 6 * e;
  }
  A_slipR(P, a, u) {
    const e = bump(u, 0.28, 0.35);
    P.roll += 14 * e; P.side += 0.09 * e; P.drop += 0.06 * e; P.lean += 6 * e; P.blade -= 8 * e;
  }
  A_duck(P, a, u) { const e = bump(u, 0.3, 0.35); P.drop += 0.2 * e; P.lean += 14 * e; }
  A_pullback(P, a, u) { const e = bump(u, 0.25, 0.4); P.lean -= 12 * e; P.fwd -= 0.08 * e; P.headPitch -= 4 * e; }
  A_hitHead(P, a, u) {   // snap from a straight shot (or hook if a.hook)
    const e = (u < 0.15 ? sstep(u / 0.15) : 1 - sstep((u - 0.15) / 0.85)) * (a.k ?? 1);
    P.headPitch -= 38 * e; P.lean -= 15 * e; P.fwd -= 0.08 * e; P.drop += 0.03 * e;
    if (a.hook) { P.headYaw += 45 * e * (a.dir ?? 1); P.headRoll += 16 * e * (a.dir ?? 1); P.blade += 14 * e * (a.dir ?? 1); P.headPitch += 20 * e; }
    P.guardDrop += 0.05 * e; P.react = Math.max(P.react, e);
  }
  A_hitBody(P, a, u) {   // liver shot: fold over the right side, knees dip
    const e = (u < 0.18 ? sstep(u / 0.18) : 1 - sstep((u - 0.18) / 0.82)) * (a.k ?? 1);
    P.lean += 26 * e; P.roll += 16 * e; P.drop += 0.13 * e; P.side += 0.04 * e; P.blade -= 10 * e; P.guardDrop += 0.12 * e;
  }
  A_mark() {}
  A_wobble(P, a, u) {   // legs give: knees buckle, then recover
    const e = bump(u, 0.15, 0.6) * (a.k ?? 1);
    P.drop += 0.16 * e; P.roll += 8 * Math.sin(u * 9) * e; P.lean += 6 * e; P.guardDrop += 0.1 * e; P.headPitch -= 8 * e;
  }

  // ---------- solve ----------
  pose(t) {
    const P = this.params(t);
    const b = this.b, R = this.rest;
    const psi = this.faceAt(t);
    const fw = V(Math.sin(psi), 0, Math.cos(psi)), rt = V().crossVectors(fw, UP);
    const c = this.centreAt(t);
    this.cache = {psi, fw, rt, c};
    const yawQ = turnRight => qAxis(UP, psi - this.psi0 - turnRight * D2R);   // rotation from rest frame, turned right by deg
    // hips
    const hipQ = yawQ(P.hipYaw).multiply(qAxis(this.R0, -P.lean * 0.35 * D2R)).multiply(qAxis(this.F0, P.roll * 0.4 * D2R));
    const hipPos = c.clone().addScaledVector(fw, P.fwd).addScaledVector(rt, P.side); hipPos.y = this.hipY - P.drop + (P.hopY || 0);
    this.setWorld('Hips', hipQ.clone().multiply(R.Hips.wq), hipPos);
    // spine: blend hips -> torso
    const torQ = yawQ(P.blade).multiply(qAxis(this.R0, -P.lean * D2R)).multiply(qAxis(this.F0, P.roll * D2R));
    [['Spine', 0.35], ['Spine1', 0.7], ['Spine2', 1.0]].forEach(([n, k]) => this.setWorld(n, hipQ.clone().slerp(torQ, k).multiply(R[n].wq)));
    // head: eyes on the opponent, chin down
    const headQ = qAxis(UP, psi - this.psi0 - P.headYaw * D2R).multiply(qAxis(this.R0, -P.headPitch * D2R)).multiply(qAxis(this.F0, P.headRoll * D2R));
    this.setWorld('Neck', torQ.clone().slerp(headQ, 0.5).multiply(R.Neck.wq));
    this.setWorld('Head', headQ.clone().multiply(R.Head.wq));
    this.f.root.updateMatrixWorld(true);
    // legs
    for (const [side, ft] of [['Left', P.lf], ['Right', P.rf]]) {
      const lead = side === 'Left'; const fc = this.footCentre(t, lead);
      // pendulum: the lead foot moves first going in, the rear foot first going out
      const pl = this.pendAt(t - (lead ? (P.pendOff > 0 ? 0 : 0.06) : (P.pendOff > 0 ? 0.06 : 0))).off;
      const a = fc.c.clone().addScaledVector(fw, ft.f + pl * 0.95 + (P.fwd - P.pendOff) * (lead ? 0.25 : 0.1)).addScaledVector(rt, ft.r + P.side * 0.25);
      a.y = this.ankleY + ft.lift + ft.heel + fc.lift;
      const footYaw = psi - ft.yaw * D2R;
      const knee = V(Math.sin(footYaw), 0, Math.cos(footYaw)).multiplyScalar(1).addScaledVector(UP, 0.15).addScaledVector(rt, side === 'Left' ? -0.1 : 0.1);
      this.leg(side, a, knee, footYaw, ft.heel);
    }
    // arms
    const opp = this.opp;
    for (const side of ['L', 'R']) {
      const S = side === 'L' ? 'Left' : 'Right';
      const guard = this.guardPoint(side, P, torQ);
      let tgt = guard, pole = this.guardPole(side, torQ);
      const h = P.hands[side];
      if (h && opp) {
        const aim = opp.target(h.tgt, null, h.t0 + h.dur * 0.38);
        const sh = this.b[S + 'Arm'].getWorldPosition(V());
        const reach = (this.L.upper + this.L.fore) * 0.97;
        let end = aim.clone(); { const dd = end.clone().sub(sh).normalize(); end.addScaledVector(dd, -0.07); } const dv = end.clone().sub(sh); if (dv.length() > reach) end = sh.clone().addScaledVector(dv.normalize(), reach);
        const e = h.e;
        tgt = guard.clone().lerp(end, e);
        const sideV = rt.clone().multiplyScalar(side === 'L' ? -1 : 1);
        if (h.kind === 'hook') { tgt.addScaledVector(sideV, 0.2 * Math.sin(Math.PI * Math.min(1, e))); tgt.y -= 0.02 * e;
          pole = sideV.clone().multiplyScalar(1).addScaledVector(UP, 0.3).addScaledVector(fw, -0.35); }
        else if (h.kind === 'shovel') { tgt.addScaledVector(sideV, 0.14 * Math.sin(Math.PI * Math.min(1, e))); pole = sideV.clone().addScaledVector(UP, -0.5).addScaledVector(fw, -0.3); }
        else if (h.kind === 'upper') { tgt.y -= 0.18 * Math.sin(Math.PI * Math.min(1, e)) * (1 - e); pole = UP.clone().multiplyScalar(-1).addScaledVector(fw, -0.3).addScaledVector(sideV, 0.2); }
        else { pole = sideV.clone().multiplyScalar(0.6).addScaledVector(UP, -1).addScaledVector(fw, -0.2).lerp(sideV.clone().addScaledVector(UP, -0.4), e * 0.5); }
      }
      this.arm(S, tgt, pole);
    }
    this.P = P;
  }
  guardPoint(side, P, torQ) {   // glove positions in the guard, relative to the torso
    const R = this.rest; const hf = this.height / 1.83;
    // local guard offsets in rest frame (forward, up from shoulder line, right)
    const g = side === 'L' ? {f: 0.33, u: 0.05, r: -0.05} : {f: 0.2, u: 0.04, r: 0.11};
    const chest = this.b.Spine2.getWorldPosition(V());
    const loc = this.F0.clone().multiplyScalar(g.f * hf).addScaledVector(this.R0, g.r * hf);
    loc.applyQuaternion(torQ);
    const p = chest.clone().add(loc);
    p.y = this.b.Neck.getWorldPosition(V()).y + (g.u - 0.08) * hf - P.guardDrop + (P.guardBob || 0) * (side === 'L' ? 1 : 0.6);
    return p;
  }
  guardPole(side, torQ) {
    const s = side === 'L' ? -1 : 1;
    return this.R0.clone().multiplyScalar(s * 0.45).addScaledVector(UP, -1).addScaledVector(this.F0, -0.15).applyQuaternion(torQ);
  }
  // where this boxer stands to be hit at time t (nominal: ignores his own slips, so slips make punches miss)
  target(kind, from, t) {
    const c = this.centreAt(t), psi = this.faceAt(t);
    const fw = V(Math.sin(psi), 0, Math.cos(psi)), rt = V().crossVectors(fw, UP);
    const hs = this.height / 1.83, pd = this.pendAt(t).off;
    const base = c.clone().addScaledVector(fw, pd);
    if (kind === 'head') return base.addScaledVector(fw, 0.12 * hs).setY(this.headY + 0.02);
    if (kind === 'chin') return base.addScaledVector(fw, 0.14 * hs).setY(this.headY - 0.05);
    if (kind === 'body') return base.addScaledVector(fw, 0.15 * hs).setY(this.hipY + 0.32 * hs);
    if (kind === 'liver') return base.addScaledVector(rt, 0.15 * hs).addScaledVector(fw, 0.07 * hs).setY(this.hipY + 0.14 * hs);
    return base.setY(this.headY);
  }
  // ---------- IK ----------
  setWorld(name, q, pos) {
    const bn = this.b[name]; bn.parent.updateMatrixWorld(true);
    const pq = bn.parent.getWorldQuaternion(new THREE.Quaternion());
    bn.quaternion.copy(pq.invert().multiply(q));
    if (pos) bn.position.copy(bn.parent.worldToLocal(pos.clone()));
    bn.updateMatrixWorld(true);
  }
  // rotate bone so rest (primary,secondary) maps to (p1,s1)
  aim(name, child, p1, s1, sRest) {
    const R = this.rest;
    const p0 = R[child].wp.clone().sub(R[name].wp).normalize();
    const s0 = sRest.clone().addScaledVector(p0, -sRest.dot(p0)).normalize();
    const s1n = s1.clone().addScaledVector(p1, -s1.dot(p1)); if (s1n.lengthSq() < 1e-8) return this.aimMin(name, child, p1);
    s1n.normalize();
    const m0 = new THREE.Matrix4().makeBasis(p0, s0, V().crossVectors(p0, s0));
    const m1 = new THREE.Matrix4().makeBasis(p1, s1n, V().crossVectors(p1, s1n));
    const q = new THREE.Quaternion().setFromRotationMatrix(m1.multiply(m0.transpose()));
    this.setWorld(name, q.multiply(R[name].wq));
  }
  aimMin(name, child, p1) {   // minimal rotation from the current direction to p1
    const bn = this.b[name]; bn.updateMatrixWorld(true);
    const a = bn.getWorldPosition(V()), c = this.b[child].getWorldPosition(V());
    const q = new THREE.Quaternion().setFromUnitVectors(c.sub(a).normalize(), p1.clone().normalize());
    this.setWorld(name, q.multiply(bn.getWorldQuaternion(new THREE.Quaternion())));
  }
  twoBone(A, tgt, l1, l2, pole) {
    let d = tgt.clone().sub(A); let L = d.length(); const dir = d.normalize();
    L = clamp(L, Math.abs(l1 - l2) + 1e-3, (l1 + l2) * 0.999);
    const a = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(0, l1 * l1 - a * a));
    const pp = pole.clone().addScaledVector(dir, -pole.dot(dir)).normalize();
    const mid = A.clone().addScaledVector(dir, a).addScaledVector(pp, h);
    const end = A.clone().addScaledVector(dir, L);
    return {mid, end, pp};
  }
  leg(S, ankle, kneeDir, footYaw, heel) {
    const hip = this.b[S + 'UpLeg'].getWorldPosition(V());
    const {mid, end} = this.twoBone(hip, ankle, this.L.thigh, this.L.shin, kneeDir);
    this.aim(S + 'UpLeg', S + 'Leg', mid.clone().sub(hip).normalize(), kneeDir, this.F0);
    this.aimMin(S + 'Leg', S + 'Foot', end.clone().sub(mid));
    const fq = qAxis(UP, footYaw - this.psi0);
    const right = V(Math.cos(footYaw), 0, -Math.sin(footYaw)).multiplyScalar(-1);
    if (heel > 0) fq.premultiply(qAxis(right, -heel * 4));
    this.setWorld(S + 'Foot', fq.multiply(this.rest[S + 'Foot'].wq));
  }
  arm(S, tgt, pole) {
    const sh = this.b[S + 'Arm'].getWorldPosition(V());
    const {mid, end} = this.twoBone(sh, tgt, this.L.upper, this.L.fore, pole);
    const up = mid.clone().sub(sh).normalize(), fo = end.clone().sub(mid).normalize();
    this.aim(S + 'Arm', S + 'ForeArm', up, fo, this.F0);
    this.aimMin(S + 'ForeArm', S + 'Hand', fo);
    // hand follows the forearm (glove)
    this.aimMin(S + 'Hand', S + 'HandMiddle1', fo);
  }
}
