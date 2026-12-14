"""Fight choreography for the 3D breakdown. Bivol (orthodox, pendulum, long range) vs Smith (orthodox, stalker).
Writes fight.json. Times in seconds of fight time. Distances are centre-to-centre along the ring's x axis."""
import json
B = dict(c0=[-0.68, 0, 0], psi=1.5708, moves=[], pend=[], acts=[])
S = dict(c0=[0.68, 0, 0], psi=-1.5708, moves=[], pend=[], acts=[])
def mv(F, t, dur, df, dr=0.0): F['moves'].append([t, dur, df * 0.78, dr])
def act(F, t, typ, dur, **o): F['acts'].append([t, typ, dict(dur=dur, **o)])
def pend(F, t, dur, **o): F['pend'].append([t, dur, o])
LAB = {}
def hit(F, t, k=1.0, body=False, hook=False, d=1, lab=None):
    if body: act(F, t, 'hitBody', 0.9, k=k, lab=lab or 'JIGARGA')
    else: act(F, t, 'hitHead', 0.55 if k < 0.8 else 0.75, k=k, hook=hook, dir=d, lab=lab or ('HUK' if hook else 'JAB'))
def miss(F, t): act(F, t, 'mark', 0.1, lab='XATO')
J, C, H, LV = 0.32, 0.38, 0.44, 0.5   # punch durations
imp = lambda t, d: t + d * 0.38       # impact time

# --- A 0-8: feeling out. Bivol bounces in and out on the pendulum, Smith stalks ---
pend(B, 0.0, 8.0, amp=0.09, hz=1.7)
mv(S, 1.2, 0.5, 0.12); mv(S, 3.0, 0.5, 0.10)
act(S, 3.6, 'jab', J); act(B, 3.55, 'pullback', 0.5)            # Smith's jab falls short
act(B, 5.1, 'jab', J); hit(S, imp(5.1, J), 0.45)
mv(B, 6.4, 0.35, -0.1); mv(S, 6.5, 0.45, -0.12)                  # reset distance

# --- B 8-12: step in, JAB, step back out ---
pend(B, 8.0, 0.35, amp=0.08)
mv(B, 8.45, 0.25, 0.30); act(B, 8.55, 'jab', J, step=1); hit(S, imp(8.55, J), 0.7)
mv(B, 9.0, 0.3, -0.32)
act(S, 9.1, 'hook', H)                                             # Smith's hook hits air
pend(B, 9.5, 2.6, amp=0.085)

# --- C 12-16: step in, 1-2-3 (jab, cross, lead hook), step back ---
mv(B, 12.15, 0.25, 0.32)
act(B, 12.35, 'jab', J); hit(S, imp(12.35, J), 0.6)
act(B, 12.7, 'cross', C); hit(S, imp(12.7, C), 0.9, lab='KROSS')
mv(B, 12.75, 0.3, 0.1)
act(B, 13.12, 'hook', H); hit(S, imp(13.12, H), 1.0, hook=True, d=-1)
mv(B, 13.75, 0.3, -0.44)
pend(B, 14.1, 2.0, amp=0.085)

# --- D 16-21: 1-2-3 again, slip left off Smith's right hand, lead hook to the liver ---
mv(B, 16.1, 0.25, 0.32)
act(B, 16.3, 'jab', J); hit(S, imp(16.3, J), 0.6)
act(B, 16.65, 'cross', C); hit(S, imp(16.65, C), 0.9, lab='KROSS')
mv(B, 16.7, 0.3, 0.1)
act(B, 17.05, 'hook', H); hit(S, imp(17.05, H), 0.9, hook=True, d=-1)
act(S, 17.62, 'cross', C)                                         # Smith fires back...
act(B, 17.55, 'slipL', 0.62)                                      # ...Bivol slips left
act(B, 17.86, 'liver', LV); hit(S, imp(17.86, LV), 1.0, body=True)
mv(B, 18.5, 0.35, -0.2, 0.3)                                       # pivot out to his right
mv(S, 18.9, 0.5, 0.05, -0.25)
pend(B, 19.0, 2.3, amp=0.08)
mv(B, 20.3, 0.3, -0.22)

# --- E 21-28: Smith walks him down; Bivol keeps the distance, hooks miss ---
mv(S, 21.2, 0.45, 0.18); act(S, 21.9, 'hook', H); act(B, 21.75, 'pullback', 0.55); mv(B, 21.85, 0.3, -0.18)
pend(B, 22.4, 1.6, amp=0.08)
mv(S, 23.4, 0.45, 0.16); act(S, 24.0, 'jab', J); act(S, 24.25, 'hook', H); mv(B, 23.95, 0.32, -0.2); act(B, 24.1, 'pullback', 0.5)
pend(B, 24.7, 1.7, amp=0.08)
mv(B, 26.4, 0.4, 0.0, -0.3); mv(S, 26.6, 0.5, -0.15, 0.25)         # circle off the ropes
pend(B, 27.0, 1.2, amp=0.08)

# --- F 28-34: the trap. Step right, draw the hook, counter right hand ---
mv(B, 28.4, 0.4, 0.0, 0.35); mv(S, 28.7, 0.5, 0.12, -0.3)
pend(B, 28.9, 1.2, amp=0.07)
mv(S, 29.9, 0.35, 0.3)
act(S, 30.2, 'hook', H)
act(B, 30.15, 'pullback', 0.45)
act(B, 30.5, 'cross', C); hit(S, imp(30.5, C), 1.0, hook=True, d=1, lab='KROSS')
act(B, 30.9, 'hook', H); hit(S, imp(30.9, H), 0.8, hook=True, d=-1)
mv(B, 31.4, 0.35, -0.3)
pend(B, 31.8, 2.2, amp=0.08)

# --- G 34-40: rocked. Jab, big right hand, Smith's legs dip, he survives ---
mv(B, 34.3, 0.25, 0.32); mv(S, 34.0, 0.4, 0.12)
act(B, 34.5, 'jab', J); hit(S, imp(34.5, J), 0.6)
act(B, 34.85, 'cross', C); hit(S, imp(34.85, C), 1.4, lab='KROSS')
act(S, 35.15, 'wobble', 1.6, k=1.0)
act(B, 35.4, 'hook', H); hit(S, imp(35.4, H), 1.0, hook=True, d=-1)
act(B, 35.95, 'upper', 0.44); hit(S, imp(35.95, 0.44), 0.8, lab='APERKOT')
mv(B, 36.6, 0.35, -0.3); mv(S, 39.0, 0.5, 0.1)
pend(B, 37.0, 3.0, amp=0.08)

# --- H 40-50: calm face-off, both bouncing, for quotes and CTA ---
pend(B, 40.0, 10.0, amp=0.07, hz=1.6); pend(S, 40.0, 10.0, amp=0.035, hz=1.2)
act(B, 42.2, 'jab', J); act(S, 42.15, 'pullback', 0.5)
act(B, 45.5, 'jab', J); act(B, 45.85, 'cross', C); act(S, 45.8, 'pullback', 0.6)

for t0, d in [(3.6, J), (9.1, H), (17.62, C), (21.9, H), (24.25, H), (30.2, H)]: miss(B, imp(t0, d))
json.dump({'bivol': B, 'smith': S}, open('fight.json', 'w'))
xb = B['c0'][0] + sum(m[2] for m in B['moves']); xs = S['c0'][0] - sum(m[2] for m in S['moves'])
print('end gap', round(xs - xb, 2))
