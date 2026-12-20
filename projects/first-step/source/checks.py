"""Numeric motion checks for "One a Day": reach (strict), planted feet outside declared step/jump windows,
hand contacts (floor in the plank, jug grips, chalk on the mark), per-frame jumps, caption safe area."""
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


# feet may only move inside these declared windows
MOVE = [(S.STEPS_BACK[0], S.STEPS_BACK[1]+.02, 'four backward steps'), (S.JUMP[0], S.JUMP[1]+.02, 'jump back to plank'),
        (S.JUMP_IN[0], S.JUMP_IN[1]+.02, 'jump in'), (S.WALK[0], S.WALK[1]+.02, 'walk to the jug (3 steps)')]
slides = []
for i in range(1, n):
    t = i/FPS
    if i in cuts or any(a <= t <= b for a, b, _ in MOVE):
        continue
    for k in ('foot', 'farfoot'):
        if d(him[i-1][k], him[i][k]) > .05:
            slides.append((round(t, 3), k, round(d(him[i-1][k], him[i][k]), 2)))
print('foot moves outside the declared step/jump windows:', len(slides), slides[:8])
for a, b, what in MOVE:
    print('  window %.2f-%.2f %s' % (a, b, what))
# walking: alternating feet, one foot planted at a time
for a, b, name, steps in ((S.STEPS_BACK[0], S.STEPS_BACK[1], 'back steps', S.BACK_STEPS),):
    print('back steps (who, start, end, from, to):', [(w, a_, b_, x0, x1) for w, a_, b_, x0, x1 in steps])
print('walk contacts (t, x, foot):', [(round(t, 2), round(x, 1), w) for t, x, w in S.WALK_F.contacts])
def low(xy, pitch):
    a = math.radians(pitch)
    return max(xy[1] + dx*math.sin(a) + 9*math.cos(a) for dx in (15, -7))


both_air = []
for i in range(n):
    t = i/FPS
    if S.WALK[0] <= t <= S.WALK[1] or S.STEPS_BACK[0] <= t <= S.STEPS_BACK[1]:
        if low(him[i]['foot'], him[i]['foot_pitch']) < S.SOLE-1 and low(him[i]['farfoot'], him[i]['farfoot_pitch']) < S.SOLE-1:
            both_air.append(round(t, 3))
print('frames with both feet off the floor while walking:', len(both_air))

# hands on the floor in the plank
gaps = []
for i in range(n):
    t = i/FPS
    nm = S.seg_name(t)
    inplank = (nm in ('m0', 'm1', 'm2', 'm3')) or (nm == 'c1' and S.JUMP[1] <= t < S.KNEEL[0]) or \
              (nm == 'final' and t < S.JUMP_IN[1])
    if inplank:
        gaps.append(max(d(him[i]['hand'], S.PL_HAND), d(him[i]['farhand'], S.PL_HAND_FAR)))
print('plank: hands -> planted floor points max gap %.2f (%d frames)' % (max(gaps), len(gaps)))
print('plank: lowest point of the hands (y, floor 827 - hand radius 7 = 820):', round(max(max(s['hand'][1], s['farhand'][1]) for s in him), 2))
# jug grips
gaps = []
for i in range(n):
    t = i/FPS
    if S.holding_jug(t) and not (S.seg_name(t) == 'c1' and t >= S.LET_GO[0]):
        if S.seg_name(t) == 'c1':
            g = S.hook_grips(t)
        else:
            g = S.jug_grips(t)
        gaps.append(max(d(him[i]['hand'], g[0]), d(him[i]['farhand'], g[1])))
print('hands -> jug grips max gap while holding: %.2f (%d frames)' % (max(gaps), len(gaps)))
# jug seat
x, y, a = S.jug_state(S.SEAT+.5)
neck = S.jug_frame(x, y, a, 48, 0)
print('jug neck tip when seated: (%.1f, %.1f); dispenser collar top y %.1f, centre x %.1f' % (neck[0], neck[1], S.DISP[2], (S.DISP[0]+S.DISP[1])/2))
# chalk on the mark while drawing
gaps = []
for i in range(n):
    t = i/FPS
    if S.MARK[0] <= t <= S.MARK[1]:
        q = S.smooth((t-S.MARK[0])/(S.MARK[1]-S.MARK[0]))
        a_, b_ = S.MARK1
        tip = (a_[0]+(b_[0]-a_[0])*q, a_[1]+(b_[1]-a_[1])*q)
        gaps.append(d(him[i]['hand'], S.chalk_tip_to_hand(tip)))
print('chalk tip on the drawn line while drawing: max gap %.2f (%d frames)' % (max(gaps), len(gaps)))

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
print('caption ink bounds: x %d-%d, y %d-%d; outside safe area: %d' % (min(xs), max(xs), min(ys), max(ys), len(bad)), bad[:3])
for c in scene.CAPTIONS:
    print('caption %-28s %.2f-%.2f (%.2f s)' % (' / '.join(''.join(s for s, _ in l[2]) for l in c['lines']), c['start'], c['end'], min(c['end'], 20)-c['start']))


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
        worst.append((round(hy - max(b[3] for b in ink)), round(t, 2)))
worst.sort()
print('min clearance caption bottom -> head top (px, 1920 frame):', worst[:3])
