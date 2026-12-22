"""Numeric checks for "One Page": reach (strict), planted feet, hand/book contacts, per-frame jumps, elbow/knee
side flips, framing of head and hands, caption/card safe area and clearance to the head."""
import math
import scene  # noqa  (import path)
import story as S
import rig

n = round(S.FPS*S.DURATION)
T = [i/S.FPS for i in range(n)]
cuts = {round(c*S.FPS) for c in S.CUTS}
st = [S.him_state(t) for t in T]
d = math.dist
print('reach violations:', len(rig.VIOLATIONS))
slides = [(round(T[i], 2), k, round(d(st[i][k], st[i-1][k]), 2)) for i in range(1, n) if i not in cuts for k in ('foot', 'farfoot')
          if d(st[i][k], st[i-1][k]) > .05]
other = [s for s in slides if not (7.0 <= s[0] <= 8.1 or s[0] >= 17.2)]
print('ankle moves outside the tiptoe (7.0-8.1) and the seated toe tap (17.2-): %d' % len(other), other[:4])


def pivot(s, k, dx):
    a = math.radians(s[k+'_pitch']); x, y = s[k]
    return (x+dx*math.cos(a)-9*math.sin(a), y+dx*math.sin(a)+9*math.cos(a))


dr = [d(pivot(st[i], k, 15), pivot(st[i-1], k, 15)) for i in range(1, n) if i not in cuts and 7.0 <= T[i] < 8.3 for k in ('foot', 'farfoot')]
dh = [d(pivot(st[i], 'foot', -7), pivot(st[i-1], 'foot', -7)) for i in range(1, n) if T[i] >= 17.2]
print('tiptoe: toe drift per frame max %.2f; toe tap: heel drift per frame max %.2f' % (max(dr), max(dh)))
# hands on the book whenever he holds it
g = []
for t, s in zip(T, st):
    b = S.book(t)
    if not b:
        continue
    if b['open'] > 0:
        x0, x1, y0, y1 = b['x']-S.HALF*1.1, b['x']+S.HALF*1.1, b['y']-36, b['y']+36
    else:
        hv = b['th']+(S.HERO_H-b['th'])*b['up']
        x0, x1, y0, y1 = b['x']-b['w']/2, b['x']+b['w']/2, b['y']-hv/2, b['y']+hv/2
    for k in ('hand', 'farhand'):
        x, y = s[k]
        g.append((max(x0-x, x-x1, y0-y, y-y1, 0), round(t, 2), k))
print('hand centre outside the held book (hand radius 7): max %.1f at %.2f %s (%d samples)' % (*max(g), len(g)))
print('thud: book y at contact %.2f, slot %.2f' % (S.book(S.THUD-1e-6)['y'], S.row_mid(S.HERO_ROW)))
for t in S.PATS:
    print('pat %.2f: hand bottom -> cover %.1f' % (t, S.ROWS[S.HERO_ROW]['y0']-(S.him_state(t)['hand'][1]+7)))
for t in S.CLAPS:
    s = S.him_state(t); print('clap %.2f: hand gap %.1f (radii 13.6)' % (t, d(s['hand'], s['farhand'])))
j = sorted(((round(d(st[i][k], st[i-1][k]), 1), round(T[i], 3), k) for i in range(1, n) if i not in cuts
            for k in ('head', 'hand', 'farhand', 'hip', 'elbow', 'farelbow', 'knee', 'farknee')), reverse=True)
print('largest per-frame joint moves (world px):', j[:12])
acc = sorted(((round(math.dist([st[i+1][k][c]-st[i][k][c] for c in (0, 1)], [st[i][k][c]-st[i-1][k][c] for c in (0, 1)]), 1), round(T[i], 3), k)
              for i in range(1, n-1) if i not in cuts and i+1 not in cuts for k in ('head', 'hand', 'farhand', 'elbow', 'farelbow', 'hip')), reverse=True)
print('largest per-frame speed changes (pops):', acc[:12])


def px(t, x, y):
    z, cx, cy = scene.camera(t)
    return 540+(x-cx)*z*2, 960+(y-cy)*z*2


crop, clear, cardc, bad, xs, ys = [], [], [], [], [], []
for t, s in zip(T, st):
    hx, hy = s['head']
    l, top = px(t, hx-36.4, hy-36.4); r, _ = px(t, hx+36.4, hy)
    crop.append((round(min(l, 1080-r)), round(t, 2)))
    for b in scene.caption_ink(t):
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
        if b[0] < 90 or b[2] > 990 or b[1] < 260 or b[3] > 1500:
            bad.append((round(t, 2), b))
        if b[0]-10 < r and l < b[2]+10:
            clear.append((round(top-b[3]), round(t, 2)))
    if any(a <= t < c for a, c in (S.CARD1, S.CARD2)):
        cardc.append((round(top-scene.CARD_BOX[3]), round(t, 2), 'head'))
        for k in ('hand', 'farhand'):
            cardc.append((round(px(t, 0, s[k][1]-7)[1]-scene.CARD_BOX[3]), round(t, 2), k))
        if S.book(t):
            cardc.append((round(px(t, 0, S.book(t)['y']-7)[1]-scene.CARD_BOX[3]), round(t, 2), 'book'))
print('head margin to the frame side, min px:', min(crop))
print('caption ink x %d-%d y %d-%d; frames outside the safe area: %d' % (min(xs), max(xs), min(ys), max(ys), len(bad)), bad[:2])
print('counter card px', scene.CARD_BOX, 'inside x 90-990, y 260-1500')
print('min gap caption -> head px:', sorted(clear)[:3], '| counter card -> head/hands/book px:', sorted(cardc)[:4])
