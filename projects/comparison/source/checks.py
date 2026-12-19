"""Numeric motion checks: reach (strict), planted feet, prop contacts, per-frame jumps, caption safe area."""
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


slides = []
for i in range(1, n):
    if i in cuts:
        continue
    for k in ('foot', 'farfoot'):
        if d(him[i-1][k], him[i][k]) > .05:
            slides.append((round(i/FPS, 3), k))
print('foot moves outside cuts (no walking in this story; feet must stay planted):', len(slides), slides[:8])
print('feet:', sorted({(round(s['foot'][0], 1), round(s['foot'][1], 1), round(s['farfoot'][0], 1)) for s in him}))

# far hand on the blind's pull ring while pulling it
gaps = []
for i in range(n):
    t = i/FPS
    if (S.seg_name(t) == 'c1' and S.CORD_REACH[1] <= t < S.CORD_LET) or \
       (S.seg_name(t) == 'final' and S.RING_REACH[1] <= t < S.SNAP[0]):
        gaps.append(d(him[i]['farhand'], S.ring_grip(t)))
print('far hand -> pull ring max gap while pulling: %.2f (%d frames)' % (max(gaps), len(gaps)))
# near hand on the can handle from grab to release
gaps = []
for i in range(n):
    t = i/FPS
    if S.seg_name(t) == 'final' and S.CAN_REACH[1] <= t < S.CAN_LET:
        bx, by, tilt = S.can_state(t)
        a_ = math.radians(tilt)
        gx, gy = S.CAN_GRIP_OFF
        grip = (bx + gx*math.cos(a_) - gy*math.sin(a_), by + gx*math.sin(a_) + gy*math.cos(a_))
        gaps.append(d(him[i]['hand'], grip))
print('near hand -> can handle max gap while holding: %.2f (%d frames)' % (max(gaps), len(gaps)))
# phone stays in the hand until the pocket
i = round(S.POCKET*FPS)-1
print('pocket: hand at %s (hip %s)' % (tuple(round(v) for v in him[i]['hand']), tuple(round(v) for v in him[i]['hip'])))
# leaf lands on the phone screen
i = round(S.LEAF_FALL[1]*FPS)
ll = S.last_leaf(S.LEAF_FALL[1]); ph = S.phone_pos(him[i])
print('leaf on phone at %.2f: leaf %s phone %s gap %.2f' % (S.LEAF_FALL[1], tuple(round(v) for v in ll[:2]), tuple(round(v) for v in ph[:2]), d(ll[:2], ph[:2])))
# touch: hand meets a leaf
i = round(S.TOUCH[1]*FPS)
lv = [l for l in S.leaves(S.TOUCH[1]) if l[5] == 'on']
best = min(d(him[i]['hand'], (x + math.cos(math.radians(a))*12*sz, y + math.sin(math.radians(a))*12*sz)) for x, y, a, sz, h, st in lv)
print('touch @%.2f: hand to nearest leaf blade middle %.1f' % (S.TOUCH[1], best))

# largest per-frame joint move
jumps = []
for i in range(1, n):
    if i in cuts:
        continue
    for k in ('head', 'hand', 'farhand', 'hip', 'foot', 'farfoot', 'elbow', 'farelbow', 'knee', 'farknee'):
        jumps.append((d(him[i][k], him[i-1][k]), round(i/FPS, 3), k))
jumps.sort(reverse=True)
print('largest per-frame joint moves (world px):', [(round(v, 1), t, k) for v, t, k in jumps[:10]])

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


# caption vs head: head top in frame pixels while a caption is up
def head_px(t, s):
    z, cx, cy = scene.camera(t)
    hx, hy = s['head']
    return (540 + (hx-cx)*z*2, 960 + (hy-35.2-cy)*z*2)


worst = []
for i in range(n):
    t = i/FPS
    ink = scene.caption_ink(t)
    if ink:
        hx, hy = head_px(t, him[i])
        worst.append((hy - max(b[3] for b in ink), round(t, 2)))
worst.sort()
print('min clearance caption bottom -> head top (px, 1920 frame):', worst[:3])
