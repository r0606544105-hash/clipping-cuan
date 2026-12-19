"""Authored action timeline for "Stop Watching" (idea slug: comparison; 20 s, 60 fps).

One living room, one actor.  He stands facing RIGHT next to a low cabinet; on
it sit a watering can (left) and a potted plant (right) in front of a window
with a roller blind (pull ring on the window's left edge).  A DAY card hangs
on the wall behind him.  He scrolls his phone: other people's glowing lives
pop out of it as feed cards (beach, party, new car ...).  This file is the
single semantic cue source: picture, captions and sound all read it.

Story: the sun glares on his screen, so he pulls the blind half down.  The
days flip (DAY 38, 94, 167, 243): through the gap under the blind a sunset,
a rainbow, a starry night and rain go by unseen; the plant next to him loses
a leaf every time, droops and browns; he hunches deeper over the glowing
screen while the room goes dark.  DAY 365: blind fully down, one leaf left.
It falls, drifts and lands right on his phone screen: the glow goes out.  He
looks at it, puts the phone in his pocket, looks at his plant, tugs the blind
ring: the blind snaps up and sunlight floods in.  He waters the plant; it
straightens up, turns green, grows new leaves and blooms.  He touches a leaf.
"Stop watching / start living."
"""
import math

from drawing import clamp, mix
from rig import A, R, H, keys, sample_keys, skeleton, smooth, ANKLE

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- segments (day cuts)
SEGMENTS = [(0.00, 3.20, 'c1'), (3.20, 4.45, 'm0'), (4.45, 5.70, 'm1'), (5.70, 6.95, 'm2'),
            (6.95, 8.20, 'm3'), (8.20, 20.0, 'final')]
CUTS = [s[0] for s in SEGMENTS[1:]]
NAMES = [s[2] for s in SEGMENTS]
DAY = {'c1': 1, 'm0': 38, 'm1': 94, 'm2': 167, 'm3': 243, 'final': 365}
VIEW = {'c1': 'day', 'm0': 'sunset', 'm1': 'rainbow', 'm2': 'stars', 'm3': 'rain', 'final': 'grey'}
GLOOM = {'c1': 0., 'm0': .25, 'm1': .45, 'm2': .65, 'm3': .82, 'final': 1.}
HEALTH = {'c1': 1., 'm0': .78, 'm1': .58, 'm2': .40, 'm3': .22, 'final': .06}
HUNCH = {'c1': 0., 'm0': .2, 'm1': .4, 'm2': .6, 'm3': .8, 'final': 1.}


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def seg_name(t):
    return segment(t)[2]


def seg_start(t):
    return segment(t)[0]


# ------------------------------------------------------------- set geometry (world units, SOLE = 827)
CABINET = (346.0, 466.0, 700.0)       # x0, x1, top y
POT = (392.0, 438.0, 652.0, 700.0)    # x0, x1, rim y, bottom y
STEM = (415.0, 652.0)                 # plant base
CAN_REST = (364.0, 700.0)             # watering can base centre on the cabinet
CAN_GRIP_OFF = (0.0, -40.0)           # handle grip relative to the can base (upright)
WIN = (392.0, 440.0, 478.0, 604.0)
RING_X = 382.0                        # blind pull ring hangs on the window's left edge
RING_TOP = 570.0                      # ring y when the blind is up
RING_DROP = 34.0                      # ring y travel for a fully lowered blind
FEED = (248.0, 586.0)                 # feed card slot (left of his head)

