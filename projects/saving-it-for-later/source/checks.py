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

# hands in the box at each release (below the rim, inside the box walls)
x0, x1, rim, bot = S.BOX
rel = [S.C1_RELEASE] + [S.SEGMENTS[S.NAMES.index(m)][0]+S.M_RELEASE for m in ('m0', 'm1', 'm2', 'm3')]
for t0 in rel:
    s = him[round(t0*FPS)-1]
    hx, hy = s['hand']
    print('release @%.2f: near hand (%.0f, %.0f) inside box: %s' % (t0, hx, hy, x0 < hx < x1 and rim < hy < bot))

# lid contact while it is pushed shut / open
gaps = []
for i in range(n):
    t = i/FPS
    a = S.segment(t)[0]; name = S.seg_name(t)
    if (name == 'c1' and S.C1_LID[0] <= t < S.C1_LID[1]) or \
       (name not in ('c1', 'final') and S.M_LID[0] <= t-a < S.M_LID[1]):
        gaps.append(d(him[i]['hand'], S._lid_contact(S.lid_angle(t))))
    if name == 'final' and S.LID_PUSH[0] <= t < S.LID_PUSH[1]:
        gaps.append(d(him[i]['hand'], S.lid_edge(S.lid_angle(t))))
print('hand-to-lid max gap while pushing the lid: %.2f (%d frames)' % (max(gaps), len(gaps)))
i = round(S.LID_REACH*FPS)
print('hand-to-lid-edge gap at the reach key: %.2f' % d(him[i]['hand'], S.lid_edge(S.lid_angle(S.LID_REACH))))
for t0 in S.C1_PATS + [S.SEGMENTS[S.NAMES.index(m)][0]+S.M_PAT for m in ('m0', 'm1', 'm2', 'm3')]:
    s = him[round(t0*FPS)]
    print('pat @%.2f gap to lid top: %.2f' % (t0, d(s['hand'], S.pat_point(S.lid_angle(t0)))))
# feet planted while dancing; hand at the top of each snap
for t0 in S.BEATS:
    s = him[round(t0*FPS)]
    print('beat @%.2f hand %s hip %s' % (t0, tuple(round(v) for v in s['hand']), tuple(round(v) for v in s['hip'])))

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
