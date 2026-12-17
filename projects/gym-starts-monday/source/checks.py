"""Numeric motion checks: reach (strict), planted feet, walks, prop contacts, per-frame jumps, caption safe area."""
import math
import sys
sys.path.insert(0, 'common')
import scene  # noqa
import story as S
import rig

FPS = 60
n = round(FPS*S.DURATION)
cuts = {i for i in range(1, n) if S.seg_name(i/FPS) != S.seg_name((i-1)/FPS)}
him = [S.him_state(i/FPS) for i in range(n)]
print('reach violations:', len(rig.VIOLATIONS))


def d(a, b):
    return math.dist(a, b)


def moving_window(t):
    """Feet are allowed to move only while slipping into the shoes and while walking."""
    for a, b in (S.SLIP_N, S.SLIP_F, (S.WALK.t0, S.WALK.t1), (S.WALK2.t0, S.WALK2.t1)):
        if a - .02 <= t <= b + .02:
            return True
    return False


slides = []
for i in range(1, n):
    t = i/FPS
    if i in cuts or moving_window(t):
        continue
    for k in ('foot', 'farfoot'):
        if d(him[i-1][k], him[i][k]) > .05:
            slides.append((round(t, 3), k))
print('foot slides outside slip/walk windows:', len(slides), slides[:8])

for name, w in (('walk 1', S.WALK), ('walk 2', S.WALK2)):
    both = 0
    for i in range(n):
        t = i/FPS
        if w.t0 <= t <= w.t1:
            s = him[i]
            both += all(abs(s[k][1]-rig.ANKLE) > 1.0 for k in ('foot', 'farfoot'))
    print(f'{name}: frames with both feet airborne: {both}; steps (who, land x):',
          [(who, round(l, 1)) for who, a, b, st, l in w.steps])

# contacts
i = round(S.SLIP_N[1]*FPS); j = round(S.SLIP_F[1]*FPS)
print('feet in the shoes after the slip: near %.2f far %.2f' % (d(him[i]['foot'], S.SHOE_N), d(him[j]['farfoot'], S.SHOE_F)))
g = [max(d(him[i]['hand'], (S.SHOE_N[0]+5, 801)), d(him[i]['farhand'], (S.SHOE_F[0]+4, 803)))
     for i in range(n) if S.BEND[1] <= i/FPS < S.TIE[1]]
print('hands-to-laces max distance while tying: %.2f (tying loop amplitude 3.2)' % max(g))
g = [d(him[i]['hand'], S.handle(i/FPS)) for i in range(n) if S.DOOR_OPEN[0] <= i/FPS < S.DOOR_OPEN[1]]
print('hand-to-door-handle max gap while opening: %.2f' % max(g))
i = round(S.REACH_DOOR*FPS)
print('hand-to-handle gap at the reach key: %.2f' % d(him[i]['hand'], S.HANDLE))
for t0 in (S.GRIP, S.ROCK1, S.ROCK2):
    i = round(t0*FPS)
    print('hands on thighs @%.2f: near %s far %s' % (t0, tuple(round(v) for v in him[i]['hand']), tuple(round(v) for v in him[i]['farhand'])))
dips = []
for t0 in S.all_bites():
    i = round((t0-.38)*FPS)
    dips.append(round(d(him[i]['hand'], (466, 708)), 2))
print('hand in the bag before each bite (gap to bag opening):', dips)
mg = []
for t0 in S.all_bites():
    i = round(t0*FPS)
    s = him[i]; hx, hy = s['head']
    mg.append(round(d(s['hand'], (hx-28, hy+16)), 2))
print('hand at mouth at each crunch (gap):', mg)
bg = max(d(him[i]['farhand'], S.BAG) for i in range(n) if i/FPS < S.GRIP-.3)
print('far hand holds the bag until the final act, max drift from lap: %.1f' % bg)

# largest per-frame joint move
jumps = []
for i in range(1, n):
    if i in cuts:
        continue
    for k in ('head', 'hand', 'farhand', 'hip', 'foot', 'farfoot'):
        jumps.append((d(him[i][k], him[i-1][k]), round(i/FPS, 3), k))
jumps.sort(reverse=True)
print('largest per-frame joint moves (world px):', [(round(v, 1), t, k) for v, t, k in jumps[:8]])

bad = []
xs, ys = [], []
for i in range(n):
    for b in scene.caption_ink(i/FPS):
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
        if b[0] < 90 or b[2] > 990 or b[1] < 260 or b[3] > 1500:
            bad.append((round(i/FPS, 3), b))
print('caption ink bounds: x %d-%d, y %d-%d; outside safe area: %d' % (min(xs), max(xs), min(ys), max(ys), len(bad)))
for c in scene.CAPTIONS:
    print('caption %-28s %.2f-%.2f (%.2f s)' % (' / '.join(''.join(s for s, _ in l[2]) for l in c['lines']), c['start'], c['end'], min(c['end'], 20)-c['start']))