# ------------------------------------------------------------- key times
FLICKS_C1 = [0.10, 0.70, 1.30, 2.86]  # thumb flicks (each pops a card .05 later)
GLARE = (1.62, 2.00)                  # the sun hits his screen
CORD_REACH = (1.86, 2.20)
CORD_PULL = (2.20, 2.52)              # pulls the blind half down
CORD_LET = 2.62
M_FLICKS = [.18, .72]                 # montage flicks (relative to segment start)
M_LEAF = (.10, .80)                   # a leaf falls off the plant (relative)
FLICKS_F = [8.44, 9.04]
TREMBLE = (8.60, 9.50)                # last leaf trembles
LEAF_FALL = (9.50, 10.50)             # ... falls and lands on his screen
FLINCH = (10.50, 10.66)
LOOK_PHONE = (10.66, 10.96)
LOWER = (11.00, 11.44)                # phone down into his pocket
POCKET = 11.42
LEAF_SLIDE = (11.04, 11.56)           # the leaf slides off the phone onto the floor
LOOK_PLANT = (11.48, 11.90)
RING_REACH = (11.92, 12.22)
TUG = (12.22, 12.40)                  # pulls the ring down ...
SNAP = (12.40, 12.70)                 # ... lets go: the blind snaps up
SUN = (12.46, 13.10)
SHADE = (12.56, 12.92)                # far hand shades his eyes
LOOK_OUT = (13.04, 13.40)             # straightens, looks out
CAN_REACH = (13.42, 13.84)
LIFT = (13.84, 14.30)
TILT = (14.30, 14.56)
POUR = (14.52, 16.06)
GROW = (14.80, 16.40)
BLOOM = (15.90, 16.50)
UNTILT = (16.04, 16.24)
SET_DOWN = (16.24, 16.66)
CAN_LET = 16.66
TOUCH = (17.06, 17.46)                # near hand touches a leaf
TOUCH_HIT = 17.40
BIRD = (17.70, 18.30)                 # a bird lands on the outside ledge


def gloom(t):
    """0 = warm bright room, 1 = dark (phone-lit only); the sun clears it."""
    name = seg_name(t)
    g = GLOOM[name]
    if name == 'c1':
        g = .18*smooth((t-CORD_PULL[0])/(CORD_PULL[1]-CORD_PULL[0]))
    return g*(1-sun(t))


def sun(t):
    if seg_name(t) != 'final':
        return 0.
    return smooth((t-SUN[0])/(SUN[1]-SUN[0]))


def blind(t):
    """0 = blind up, 1 = fully down."""
    name = seg_name(t)
    if name == 'c1':
        return .5*smooth((t-CORD_PULL[0])/(CORD_PULL[1]-CORD_PULL[0]))
    if name != 'final':
        return .5
    if t < SNAP[0]:
        return 1.
    q = clamp((t-SNAP[0])/(SNAP[1]-SNAP[0]))
    return 1 - (1-(1-q)**2.2)


def ring_y(t):
    """Pull ring height: hangs from the blind; follows his hand while he pulls (cord stretched a little)."""
    name = seg_name(t)
    y = RING_TOP + RING_DROP*blind(t)
    if name == 'c1':
        stretch = smooth((t-CORD_REACH[1])/.12)*(1-smooth((t-CORD_PULL[1])/(CORD_LET-CORD_PULL[1])))
        y += 6*stretch
    if name == 'final':
        if TUG[0] <= t < SNAP[0]:
            y += 18*smooth((t-TUG[0])/(TUG[1]-TUG[0]))
        elif SNAP[0] <= t < SNAP[0]+.9:
            u = t-SNAP[0]
            y += 18*math.exp(-u*30) + 9*math.exp(-u*6)*math.sin(u*24)
    return y


def ring_grip(t):
    return (RING_X, ring_y(t)+5)


def health(t):
    name = seg_name(t)
    h = HEALTH[name]
    if name != 'final':
        a = seg_start(t)
        prev = HEALTH[NAMES[NAMES.index(name)-1]] if name != 'c1' else 1.
        return mix(prev, h, smooth((t-a)/.6)) if name != 'c1' else 1.
    return mix(HEALTH['m3'], h, smooth((t-8.2)/.6)) if t < GROW[0] else mix(h, 1., smooth((t-GROW[0])/(GROW[1]-GROW[0])))


def bloom(t):
    return smooth((t-BLOOM[0])/(BLOOM[1]-BLOOM[0])) if seg_name(t) == 'final' else 0.


# ------------------------------------------------------------- poses
def base(name):
    h = HUNCH[name]
    return dict(hip=(300, 684+4*h), torso=-86+8*h, head=10+12*h, neck=7*h,
                hand=R(36-6*h, 30-2*h), far=R(-5, 100), foot=(308, ANKLE), farfoot=(284, ANKLE),
                facing=1, kb=1, hb=1, fb=1)


def c1_keys():
    b = base('c1')
    return [
        (0.00, dict(b)),
        (0.40, dict(head=12)),
        (1.10, dict(head=13, torso=-85)),
        (GLARE[0], dict()),
        (GLARE[0]+.18, dict(head=-4, torso=-88, hand=R(30, 38))),          # squints away from the glare
        (CORD_REACH[0], dict()),
        (CORD_REACH[1], dict(far=A(RING_X, RING_TOP+5), torso=-82, head=4)),   # far hand on the ring
        # CORD_PULL: far hand follows the ring (set in him_pose)
        (CORD_LET, dict(far=A(RING_X, RING_TOP+RING_DROP*.5+5))),
        (CORD_LET+.30, dict(far=R(-5, 100), hand=R(36, 30), torso=-85, head=12)),
        (3.20, dict(head=14)),
    ]


