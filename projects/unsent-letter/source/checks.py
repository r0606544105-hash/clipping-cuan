"""Numeric motion checks for "Say It" (unsent-letter): reach (strict), planted feet outside declared step
windows, hand contacts (pen on the line, lid, box, knock, letter hand-over, hug), per-frame jumps,
caption safe area and caption -> head clearance."""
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
fr = [S.friend_state(i/FPS) for i in range(n)]
print('reach violations:', len(rig.VIOLATIONS))


def d(a, b):
    return math.dist(a, b)


MOVE = [(S.EXIT_STEP[0], S.EXIT_STEP[0]+.58, 'exit step (DAY 365)'), (S.D_WALK[0], S.D_WALK[1]+.02, 'walk to the door')]
slides = []
for i in range(1, n):
    t = i/FPS
    if i in cuts or any(a <= t <= b for a, b, _ in MOVE):
        continue
    for k in ('foot', 'farfoot'):
        if d(him[i-1][k], him[i][k]) > .05:
            slides.append((round(t, 3), k, round(d(him[i-1][k], him[i][k]), 2)))
print('his feet: moves outside the declared step windows:', len(slides), slides[:6])
fs = []
for i in range(1, n):
    t = i/FPS
    if fr[i] is None or fr[i-1] is None or S.F_STEP[0] <= t <= S.F_STEP[1]+.02:
        continue
    for k in ('foot', 'farfoot'):
        if d(fr[i-1][k], fr[i][k]) > .05:
            fs.append((round(t, 3), k))
print("friend's feet: moves outside the step window:", len(fs), fs[:6])
for a, b, what in MOVE + [(S.F_STEP[0], S.F_STEP[1], 'friend steps out')]:
    print('  window %.2f-%.2f %s' % (a, b, what))
print('door walk contacts (t, x, foot):', [(round(t, 2), round(x, 1), w) for t, x, w in S.D_WALK_W.contacts])
print('exit contacts:', [(round(t, 2), round(x, 1), w) for t, x, w in S.EXIT_W.contacts])


def low(xy, pitch, facing):
    a = math.radians(pitch)
    return max(xy[1] + dx*facing*math.sin(a) + 9*math.cos(a) for dx in (15, -7))


both_air = []
for i in range(n):
    t = i/FPS
    if S.D_WALK[0] <= t <= S.D_WALK[1]:
        s = him[i]
        if low(s['foot'], s['foot_pitch'], -1) < S.SOLE-1.5 and low(s['farfoot'], s['farfoot_pitch'], -1) < S.SOLE-1.5:
            both_air.append(round(t, 3))
print('frames with both feet off the floor while walking:', len(both_air))

# pen tip on the writing line
gaps = []
for i in range(n):
    t = i/FPS
    st = S.pen_state(t)
    if st and st[2] and S.written(t) and S.written(t)[1] < 1:
        gaps.append(d(him[i]['hand'], S.pen_hand(S.write_tip(t))))
print('pen: hand -> writing grip max gap %.2f (%d frames)' % (max(gaps), len(gaps)))
# lid in the far hand (DAY 1)
gaps = [d(him[i]['farhand'], S.lid_front(i/FPS)) for i in range(n) if S.LID_OPEN[0]+.10 <= i/FPS < S.LID_SHUT[1]]
print('lid: far hand -> lid front edge max gap %.2f (%d frames)' % (max(gaps), len(gaps)))
# letter release into the box: hand inside the mouth
s = S.him_state(S.DROP_IN[1]-1e-3)
print('letter release: hand at (%.1f, %.1f), box mouth x %.0f-%.0f, top y %.0f' % (*s['hand'], S.BOX[0], S.BOX[1], S.BOX[2]))
# knocks
for k in S.KNOCKS:
    s = S.him_state(k)
    print('knock %.2f: knuckles -> door point gap %.2f (door face x %.0f-%.0f)' % (k, d(s['farhand'], S.KNOCK_PT), S.DOOR[0], S.DOOR[1]))
# hand-over
a = S.him_state(S.TAKE[1]); b = S.friend_state(S.TAKE[1])
print('hand-over at %.2f: his hand (%.1f, %.1f), friend hand (%.1f, %.1f), gap %.2f' % (S.TAKE[1], *a['hand'], *b['hand'], d(a['hand'], b['hand'])))
# hug: hands on the other's back
h = S.him_state(18.0); f = S.friend_state(18.0)
print('hug 18.0: his hands x %.0f/%.0f vs friend body x %.0f; friend hands x %.0f/%.0f vs his body x %.0f' % (
    h['hand'][0], h['farhand'][0], f['shoulder'][0], f['hand'][0], f['farhand'][0], h['shoulder'][0]))

jumps = []
for i in range(1, n):
    if i in cuts:
        continue
    for k in ('head', 'hand', 'farhand', 'hip', 'foot', 'farfoot', 'elbow', 'farelbow', 'knee', 'farknee'):
        jumps.append((d(him[i][k], him[i-1][k]), round(i/FPS, 3), k))
jumps.sort(reverse=True)
print('largest per-frame joint moves (world px):', [(round(v, 1), t, k) for v, t, k in jumps[:10]])
fj = []
for i in range(1, n):
    if fr[i] is None or fr[i-1] is None:
        continue
    for k in ('head', 'hand', 'farhand', 'hip', 'foot', 'farfoot', 'elbow', 'farelbow', 'knee', 'farknee'):
        fj.append((d(fr[i][k], fr[i-1][k]), round(i/FPS, 3), k))
fj.sort(reverse=True)
print('friend largest per-frame moves:', [(round(v, 1), t, k) for v, t, k in fj[:5]])

bad = []
xs, ys = [], []
for i in range(n):
    for b in scene.caption_ink(i/FPS):
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
        if b[0] < 90 or b[2] > 990 or b[1] < 260 or b[3] > 1500:
            bad.append((round(i/FPS, 3), b))
print('caption ink bounds: x %d-%d, y %d-%d; outside safe area: %d' % (min(xs), max(xs), min(ys), max(ys), len(bad)), bad[:3])
for c in scene.CAPTIONS:
    print('caption %-34s %.2f-%.2f (%.2f s)' % (' / '.join(''.join(s for s, _ in l[2]) for l in c['lines']), c['start'], c['end'], min(c['end'], 20)-c['start']))


def head_px(t, s):
    z, cx, cy = scene.camera(t)
    hx, hy = s['head']
    return (540 + (hx-cx)*z*2, 960 + (hy-35.2-cy)*z*2)


worst = []
for i in range(n):
    t = i/FPS
    ink = scene.caption_ink(t)
    if not ink:
        continue
    for s in (him[i], fr[i]):
        if s is None:
            continue
        hx, hy = head_px(t, s)
        for b in ink:
            if b[0]-20 < hx < b[2]+20:
                worst.append((round(hy - b[3]), round(t, 2)))
worst.sort()
print('min clearance caption bottom -> head top (px, 1920 frame, heads under the text):', worst[:3])
