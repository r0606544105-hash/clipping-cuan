"""Numeric motion checks: reach (strict), planted-foot slide, prop contacts, per-frame jumps."""
import math, sys
sys.path.insert(0, 'common')
import scene  # noqa
import story as S, rig
FPS = 60
n = round(FPS*S.DURATION)
st = [S.state(i/FPS) for i in range(n)]
print('reach violations:', len(rig.VIOLATIONS))
cuts = {math.ceil(a*FPS-1e-6) for a, b, k, kk in S.SEGMENTS}
# feet planted while standing (outside walks, not in bed / chair transitions)
slides = []
for i in range(1, n):
    t = i/FPS
    if i in cuts or S.WALK.t0-.02 <= t <= S.WALK.t1+.02:
        continue
    for f in ('foot', 'farfoot'):
        a, b = st[i-1][f], st[i][f]
        if abs(a[1]-rig.ANKLE) < .5 and abs(b[1]-rig.ANKLE) < .5 and abs(a[0]-b[0]) > .05:
            slides.append((round(t, 3), f, round(b[0]-a[0], 2)))
print('planted-foot slides:', len(slides), slides[:10])
# contacts
def d(a, b): return math.dist(a, b)
mx = max(d(st[i]['farhand'], S.knob(i/FPS)) for i in range(n) if S.GRAB <= i/FPS < S.CLOSE[1])
print('hand-knob max gap during drawer action: %.2f' % mx)
mx = max(d(st[i]['hand'], S.cord_grip(i/FPS)) for i in range(n) if S.BLINDS[0] <= i/FPS < S.BLINDS[1])
print('hand-cord max gap while pulling: %.2f' % mx)
gaps = []
for i in range(n):
    t = i/FPS
    ph = S.phone(t, st[i])
    if ph and ph[4] == 'above':
        mid = ((st[i]['hand'][0]+st[i]['farhand'][0])/2, (st[i]['hand'][1]+st[i]['farhand'][1])/2)
        gaps.append(d(mid, (ph[0], ph[1]+6)))
print('phone-in-hands max gap: %.2f' % max(gaps))
# biggest per-frame joint jump outside cuts and fast actions
jumps = []
for i in range(1, n):
    if i in cuts:
        continue
    for k in ('head', 'hand', 'farhand', 'hip', 'foot', 'farfoot'):
        v = d(st[i][k], st[i-1][k])
        jumps.append((v, round(i/FPS, 3), k))
jumps.sort(reverse=True)
print('largest per-frame joint moves (world px):', [(round(v, 1), t, k) for v, t, k in jumps[:8]])