def m_keys(name):
    a = SEGMENTS[NAMES.index(name)][0]
    b = base(name)
    prev = base(NAMES[NAMES.index(name)-1])
    return [
        (a, dict(prev, head=prev['head']+2)),
        (a+.30, dict()),
        (a+.75, dict(b)),                    # leans in closer, deeper hunch
        (a+1.25, dict(head=b['head']+2)),
    ]


_KEYS = {'c1': keys(*c1_keys())}
for _n in ('m0', 'm1', 'm2', 'm3'):
    _KEYS[_n] = keys(*m_keys(_n))

OLD = base('final')
POCKET_HAND = R(12, 96)
CAN_GRIP = (CAN_REST[0]+CAN_GRIP_OFF[0], CAN_REST[1]+CAN_GRIP_OFF[1])
POUR_HAND = (376.0, 618.0)            # near hand (can handle) while pouring
TOUCH_PT = (402.0, 596.0)
FINAL = [
    (8.20, dict(OLD)),
    (9.40, dict(head=OLD['head']+2)),
    (LEAF_FALL[1], dict()),
    (FLINCH[1], dict(head=OLD['head']-8, torso=OLD['torso']-3)),             # flinch: the screen went dark
    (LOOK_PHONE[1], dict(head=OLD['head']+6, hand=R(34, 24))),               # looks at the leaf on the screen
    (LOWER[0], dict()),
    (LOWER[1], dict(hand=POCKET_HAND, torso=-82, head=12)),                  # phone into his pocket
    (LOOK_PLANT[1], dict(head=16, torso=-82, neck=5)),                       # looks at the dying plant
    (RING_REACH[0], dict()),
    (RING_REACH[1], dict(far=A(RING_X, RING_TOP+RING_DROP+5), head=-2, torso=-80)),
    # TUG / SNAP: far hand follows the ring (set in him_pose)
    (TUG[1], dict(far=A(RING_X, RING_TOP+RING_DROP+18+5), torso=-80)),
    (SNAP[0]+.06, dict(far=A(RING_X-6, RING_TOP+RING_DROP+16))),
    (SHADE[0], dict(head=-10, torso=-86, neck=2)),
    (SHADE[1], dict(far=H(30, -12), head=-12, torso=-88, neck=0)),           # shades his eyes
    (LOOK_OUT[0], dict()),
    (LOOK_OUT[0]+.16, dict(far=R(48, 4), head=-9)),
    (LOOK_OUT[0]+.34, dict(far=R(30, 62))),
    (LOOK_OUT[1]+.16, dict(far=R(-5, 100), head=-8, torso=-89)),                 # stands tall, looks out
    (CAN_REACH[0], dict()),
    (CAN_REACH[1], dict(hand=A(*CAN_GRIP), torso=-80, head=10)),             # hand on the can's handle
    (LIFT[0]+.04, dict()),
    (LIFT[1], dict(hand=A(*POUR_HAND), torso=-84, head=14)),                 # lifts it over the pot
    (UNTILT[1], dict(head=16)),
    (SET_DOWN[1], dict(hand=A(*CAN_GRIP), torso=-80, head=10)),              # sets it back down
    (CAN_LET+.30, dict(hand=R(20, 80), torso=-86, head=6)),
    (TOUCH[0], dict()),
    (TOUCH[1], dict(hand=A(*TOUCH_PT), torso=-82, head=8)),                  # touches a leaf
    (TOUCH[1]+.14, dict()),
    (TOUCH[1]+.62, dict(hand=R(10, 96), far=R(-6, 98), torso=-89, head=-6)),
    (20.0, dict(head=-8)),
]
_FKEYS = keys(*FINAL)


def flicks():
    out = list(FLICKS_C1)
    for n in ('m0', 'm1', 'm2', 'm3'):
        a = SEGMENTS[NAMES.index(n)][0]
        out += [a+m for m in M_FLICKS]
    return out + FLICKS_F


FLICKS = flicks()
POPS = [f+.05 for f in FLICKS]
CARD_KINDS = ['beach', 'party', 'car', 'trophy', 'plane', 'hearts', 'cake', 'mountain',
              'dumbbell', 'music', 'ring', 'pool', 'beach', 'party']


