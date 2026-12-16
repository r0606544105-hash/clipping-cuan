"""Numeric motion checks: reach (strict), planted feet, prop contacts, per-frame jumps, caption safe area."""
import math
import sys
sys.path.insert(0, 'common')
import scene  # noqa
import story as S
import rig

FPS = 60
n = round(FPS*S.DURATION)
cuts = {round(c*FPS) for c in S.CUTS}
him = [S.him_state(i/FPS) for i in range(n)]
mom = [S.mom_state(i/FPS) if S.mom_present(i/FPS) else None for i in range(n)]
print('reach violations:', len(rig.VIOLATIONS))


def d(a, b):
    return math.dist(a, b)


# feet: seated feet never move; her feet only move inside the walk
slides = []
for i in range(1, n):
    t = i/FPS
    if i in cuts:
        continue
    for k in ('foot', 'farfoot'):
        if d(him[i-1][k], him[i][k]) > .05:
            slides.append(('him', round(t, 3), k))
        if mom[i] and mom[i-1] and not (S.WALK.t0 - .02 <= t <= S.WALK.t1 + .02):
            if d(mom[i-1][k], mom[i][k]) > .05:
                slides.append(('mom', round(t, 3), k))
print('foot slides outside walks:', len(slides), slides[:8])

# walk: alternating planted feet, never both airborne
both_air = 0
for i in range(n):
    t = i/FPS
    if S.WALK.t0 <= t <= S.WALK.t1:
        s = mom[i]
        air = [abs(s[k][1]-rig.ANKLE) > 1.0 for k in ('foot', 'farfoot')]
        both_air += all(air)
print('walk frames with both feet airborne:', both_air)
print('walk steps (who, land x):', [(w, round(l, 1)) for w, a, b, st, l in S.WALK.steps])

# contacts
taps = []
for a, b, out in S.CALLS:
    if out == 'declined':
        i = round(b*FPS)
        taps.append(round(d(him[i]['hand'], S.RED_H), 2))
print('decline taps: hand-to-red-button gap at the tap frame:', taps)
gl = max(d(him[i]['hand'], S.lid_grip(i/FPS)) for i in range(n) if S.LID_CLOSE[0] <= i/FPS < S.LID_CLOSE[1])
print('hand-lid max gap while closing: %.2f' % gl)
i = round(S.PICK_H*FPS)
print('hand-phone gap at pickup: %.2f' % d(him[i]['hand'], S.GRIP_H))
i = round(S.GRAB_M*FPS)
print('her hand-phone gap at grab: %.2f' % d(mom[i]['hand'], S.GRIP_M))
for t0 in (2.40, 4.54, 9.60):
    i = round(t0*FPS)
    print('her hand-stand gap when setting the phone down @%.2f: %.2f' % (t0, d(mom[i]['hand'], S.GRIP_M)))
cg = []
for i in range(n):
    t = i/FPS
    if mom[i] and S.seg_name(t) == 'final':
        cg.append(d(mom[i]['farhand'], S.cane_handle(t)))
print('her far hand - cane handle max gap: %.2f' % max(cg))
# phone at the ear sits on the head
eg = []
for i in range(n):
    t = i/FPS
    for s, ph in ((him[i], S.his_phone(t, him[i])), (mom[i], S.her_phone(t, mom[i]) if mom[i] else None)):
        if ph and ph[3] == 'ear':
            eg.append(d((ph[0], ph[1]), s['head']))
print('phone-at-ear distance from head centre: max %.1f (head radius 35)' % max(eg))

# largest per-frame joint move
jumps = []
for name, st in (('him', him), ('mom', mom)):
    for i in range(1, n):
        if i in cuts or not st[i] or not st[i-1]:
            continue
        for k in ('head', 'hand', 'farhand', 'hip', 'foot', 'farfoot'):
            jumps.append((d(st[i][k], st[i-1][k]), round(i/FPS, 3), name, k))
jumps.sort(reverse=True)
print('largest per-frame joint moves (world px):', [(round(v, 1), t, nm, k) for v, t, nm, k in jumps[:8]])

# captions: solid ink inside the safe area for every frame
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
