"""Numeric checks for "They Won't Wait": reach (strict), planted feet and paws, hand/ball/dog contacts, per-frame jumps, framing,
caption safe area and clearance to the head."""
import math
import scene
import story as S
import world as W
import rig

n = round(S.FPS*S.DURATION); T = [i/S.FPS for i in range(n)]; cuts = {round(c*S.FPS) for c in S.CUTS}; d = math.dist
st = [S.him(t) for t in T]; dg = [S.dog(t) for t in T]; ba = [S.ball(t) for t in T]
print('reach violations:', len(rig.VIOLATIONS), 'of', n, 'frames')
ok = [(S.KNEEL[0], S.KNEEL[1]+.02), (S.STANDUP[0], S.STANDUP[1]+.02), (S.KICK2-.14, S.KICK2+.32)]
sl = [(round(T[i], 2), k, round(d(st[i][k], st[i-1][k]), 2)) for i in range(1, n) if i not in cuts for k in ('foot', 'farfoot') if d(st[i][k], st[i-1][k]) > .05]
print('his ankles move outside kneel / stand up / the brushing foot:', [s for s in sl if not any(a <= s[0] <= b for a, b in ok)][:6])


def sole(s, k):
    a = math.radians(s[k+'_pitch']); x, y = s[k]
    return max(y+dx*math.sin(a)+9*math.cos(a) for dx in (-7, 15))


print('lowest sole point below the floor: max %.2f' % max(sole(s, k)-S.SOLE for s in st for k in ('foot', 'farfoot')))
bad = {}
for i in range(1, n):
    if i in cuts:
        continue
    for k in ('f1', 'f2', 'h1', 'h2'):
        a, b = (S.dog_w(dg[j], T[j], dg[j][k]) for j in (i-1, i))
        if a[1] > S.SOLE-.3 and b[1] > S.SOLE-.3 and abs(a[0]-b[0]) > .6:
            bad.setdefault(round(T[i], 1), []).append((k, round(b[0]-a[0], 1)))
print('grounded paws that slide > 0.6 per frame, by 0.1 s:', {k: (len(v), max(v, key=lambda z: abs(z[1]))) for k, v in bad.items()})
print('lowest paw below the floor: %.2f' % max(S.dog_w(q, t, q[k])[1]-S.SOLE for q, t in zip(dg, T) for k in ('f1', 'f2', 'h1', 'h2')))
print('stroking hand to crown: max %.1f' % max(d(st[i]['hand'], S.dog_pt(dg[i], 'crown')) for i in range(n) if T[i] > S.PAWSUP+.3))
print('his other hand to crown while he kneels: max %.1f' % max(d(st[i]['farhand'], S.dog_pt(dg[i], 'crown')) for i in range(n) if S.KNEEL[1]+.2 < T[i] < S.STANDUP[0]-.03))
print('front paw to his thigh line (final): x %.0f y %.0f; hip %s knee %s' % (*S.dog_w(dg[-1], 19.9, dg[-1]['f1']), *[tuple(round(v) for v in st[-1][k]) for k in ('hip', 'knee')]))
J = ('head', 'hand', 'farhand', 'hip', 'elbow', 'farelbow', 'knee', 'farknee')
print('largest joint moves per frame:', sorted(((round(d(st[i][k], st[i-1][k]), 1), round(T[i], 3), k) for i in range(1, n) if i not in cuts for k in J), reverse=True)[:8])
print('largest ball moves per frame:', sorted(((round(d(ba[i][:2], ba[i-1][:2]), 1), round(T[i], 3)) for i in range(1, n) if i not in cuts), reverse=True)[:5])
print('largest dog head moves per frame:', sorted(((round(d(S.dog_w(dg[i], T[i], dg[i]['head']), S.dog_w(dg[i-1], T[i-1], dg[i-1]['head'])), 1), round(T[i], 3)) for i in range(1, n) if i not in cuts), reverse=True)[:5])


def px(t, x, y):
    z, cx, cy = scene.camera(t)
    return 540+(x-cx)*z*2, 960+(y-cy)*z*2


edge, clear, out, xs, ys = [], [], [], [], []
for t, s, q, b in zip(T, st, dg, ba):
    hx, hy = s['head']; l, top = px(t, hx-36.4, hy-36.4); r, _ = px(t, hx+36.4, hy)
    edge.append((round(min(l, 1080-r)), round(t, 2), 'head'))
    for k in ('hand', 'farhand', 'elbow', 'farelbow', 'foot'):
        x, y = px(t, *s[k]); edge.append((round(min(x, 1080-x, 1920-y)), round(t, 2), k))
    for k in ('nose', 'crown'):
        x, y = px(t, *S.dog_pt(q, k, t)); edge.append((round(min(x, 1080-x, 1920-y)), round(t, 2), 'dog '+k))
    x, y = px(t, *b[:2]); edge.append((round(min(x, 1080-x)-21), round(t, 2), 'ball'))
    for c in scene.caption_ink(t):
        xs += [c[0], c[2]]; ys += [c[1], c[3]]
        if c[0] < 90 or c[2] > 990 or c[1] < 260 or c[3] > 1500:
            out.append((round(t, 2), c))
        if c[0]-10 < r and l < c[2]+10:
            clear.append((round(top-c[3]), round(t, 2)))
print('closest to a frame edge (px):', sorted(edge)[:3], {k: min(e for e in edge if e[2] == k) for k in ('head', 'dog nose', 'ball')})
print('caption ink x %d-%d y %d-%d; frames outside the safe area: %d' % (min(xs), max(xs), min(ys), max(ys), len(out)), out[:3])
print('min gap caption -> head px:', [min([c for c in clear if a <= c[1] < b] or [None]) for a, b, _ in S.SEGMENTS])