def him_pose(t):
    name = seg_name(t)
    p = sample_keys(t, _FKEYS if name == 'final' else _KEYS[name])
    # far hand follows the pull ring while pulling it
    if name == 'c1' and CORD_PULL[0] <= t < CORD_LET:
        p['far'] = A(*ring_grip(t))
    if name == 'final' and TUG[0] <= t < SNAP[0]:
        p['far'] = A(*ring_grip(t))
    # thumb flicks: the phone hand dips and recovers
    if phone_in_hand(t):
        for f in FLICKS:
            if 0 <= t-f < .18:
                u = (t-f)/.18
                _offset(p, 'hand', .8*math.sin(math.pi*u), 2.2*math.sin(math.pi*u))
    # the hand stays on the can while carrying it (no extra motion while lifting)
    # small sigh in each montage segment: shoulders sink
    if name in ('m0', 'm1', 'm2', 'm3'):
        u = t-seg_start(t)
        if .95 <= u < 1.25:
            p['torso'] += 2.5*math.sin(math.pi*(u-.95)/.3)
    # leaf touch: a little bounce of the wrist
    # contentment sway at the end
    if name == 'final' and t >= TOUCH[1]+.62:
        u = t-(TOUCH[1]+.62)
        env = smooth(u/.6)
        p['head'] += 2.2*env*math.sin(u*2*math.pi*.5)
        hx, hy = p['hip']
        p['hip'] = (hx, hy - 1.4*env*abs(math.sin(u*math.pi*.5*2)))
    # breathing
    p['torso'] += .45*math.sin(t*2.8)
    p['fb'] = 1 if p['fb'] >= 0 else -1
    return p


def _offset(p, key, dx, dy):
    v = p[key]
    if isinstance(v[0], str):
        kind, (x, y) = v
        p[key] = (kind, (x+dx, y+dy))
    else:
        (ka, (xa, ya)), (kb, (xb, yb)), q = v
        p[key] = ((ka, (xa+dx, ya+dy)), (kb, (xb+dx, yb+dy)), q)


def him_state(t):
    return skeleton(him_pose(t), t)


# ------------------------------------------------------------- props
def phone_in_hand(t):
    return not (seg_name(t) == 'final' and t >= POCKET)


def screen_on(t):
    """Phone screen brightness 0..1 (covered by the leaf at the end)."""
    if seg_name(t) != 'final':
        return 1.
    if t < LEAF_FALL[1]:
        return 1.
    return .12*(1-smooth((t-LEAF_FALL[1])/.15)) + 0.


def phone_glow(t):
    """How strongly the screen lights him and the room (stronger as the room darkens)."""
    s = screen_on(t)
    if seg_name(t) == 'final' and t >= LEAF_FALL[1]:
        s = 1-smooth((t-LEAF_FALL[1])/.12)
    return s*mix(.45, 1., gloom(t) if seg_name(t) != 'final' else 1.)


def glare(t):
    if seg_name(t) != 'c1':
        return 0.
    return math.sin(math.pi*clamp((t-GLARE[0])/(GLARE[1]+.25-GLARE[0])))


def can_state(t):
    """(base x, base y, tilt deg) of the watering can."""
    if seg_name(t) != 'final' or t < LIFT[0] or t >= CAN_LET:
        return (CAN_REST[0], CAN_REST[1], 0.)
    s = him_state(t)
    hx, hy = s['hand']
    tilt = 0.
    if t >= TILT[0]:
        tilt = 40*smooth((t-TILT[0])/(TILT[1]-TILT[0]))
    if t >= UNTILT[0]:
        tilt = 40*(1-smooth((t-UNTILT[0])/(UNTILT[1]-UNTILT[0])))
    # base relative to the grip, rotated by the tilt (pivot at the grip)
    a = math.radians(tilt)
    gx, gy = -CAN_GRIP_OFF[0], -CAN_GRIP_OFF[1]
    bx = hx + gx*math.cos(a) - gy*math.sin(a)
    by = hy + gx*math.sin(a) + gy*math.cos(a)
    return (bx, by, tilt)


def pouring(t):
    if seg_name(t) != 'final':
        return 0.
    return clamp((t-POUR[0])/.08)*clamp((POUR[1]-t)/.1)


