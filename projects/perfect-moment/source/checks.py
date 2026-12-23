"""Numeric checks for "Only Now": reach (strict), planted feet and foot roll, hand/prop contacts, nothing through the closed
door, per-frame jumps, framing of head/hands/kite, caption safe area and clearance to the head and the kite."""
import math
import scene  # noqa  (import path)
import story as S
import rig

n = round(S.FPS*S.DURATION)
T = [i/S.FPS for i in range(n)]
cuts = {round(c*S.FPS) for c in S.CUTS}
st = [S.him_state(t) for t in T]
d = math.dist
print('reach violations:', len(rig.VIOLATIONS), 'of', n, 'frames')
moving = [(0, S.FOOTBACK[1]+.02), (S.TAPS[0]-.2, S.TAPS[-1]+.02), (S.WALK.t0, S.WALK.t1+.02)]+[(a-.02, b+.02) for a, b, _ in S.STOMPS]
slides = [(round(T[i], 2), k, round(d(st[i][k], st[i-1][k]), 2)) for i in range(1, n) if i not in cuts for k in ('foot', 'farfoot') if d(st[i][k], st[i-1][k]) > .05]
print('ankle moves outside doorstep hover / toe taps / walk / stomps:', [s for s in slides if not any(a <= s[0] <= b for a, b in moving)][:5])
print('far (standing) foot moves during the doorstep hover:', len([s for s in slides if s[0] < 1.6 and s[1] == 'farfoot']))
bad = 0; low = []
for i in range(1, n):
    if i in cuts or not S.WALK.t0 < T[i] < S.WALK.t1:
        continue
    mv = [d(st[i][k], st[i-1][k]) > 1.2 for k in ('foot', 'farfoot')]; bad += all(mv)
print('walk: frames with both feet moving >1.2 units:', bad, '| contacts', [(round(a, 2), round(b), w) for a, b, w in S.WALK.contacts])


def sole(s, k):
    a = math.radians(s[k+'_pitch']); x, y = s[k]
    return max(y+dx*math.sin(a)+9*math.cos(a) for dx in (-7, 15))


print('lowest sole point below the floor line: max %.2f' % max(sole(s, k)-S.SOLE for s in st for k in ('foot', 'farfoot')))
g = []
for t, s in zip(T, st):
    if S.door(t) < .999 and (S.seg_name(t) in S.MONTAGE and t < S.seg_start(t)+S.M_SHUT[1] or S.SHUT1[0] <= t <= S.SHUT1[1] or S.OPEN2[0] <= t < S.WALK.t0):
        g.append((round(d(s['farhand'], S.handle(t)), 2), round(t, 2)))
print('hand to door handle while the door moves: max', max(g), '(%d frames)' % len(g))
g = []
for t, s in zip(T, st):
    k = S.kite(t)
    if k['fly'] <= 0:
        x, y = s['hand'][0]-k['x'], s['hand'][1]-k['y']; a = math.radians(-k['ang'])
        u, v = x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)
        g.append((abs(u)/S.KH+(-v/S.KU if v < 0 else v/S.KD), round(t, 2)))
print('hand inside the kite diamond (<1 = on it): max %.2f at %.2f' % max(g))
print('plink: palm (%.0f, %.0f) under the drop at 377, 592' % S.him_state(S.DROP[1])['farhand'])
w = []
for t, s in zip(T, st):
    if S.door(t) < .03:
        k = S.kite(t)
        w.append((round(max(s['head'][0]+36.4, S.kpt(k, S.KH, 0)[0]*(k['fly'] <= 0), s['elbow'][0]+8, s['farelbow'][0]+7.5, s['knee'][0]+9.6, s['foot'][0]+18, s['farhand'][0]+6.6), 1), round(t, 2)))
print('rightmost body/kite point while the door is shut (door slab 309-319, handle hand allowed to 314):', max(w))
j = sorted(((round(d(st[i][k], st[i-1][k]), 1), round(T[i], 3), k) for i in range(1, n) if i not in cuts
            for k in ('head', 'hand', 'farhand', 'hip', 'elbow', 'farelbow', 'knee', 'farknee')), reverse=True)
print('largest per-frame joint moves (world px):', j[:12])
acc = sorted(((round(math.dist([st[i+1][k][c]-st[i][k][c] for c in (0, 1)], [st[i][k][c]-st[i-1][k][c] for c in (0, 1)]), 1), round(T[i], 3), k)
              for i in range(1, n-1) if i not in cuts and i+1 not in cuts for k in ('head', 'hand', 'farhand', 'elbow', 'farelbow', 'hip', 'knee', 'farknee')), reverse=True)
print('largest per-frame speed changes (pops):', acc[:14])
kj = sorted(((round(d((S.kite(T[i])['x'], S.kite(T[i])['y']), (S.kite(T[i-1])['x'], S.kite(T[i-1])['y'])), 1), round(T[i], 3)) for i in range(1, n) if i not in cuts), reverse=True)
print('largest per-frame kite moves:', kj[:4])


def px(t, x, y):
    z, cx, cy = scene.camera(t)
    return 540+(x-cx)*z*2, 960+(y-cy)*z*2


crop, clear, kc, bad, xs, ys, edge = [], [], [], [], [], [], []
for t, s in zip(T, st):
    hx, hy = s['head']
    l, top = px(t, hx-36.4, hy-36.4); r, _ = px(t, hx+36.4, hy)
    crop.append((round(min(l, 1080-r)), round(t, 2)))
    k = S.kite(t); pts = [px(t, *S.kpt(k, *uv)) for uv in ((0, -S.KU), (S.KH, 0), (0, S.KD), (-S.KH, 0))]
    edge.append((round(min(min(x, 1080-x) for x, _ in pts)), round(t, 2), 'kite'))
    for q in ('hand', 'farhand', 'elbow', 'farelbow', 'foot', 'farfoot'):
        x, y = px(t, *s[q]); edge.append((round(min(x, 1080-x, 1920-y)), round(t, 2), q))
    for b in scene.caption_ink(t):
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
        if b[0] < 90 or b[2] > 990 or b[1] < 260 or b[3] > 1500:
            bad.append((round(t, 2), b))
        if b[0]-10 < r and l < b[2]+10:
            clear.append((round(top-b[3]), round(t, 2)))
        kc.append((round(min(y for _, y in pts)-b[3]), round(t, 2)))
print('head margin to the frame side, min px:', min(crop), '| kite corners, hands, elbows, feet min px to a frame edge:', sorted(edge)[:3])
print('caption ink x %d-%d y %d-%d; frames outside the safe area: %d' % (min(xs), max(xs), min(ys), max(ys), len(bad)), bad[:3])
print('min gap caption -> head px:', min(clear), '| caption -> kite px:', min(kc))
