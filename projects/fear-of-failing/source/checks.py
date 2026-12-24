"""Numeric checks for "Fail Loudly": reach (strict), planted feet and foot roll, hand/prop contacts, per-frame jumps, framing of
head and hands, caption safe area and clearance to the head."""
import math
import scene
import story as S
import world as W
import rig

n = round(S.FPS*S.DURATION); T = [i/S.FPS for i in range(n)]; cuts = {round(c*S.FPS) for c in S.CUTS}; d = math.dist
SA = [S.him(t) for t in T]; st = [x[0] for x in SA]; ma = [x[1] for x in SA]
print('reach violations:', len(rig.VIOLATIONS), 'of', n, 'frames')
walks = [S.IN1, S.OUT1, S.OUT2, S.OUT3, S.IN5]
moving = [(w.t0-.02, w.t1+.02) for w in walks]+[(S.FOOT_OUT[0], S.FOOT_IN[1]+.02), (S.SONG, 20)]
sl = [(round(T[i], 2), k, round(d(st[i][k], st[i-1][k]), 2)) for i in range(1, n) if i not in cuts for k in ('foot', 'farfoot') if d(st[i][k], st[i-1][k]) > .05]
print('ankle moves outside walks / foot test / beat taps:', [s for s in sl if not any(a <= s[0] <= b for a, b in moving)][:5])
print('far (standing) foot moves during the song:', len([s for s in sl if s[0] > S.SONG and s[1] == 'farfoot']), '| during the foot test:', len([s for s in sl if S.FOOT_OUT[0] < s[0] < S.FOOT_IN[1] and s[1] == 'farfoot']))
print('walk frames with both feet moving >1.2:', sum(all(d(st[i][k], st[i-1][k]) > 1.2 for k in ('foot', 'farfoot')) for i in range(1, n) if i not in cuts and any(w.t0 < T[i] < w.t1 for w in walks)))


def sole(s, k):
    a = math.radians(s[k+'_pitch']); x, y = s[k]
    return max(y+dx*math.sin(a)+9*math.cos(a) for dx in (-7, 15))


print('lowest sole point below the floor: max %.2f' % max(sole(s, k)-S.SOLE for s in st for k in ('foot', 'farfoot')))
g = [(round(d(s['farhand'], S.curtain_hand(t)), 2), round(t, 2)) for t, s in zip(T, st) if any(w.t1 <= t < e for w, e in ((S.OUT1, 3.7), (S.OUT2, 5.2), (S.OUT3, 6.7))) or S.N4 <= t < S.IN5.t0]
print('hand on the curtain edge while he hides: max', max(g), len(g), 'frames')
g = [(round(d(s['farhand'], S.mic_pt(a, -1, 206)), 2), round(t, 2)) for t, s, a in zip(T, st, ma) if S.GRAB[1] <= t < S.GRAB[1]+.02 or S.REGRIP+.1 < t < S.BREATH2[0]]
print('far hand on the stand:', max(g), len(g), 'frames')
g = [(round(d(s['hand'], S.mic_pt(a, -1, 222)), 2), round(t, 2)) for t, s, a in zip(T, st, ma) if t >= S.GRAB2[1]]
print('near hand on the stand:', max(g), len(g), 'frames')
for tt in (S.TOUCH, *S.MICTAPS):
    s, a = S.him(tt); print('finger to mic centre at %.2f: %.1f (mic radius 9.4, hand 6.6)' % (tt, d(s['farhand'], S.mic_pt(a, -9, S.POLE+9))))
g = [(round(d(s['mouth'], S.mic_pt(a, -9, S.POLE+9)), 1), round(t, 2)) for t, s, a in zip(T, st, ma) if t > S.SONG+.2]
print('mouth to mic while singing: min', min(g), 'max', max(g))
g = [(round(d(s['head'], S.mic_pt(a, -9, S.POLE+9))-44.6, 1), round(t, 2)) for t, s, a in zip(T, st, ma)]
print('gap head outline to mic ball: min', min(g))
J = ('head', 'hand', 'farhand', 'hip', 'elbow', 'farelbow', 'knee', 'farknee')
print('largest joint moves per frame:', sorted(((round(d(st[i][k], st[i-1][k]), 1), round(T[i], 3), k) for i in range(1, n) if i not in cuts for k in J), reverse=True)[:12])
print('largest speed changes (pops):', sorted(((round(math.dist([st[i+1][k][c]-st[i][k][c] for c in (0, 1)], [st[i][k][c]-st[i-1][k][c] for c in (0, 1)]), 1), round(T[i], 3), k)
      for i in range(1, n-1) if i not in cuts and i+1 not in cuts for k in J), reverse=True)[:14])
sh = [S.sheet(t) for t in T]
print('largest sheet moves:', sorted(((round(d((sh[i]['x'], sh[i]['y']), (sh[i-1]['x'], sh[i-1]['y'])), 1), round(T[i], 3)) for i in range(1, n) if i not in cuts), reverse=True)[:4])


def px(t, x, y):
    z, cx, cy = scene.camera(t)
    return 540+(x-cx)*z*2, 960+(y-cy)*z*2


edge, clear, bad, xs, ys = [], [], [], [], []
for t, s in zip(T, st):
    hx, hy = s['head']; l, top = px(t, hx-36.4, hy-36.4); r, _ = px(t, hx+36.4, hy)
    edge.append((round(min(l, 1080-r)), round(t, 2), 'head'))
    for q in ('hand', 'farhand', 'elbow', 'farelbow', 'foot', 'farfoot'):
        x, y = px(t, *s[q])
        if s[q][0] > S.edge(t, s[q][1]):
            edge.append((round(min(x, 1080-x, 1920-y)), round(t, 2), q))
    if S.seg_name(t) == 'last':
        x, y = px(t, S.KID_X+30, 741); edge.append((round(1080-x), round(t, 2), 'kid'))
    for b in scene.caption_ink(t):
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
        if b[0] < 90 or b[2] > 990 or b[1] < 260 or b[3] > 1500:
            bad.append((round(t, 2), b))
        if b[0]-10 < r and l < b[2]+10:
            clear.append((round(top-b[3]), round(t, 2)))
print('min distance to a frame edge:', sorted(edge)[:4])
print('caption ink x %d-%d y %d-%d; frames outside the safe area: %d' % (min(xs), max(xs), min(ys), max(ys), len(bad)), bad[:3])
print('min gap caption -> head px:', [min([c for c in clear if a <= c[1] < b] or [None]) for a, b, _ in S.SEGMENTS])