def cards(t):
    """Feed cards: list of (kind, x, y, scale, alpha, tilt)."""
    out = []
    if seg_name(t) == 'final' and t >= LEAF_FALL[1]:
        fade = 1-smooth((t-LEAF_FALL[1])/.25)
    else:
        fade = 1.
    if fade <= 0:
        return out
    s = him_state(t)
    px, py = s['hand']
    live = [k for k, p0 in enumerate(POPS) if p0 <= t]
    live = live[-3:]
    n = len(live)
    for j, k in enumerate(live):
        age = t-POPS[k]
        rank = n-1-j                         # 0 = newest
        # newest card: flies from the phone to the slot
        q = smooth(age/.32)
        x = mix(px-6, FEED[0], q)
        y = mix(py-18, FEED[1], q)
        # older cards scroll up and fade
        if rank > 0:
            nxt = POPS[live[j+1]]
            u = smooth((t-nxt)/.3)
            y = FEED[1] - 62*(rank-1) - 62*u
            x = FEED[0]
        sc = mix(.18, 1., 1-(1-clamp(age/.26))**3) if rank == 0 else 1.
        if rank == 0 and .2 < age < .5:
            sc *= 1+.05*math.sin(math.pi*(age-.2)/.3)
        a = fade*(1 if rank == 0 else max(0., 1-.75*(rank-1)-.75*smooth((t-POPS[live[j+1]])/.3)))
        if y < FEED[1]-70:
            a *= clamp((y-(FEED[1]-110))/40)
        tilt = -6*(1-q) if rank == 0 else 0
        out.append((CARD_KINDS[k % len(CARD_KINDS)], x, y, sc, a, tilt))
    return out


# ------------------------------------------------------------- the plant
# stems: (base angle deg, length, droop sign); leaves: (stem, s along stem, side, size)
STEMS = [(-92., 132., 1), (-50., 96., 1), (-122., 80., -1)]
LEAVES = [(0, .36, -1, 1.0), (0, .58, 1, 1.0), (0, .78, -1, .95), (0, 1.0, 0, 1.4),
          (1, .55, 1, .95), (1, 1.0, 0, 1.0), (2, .55, -1, .95), (2, 1.0, 0, 1.0)]
LAST = 3
DROP = {'m0': 5, 'm1': 6, 'm2': 1, 'm3': 4}       # one leaf falls in each montage segment
EARLY = [0, 2, 7]                                # fell between DAY 243 and DAY 365 (lie on the floor)
LANDS = {5: (460, 699), 6: (352, 825), 1: (450, 699), 4: (476, 825), 0: (330, 825), 2: (442, 699),
         7: (368, 825), 3: (356, 824)}


def stem_points(k, h, n=12):
    a0, L, sg = STEMS[k]
    a0 = math.radians(a0 + sg*18*(1-h))
    bend = math.radians(sg*95*(1-h)**1.2)
    L = L*mix(.9, 1., h)
    x, y = STEM
    pts = [(x, y)]
    for i in range(n):
        s = (i+.5)/n
        th = a0 + bend*s*s
        x += math.cos(th)*L/n
        y += math.sin(th)*L/n
        pts.append((x, y))
    return pts


def stem_at(k, s, h):
    pts = stem_points(k, h)
    f = s*(len(pts)-1)
    i = min(int(f), len(pts)-2)
    q = f-i
    (x0, y0), (x1, y1) = pts[i], pts[i+1]
    return (mix(x0, x1, q), mix(y0, y1, q)), math.degrees(math.atan2(y1-y0, x1-x0))


def leaf_pose(i, h):
    """Attached leaf: (x, y, angle, size) - base point at the stem, angle of the blade."""
    k, s, side, size = LEAVES[i]
    (x, y), th = stem_at(k, s, h)
    if side == 0:
        ang = th
    else:
        ang = th + side*55
    # leaves hang down as the plant dries
    down = 90 if math.cos(math.radians(ang)) >= 0 else 90
    target = 90 if math.cos(math.radians(ang)) >= 0 else 90
    ang = ang + ((target - ang + 180) % 360 - 180)*.55*(1-h)
    return (x, y, ang, size*mix(.8, 1., h))


def detach_time(i):
    for n, j in DROP.items():
        if j == i:
            return SEGMENTS[NAMES.index(n)][0] + M_LEAF[0]
    if i in EARLY:
        return 8.2 - 1e-3
    return LEAF_FALL[0] if i == LAST else None


