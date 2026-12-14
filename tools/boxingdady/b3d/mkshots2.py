"""Shot list for the 3D breakdown (one shot per voice line). Camera coords are relative to the fighters' midpoint:
[along Bivol->Smith axis, height, side]. Bivol stands near a=-0.6, Smith near a=+0.6."""
import json
D = [6.51, 5.31, 7.98, 9.82, 7.59, 10.62, 8.7, 5.34, 11.19, 10.02, 9.1, 7.61, 6.97, 11.62, 10.82, 7.49, 8.27]
S = []
def add(t0, cam, speed=1.0, zone=None):
    s = {'dur': D[len(S)], 't0': t0, 'speed': speed, 'cam': cam}
    if zone: s['zone'] = zone
    S.append(s)
# 1 hook: push in over Bivol's shoulder through the 1-2-3
add(11.4, {'p0': [-2.8, 1.7, 1.7], 'p1': [-2.2, 1.6, 1.3], 'l0': [0.45, 1.3, 0], 'l1': [0.5, 1.35, 0], 'fov0': 44, 'fov1': 36})
# 2 scores: high wide orbit, the feel-out
add(0.4, {'p0': [-1.2, 3.2, 3.0], 'p1': [0.4, 3.0, 3.1], 'l0': [0, 0.9, 0], 'fov0': 44, 'ease': 'lin'})
# 3 bars: side-on, jab and step back
add(7.6, {'p0': [-1.0, 1.35, -2.4], 'p1': [-0.8, 1.35, -2.2], 'l0': [0.0, 1.15, 0], 'fov0': 60, 'ease': 'lin'})
# 4 Smith: from behind Bivol, Smith walks forward throwing hooks
add(20.6, {'p0': [-1.9, 1.55, -1.9], 'p1': [-1.7, 1.5, -1.6], 'l0': [0.6, 1.35, 0], 'fov0': 40, 'ease': 'lin'})
# 5 tape: low side view, heights side by side
add(40.2, {'p0': [-1.0, 1.0, 2.6], 'p1': [-0.8, 1.0, 2.4], 'l0': [0.2, 1.15, 0], 'fov0': 56, 'ease': 'lin'})
# 6 zone: high angle, Smith's hook zone on the canvas
add(21.0, {'p0': [-3.2, 4.6, 0.6], 'p1': [-2.8, 4.2, 0.5], 'l0': [0.3, 0, 0], 'fov0': 50, 'yoff': 0.08, 'ease': 'lin'}, zone={'r': 1.05, 't0': 0.6})
# 7 pendulum: slow motion side view, step in - jab - step out
add(7.4, {'p0': [0, 1.2, 2.5], 'p1': [-0.15, 1.2, 2.3], 'l0': [-0.15, 1.0, 0], 'fov0': 50, 'ease': 'lin'}, speed=0.35)
# 8 quote: close on Bivol bouncing
add(37.0, {'p0': [-0.4, 1.45, -2.2], 'p1': [-0.2, 1.45, -2.0], 'l0': [-0.25, 1.3, 0], 'fov0': 46}, speed=0.6)
# 9 science: low angle, 0.3x: hook, Smith's right hand, slip, liver
add(16.6, {'p0': [-0.2, 0.75, 2.2], 'p1': [0.1, 0.8, 2.0], 'l0': [0, 1.3, 0], 'fov0': 50, 'ease': 'lin'}, speed=0.3)
# 10 distance: from behind Smith, his zone, Bivol always just outside
add(23.0, {'p0': [2.3, 2.2, -0.7], 'p1': [2.0, 2.0, -0.5], 'l0': [-0.7, 0.8, 0], 'fov0': 46, 'ease': 'lin'}, zone={'r': 1.05, 't0': 0.3})
# 11 trap: step right, draw the hook, counter right hand (0.6x)
add(27.9, {'p0': [-0.4, 3.3, -2.7], 'p1': [-0.2, 3.0, -2.5], 'l0': [0.0, 0.85, 0.1], 'fov0': 50}, speed=0.6)
# 12 R7/R12: low angle, right hand lands, Smith's legs dip
add(34.0, {'p0': [-0.7, 0.9, -2.4], 'p1': [-0.5, 0.9, -2.2], 'l0': [0.1, 1.3, 0], 'fov0': 58, 'shake': 0.02, 'ease': 'lin'}, speed=0.8)
# 13 pros: hero orbit through the 1-2-3
add(12.0, {'p0': [0.1, 1.2, -2.4], 'p1': [-1.1, 1.3, -2.2], 'l0': [-0.2, 1.2, 0], 'fov0': 46, 'ease': 'lin'})
# 14 cons: Smith pressing, Bivol giving ground - high over Smith's shoulder
add(23.0, {'p0': [1.9, 2.4, 1.2], 'p1': [1.6, 2.2, 0.9], 'l0': [-0.6, 1.0, 0], 'fov0': 44, 'ease': 'lin'})
# 15 son's footage (not rendered in 3D)
add(0, {'p0': [0, 1.3, 2.5], 'l0': [0, 1, 0], 'fov0': 50}); S[-1]['dur'] = 0.5
# 16 quote: backlit, slow
add(43.5, {'p0': [-0.5, 1.4, -2.2], 'p1': [-0.3, 1.45, -2.0], 'l0': [-0.2, 1.3, 0], 'fov0': 46}, speed=0.6)
# 17 CTA: face-off orbit
add(40.0, {'p0': [-1.3, 1.45, 2.4], 'p1': [-0.5, 1.5, 2.6], 'l0': [0.15, 1.3, 0], 'fov0': 50, 'ease': 'lin'})
json.dump(S, open('shots2.json', 'w'), indent=1)
print(len(S))
# 18 outro: slow face-off orbit behind the follow card
S.append({'dur': 6.6, 't0': 46.5, 'speed': 0.7, 'cam': {'p0': [-0.9, 1.5, -2.6], 'p1': [0.9, 1.5, -2.6], 'l0': [0, 1.3, 0], 'fov0': 50, 'ease': 'lin'}})
json.dump(S, open('shots2.json', 'w'), indent=1)
print('with outro', len(S))
