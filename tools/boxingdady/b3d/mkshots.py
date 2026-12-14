import json, math
PI = math.pi
D = [6.51, 5.31, 7.98, 9.82, 7.59, 10.62, 8.7, 5.34, 11.19, 10.02, 9.1, 7.61, 6.97, 11.62, 10.82, 7.49, 8.27]
def B(**k): return dict({'who': 'bivol', 'clip': '14_03', 't0': 8.6, 'x': -1.05, 'z': 0, 'yaw': PI / 2}, **k)
def Sm(**k): return dict({'who': 'smith', 'clip': '13_17', 't0': 9.5, 'x': 1.05, 'z': 0, 'yaw': -PI / 2}, **k)
def orbit(a, R, y): return [-math.sin(a) * R, y, math.cos(a) * R]
S = []
def add(fighters, cam, zone=None): S.append({'dur': D[len(S)], 'fighters': fighters, 'cam': cam, **({'zone': zone} if zone else {})})

# 1 hook: push in over Bivol's back shoulder
add([B(), Sm()], {'p0': [-3.2, 1.7, 1.6], 'p1': [-2.3, 1.55, 0.9], 'l0': [0.6, 1.3, 0], 'l1': [0.8, 1.35, 0], 'fov0': 46, 'fov1': 38})
# 2 scores: high slow orbit
add([B(t0=10.8), Sm(t0=10.6)], {'p0': orbit(0.75, 4.0, 3.3), 'p1': orbit(1.15, 4.0, 3.0), 'l0': [0.3, 0.9, 0], 'fov0': 46, 'ease': 'lin'})
# 3 bars: Bivol solo, side view
add([B(t0=9.2, x=0)], {'p0': [0, 1.3, 2.6], 'p1': [0.4, 1.25, 2.4], 'l0': [0, 1.05, 0], 'fov0': 42, 'ease': 'lin'})
# 4 Smith profile: Smith solo, slow dolly
add([Sm(clip='13_17', t0=8.4, x=0, yaw=-PI / 2 + 0.6)], {'p0': [-0.6, 1.45, 2.6], 'p1': [0.5, 1.4, 2.4], 'l0': [0, 1.15, 0], 'fov0': 40, 'ease': 'lin'})
# 5 tape: side by side, square-on, low
add([B(t0=11.0, x=-0.55, yaw=PI / 2 + 0.9), Sm(t0=8.8, x=0.6, yaw=-PI / 2 - 0.9)], {'p0': [0, 1.15, 2.55], 'p1': [0, 1.15, 2.35], 'l0': [0, 1.05, 0], 'fov0': 54, 'ease': 'lin'})
# 6 zone: high angle, Smith's hook zone
add([B(x=-1.25), Sm(x=1.05, maxR=0.35)], {'p0': [-4.6, 5.6, 0.4], 'p1': [-4.0, 5.0, 0.3], 'l0': [0.5, 0, 0], 'fov0': 50, 'ease': 'lin'}, zone={'x': 1.05, 'z': 0, 'r': 1.75, 't0': 0.8})
# 7 pendulum: Bivol side view, free travel
add([B(t0=9.0, x=0, travel=1.0, maxR=0.9)], {'p0': [0, 1.15, 2.55], 'p1': [0, 1.15, 2.4], 'l0': [0, 1.0, 0], 'fov0': 50, 'ease': 'lin'})
# 8 quote: close on Bivol, half speed
add([B(t0=12.2, x=0, speed=0.5)], {'p0': orbit(-1.3, 2.0, 1.75), 'p1': orbit(-1.0, 1.8, 1.7), 'l0': [0, 1.45, 0], 'fov0': 38})
# 9 science: low-angle slow motion exchange
add([B(t0=9.3, speed=0.35), Sm(t0=9.8, speed=0.35)], {'p0': [-2.6, 0.9, 1.6], 'p1': [-2.3, 0.9, 1.3], 'l0': [0.1, 1.4, 0.2], 'fov0': 48, 'ease': 'lin'})
# 10 distance line, from behind Smith
add([B(x=-1.25), Sm(x=1.05, maxR=0.35)], {'p0': [3.0, 2.8, 0.5], 'p1': [2.7, 2.5, 0.3], 'l0': [-0.9, 0.7, 0], 'fov0': 46, 'ease': 'lin'}, zone={'x': 1.05, 'z': 0, 'r': 1.75, 't0': 0.3})
# 11 trap: Bivol slides to his right (towards -z in his frame), Smith follows
add([B(t0=10.5, speed=0.6, z1=0.55, mt0=1.0, mt1=6.0), Sm(t0=10.0, speed=0.6, yaw=-PI / 2)], {'p0': orbit(0.8, 3.3, 2.0), 'p1': orbit(0.95, 3.1, 1.9), 'l0': [0.4, 1.1, 0.2], 'fov0': 46})
# 12 R7/R12: Smith rocked, low angle + shake
add([B(t0=11.6), Sm(t0=11.9, speed=0.8)], {'p0': orbit(1.0, 3.0, 0.8), 'p1': orbit(1.12, 2.8, 0.8), 'l0': [0.8, 1.4, 0], 'fov0': 46, 'shake': 0.03, 'ease': 'lin'})
# 13 pros: hero orbit around Bivol
add([B(t0=14.3, x=-0.2)], {'p0': orbit(-1.5, 2.8, 1.0), 'p1': orbit(-0.5, 2.8, 1.2), 'l0': [-0.2, 1.25, 0], 'fov0': 42, 'ease': 'lin'})
# 14 cons: corner pressure - Bivol backed near corner, Smith pressing
cx, cz = -2.35, -2.35
add([B(t0=11.4, x=cx + 0.35, z=cz + 0.35, yaw=math.atan2(1, 1), maxR=0.25), Sm(t0=8.6, x=cx + 1.55, z=cz + 1.55, x1=cx + 1.3, z1=cz + 1.3, yaw=math.atan2(-1, -1), maxR=0.3)],
    {'p0': [-2.75, 2.5, 0.6], 'p1': [-2.75, 2.2, 0.2], 'l0': [cx + 0.9, 0.9, cz + 0.9], 'fov0': 52, 'ease': 'lin'})
# 15 son's footage (placeholder short render, not used)
add([B(x=0)], {'p0': [0, 1.4, 3], 'l0': [0, 1.1, 0], 'fov0': 42})
S[-1]['dur'] = 1.0
# 16 quote: backlit, slow
add([B(t0=13.0, x=0, speed=0.5)], {'p0': orbit(-2.3, 2.6, 1.4), 'p1': orbit(-2.0, 2.4, 1.5), 'l0': [0, 1.35, 0], 'fov0': 40})
# 17 CTA face-off orbit
add([B(t0=8.0, x=-0.9, maxR=0.2, speed=0.5), Sm(t0=8.0, x=0.9, maxR=0.2, speed=0.5)], {'p0': orbit(0.7, 3.4, 1.5), 'p1': orbit(1.0, 3.3, 1.6), 'l0': [0.3, 1.3, 0], 'fov0': 44, 'ease': 'lin'})
json.dump(S, open('shots.json', 'w'), indent=1)
print(len(S), 'shots')