def leaves(t):
    """All leaves at time t: list of (x, y, angle, size, health, state)."""
    h = health(t)
    out = []
    name = seg_name(t)
    for i in range(len(LEAVES)):
        td = detach_time(i)
        regrow = 0.
        if name == 'final' and t >= GROW[0]:
            regrow = smooth((t-GROW[0]-.12*i)/.45)
        if td is None or t < td:
            x, y, a, sz = leaf_pose(i, h)
            if i == LAST and name == 'final' and TREMBLE[0] <= t:
                a += 9*math.sin((t-TREMBLE[0])*26)*smooth((t-TREMBLE[0])/.5)
            if i == LAST and name == 'final' and TOUCH_HIT <= t < TOUCH_HIT+.8:
                a += 14*math.exp(-(t-TOUCH_HIT)*6)*math.sin((t-TOUCH_HIT)*24)
            out.append((x, y, a, sz, h, 'on'))
            continue
        # fallen leaf
        if i == LAST:
            ll = last_leaf(t)
            if ll:
                out.append((ll[0], ll[1], ll[2], 1.4*.85, .06, ll[3]))
        else:
            hd = health(td)
            x0, y0, a0, sz = leaf_pose(i, hd)
            ex, ey = LANDS[i]
            q = clamp((t-td)/(M_LEAF[1]-M_LEAF[0])) if i not in EARLY else 1.
            x = mix(x0, ex, smooth(q)) + 9*math.sin(q*math.pi*3)*(1-q)
            y = mix(y0, ey, q*q*.6+q*.4)
            ang = mix(a0, 4 + 8*(i % 3), q) + 50*math.sin(q*math.pi*2.4)*(1-q)
            out.append((x, y, ang, sz, min(hd, .3), 'air' if q < 1 else 'floor'))
        if regrow > 0:
            x, y, a, sz = leaf_pose(i, h)
            if i == LAST and TOUCH_HIT <= t < TOUCH_HIT+.8:
                a += 14*math.exp(-(t-TOUCH_HIT)*6)*math.sin((t-TOUCH_HIT)*24)
            out.append((x, y, a, sz*regrow, h, 'on'))
    return out


def last_leaf(t):
    """The final leaf after it lets go: (x, y, angle, where)."""
    if seg_name(t) != 'final' or t < LEAF_FALL[0]:
        return None
    x0, y0, a0, _ = leaf_pose(LAST, HEALTH['final'])
    s = him_state(min(t, LEAF_FALL[1]))
    sx, sy, sa = phone_pos(s)
    if t < LEAF_FALL[1]:
        q = (t-LEAF_FALL[0])/(LEAF_FALL[1]-LEAF_FALL[0])
        x = mix(x0, sx, smooth(q)) + 14*math.sin(q*math.pi*2)*(1-q)
        y = mix(y0, sy, q*q*.5+q*.5) - 8*math.sin(q*math.pi)
        ang = mix(a0, sa-90, q) + 40*math.sin(q*math.pi*2.5)*(1-q)
        return (x, y, ang, 'air')
    if t < LEAF_SLIDE[0]:
        x, y, a = phone_pos(him_state(t))
        return (x, y, a-90, 'phone')
    x0, y0, a = phone_pos(him_state(LEAF_SLIDE[0]))
    q = clamp((t-LEAF_SLIDE[0])/(LEAF_SLIDE[1]-LEAF_SLIDE[0]))
    ex, ey = LANDS[LAST]
    x = mix(x0, ex, smooth(q)) + 8*math.sin(q*math.pi*2)*(1-q)
    y = mix(y0, ey, q*q)
    ang = mix(a-90, 6, q) + 30*math.sin(q*math.pi*2)*(1-q)
    return (x, y, ang, 'floor' if q >= 1 else 'air')


def phone_pos(s):
    """Phone centre and tilt for a skeleton (held in the near hand, screen toward his face)."""
    hx, hy = s['hand']
    return (hx+2, hy-9, -24.)


def bird(t):
    """Small bird landing on the outside window ledge: (x, y, flap, landed) or None."""
    if seg_name(t) != 'final' or t < BIRD[0]:
        return None
    q = clamp((t-BIRD[0])/(BIRD[1]-BIRD[0]))
    x = mix(498, 458, smooth(q))
    y = mix(540, 598, smooth(q)) - 14*math.sin(math.pi*q)
    flap = math.sin((t-BIRD[0])*40) if q < 1 else 0.
    hop = 0.
    if q >= 1:
        u = t-BIRD[1]
        hop = 2.5*abs(math.sin(u*math.pi*1.6)) if (u % 1.6) < .6 else 0.
    return (x, y-hop, flap, q >= 1)
