"""Authored action timeline for "Saving It for Someday" (20 s, 60 fps).

One bedroom, one actor.  He stands facing RIGHT at a dresser; on it sits a
cardboard box labelled SOMEDAY (lid hinged at the back/right edge).  A window
above the dresser shows the season, a year card hangs on the wall behind him.
Every beat is trigger -> body/prop action -> visible consequence.  This file is
the single semantic cue source: picture, captions and sound all read it.

Story: he holds a bright flowered shirt up against his chest, admires it ...
shakes his head ("too nice for today") and puts it in the SOMEDAY box.  The
years flip: a plane ticket, a love letter, a camera, a bottle of champagne all
go into the box; his hair greys, his back bends, the lid no longer closes.  As
an old man he pushes the lid open, digs out the shirt: faded, a moth flies out
of it, and the plane ticket drops to the floor, stamped EXPIRED.  He sags.
Then the sun breaks through the window.  He straightens up, swings the old
shirt on, tugs the collar (the colours come back in the sun) and dances.
"Someday / is not a day."
"""
import math

from drawing import clamp, mix
from rig import A, R, keys, sample_keys, skeleton, smooth, ANKLE, SOLE

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- segments (year cuts)
SEGMENTS = [(0.00, 3.20, 'c1'), (3.20, 4.45, 'm0'), (4.45, 5.70, 'm1'), (5.70, 6.95, 'm2'),
            (6.95, 8.20, 'm3'), (8.20, 20.0, 'final')]
CUTS = [s[0] for s in SEGMENTS[1:]]
NAMES = [s[2] for s in SEGMENTS]
YEAR = {'c1': 2026, 'm0': 2029, 'm1': 2035, 'm2': 2044, 'm3': 2056, 'final': 2068}
AGE = {'c1': 0., 'm0': .14, 'm1': .32, 'm2': .52, 'm3': .74, 'final': 1.}
SEASON = {'c1': 'autumn', 'm0': 'winter', 'm1': 'spring', 'm2': 'summer', 'm3': 'autumn', 'final': 'winter'}
ITEM = {'c1': 'shirt', 'm0': 'ticket', 'm1': 'letter', 'm2': 'camera', 'm3': 'bottle'}
ORDER = ['shirt', 'ticket', 'letter', 'camera', 'bottle']
# how far the lid stays open after he closes it (the box is overfilling)
PROP = {'c1': 0., 'm0': 4., 'm1': 9., 'm2': 16., 'm3': 24., 'final': 30.}


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def seg_name(t):
    return segment(t)[2]


# ------------------------------------------------------------- set geometry (world units, SOLE = 827)
DRESSER = (352.0, 462.0, 700.0)    # x0, x1, top y
BOX = (366.0, 430.0, 650.0, 700.0) # x0, x1, rim y, bottom y
HINGE = (430.0, 650.0)             # lid hinge (back edge of the box)
LID = 64.0
OPEN = 92.0                        # lid open angle (deg) while he fills the box
TICKET_FLOOR = (352.0, 830.0)      # where the expired ticket lands

# ------------------------------------------------------------- key times
SHAKE = (0.78, 1.10)               # c1: head shake "not today"
C1_INSERT = (1.20, 1.76)           # lowers the shirt into the box (it folds)
C1_RELEASE = 1.84
C1_LID = (2.10, 2.40)              # pushes the lid shut
C1_PATS = [2.62, 2.92]
# montage (relative to the segment start)
M_HOLD, M_SHAKE, M_INSERT, M_RELEASE, M_LID, M_PAT = .00, (.18, .36), (.38, .66), .68, (.86, 1.04), 1.16
# final act
LID_REACH = 8.80                   # hand on the propped lid
LID_PUSH = (8.84, 9.12)            # pushes it open (hand contact) ...
LID_FALL_END = 9.30                # ... it falls back against the wall
DIG = (9.44, 9.96)                 # both hands rummage in the box
PULL = (9.96, 10.42)                # pulls the shirt out, holds it up (faded, holes)
MOTH = 10.36                        # a moth flies out of the shirt
TICKET_DROP = (10.50, 10.94)        # the plane ticket slips out and lands on the floor
LOOK_DOWN = (10.84, 11.30)
SAG = (11.62, 12.12)               # shoulders sink, the shirt droops: sigh
SUN = (12.24, 12.90)               # the sun breaks through the window
LOOK_UP = (12.30, 12.76)
STRAIGHTEN = (12.80, 13.25)
SWING_UP = (13.25, 13.52)          # shirt up over his head ...
SWING_ON = (13.52, 13.94)          # ... and down onto his shoulders
WORN = 13.74
TUG = (13.98, 14.40)               # tugs the collar straight
COLOUR = (13.80, 15.40)            # the shirt's colours come back in the sun
BEATS = [14.62, 15.17, 15.72, 16.27]   # dance: snaps / points
TADA = (16.86, 17.32)


def age(t):
    return AGE[seg_name(t)]


def lid_edge(phi):
    a = math.radians(phi)
    return (HINGE[0] - LID*math.cos(a), HINGE[1] - LID*math.sin(a))


def lid_mid(phi):
    a = math.radians(phi)
    return (HINGE[0] - LID*.5*math.cos(a), HINGE[1] - LID*.5*math.sin(a))


# ------------------------------------------------------------- poses
def base(name):
    g = AGE[name]
    return dict(hip=(300, 684+5*g), torso=-88+8*g, head=4+8*g, neck=7*g,
                hand=R(6, 100), far=R(-5, 100), foot=(308, ANKLE), farfoot=(284, ANKLE),
                facing=1, kb=1, hb=1, fb=1)


SHIRT_N, SHIRT_F = R(62, -6), R(42, -2)     # both hands at the shirt's shoulders (held up)
IN_N, IN_F = A(404, 668), A(382, 670)           # hands inside the box
PAT_UP = (398, 630)


def pat_point(phi):
    """Hand contact on the lid's upper/near face (middle of the lid)."""
    x, y = lid_mid(phi)
    a = math.radians(phi)
    return (x - 6*math.sin(a), y - 6*math.cos(a))


def c1_keys():
    b = base('c1')
    a = b['hand']
    return [
        (0.00, dict(b, hand=SHIRT_N, far=SHIRT_F, torso=-86, head=2)),
        (0.36, dict(hand=R(64, -12), far=R(44, -8), head=-6)),        # lifts it a little, admires it
        (0.70, dict()),
        (SHAKE[1]+.04, dict(head=6)),
        (C1_INSERT[0], dict(torso=-84)),
        (C1_INSERT[1], dict(hand=IN_N, far=IN_F, torso=-72, head=14)),    # into the box
        (C1_RELEASE, dict()),
        (C1_LID[0], dict(hand=A(*pat_point(OPEN)), far=R(-5, 100), torso=-74, head=8)),
        (C1_LID[1], dict(hand=A(*pat_point(0)), torso=-74)),             # lid shut (hand follows it)
        (C1_PATS[0]-.12, dict(hand=A(*PAT_UP))),
        (C1_PATS[0], dict(hand=A(*pat_point(0)))),
        (C1_PATS[1]-.14, dict(hand=A(*PAT_UP))),
        (C1_PATS[1], dict(hand=A(*pat_point(0)))),
        (3.20, dict(hand=A(392, 628), torso=-80, head=6)),
    ]


ITEM_HOLD = R(40, 8)          # item held up in the near hand
ITEM_UP = R(44, 0)


def m_keys(name):
    a = SEGMENTS[NAMES.index(name)][0]
    b = base(name)
    prop = PROP[name]
    return [
        (a, dict(b, hand=ITEM_HOLD, head=b['head']-6)),
        (a+.16, dict(hand=ITEM_UP, head=b['head']-10)),                 # holds it up, admires it
        (a+M_SHAKE[1]+.02, dict(head=b['head'])),
        (a+M_INSERT[1], dict(hand=IN_N, torso=-72, head=b['head']+8)),  # into the box
        (a+M_RELEASE, dict()),
        (a+M_LID[0], dict(hand=A(*pat_point(OPEN)), torso=-74)),
        (a+M_LID[1], dict(hand=A(*pat_point(prop)), torso=-74)),        # pushes the lid down
        (a+M_PAT-.07, dict(hand=A(pat_point(prop)[0], pat_point(prop)[1]-8))),
        (a+M_PAT, dict(hand=A(*pat_point(prop)))),
    ]


_KEYS = {'c1': keys(*c1_keys())}
for _n in ('m0', 'm1', 'm2', 'm3'):
    _KEYS[_n] = keys(*m_keys(_n))

OLD = base('final')
TALL = dict(torso=-86, neck=2.0, head=0)
FINAL = [
    (8.20, dict(OLD)),
    (8.48, dict()),
    (LID_REACH, dict(hand=A(*lid_edge(PROP['final'])), torso=-80)),
    (LID_PUSH[0], dict()),
    # LID_PUSH: hand follows the lid edge (set in him_pose)
    (LID_PUSH[1], dict(hand=A(*lid_edge(80)), torso=-74)),
    (LID_PUSH[1]+.20, dict(hand=R(20, 80), torso=-78)),
    (DIG[0], dict(hand=IN_N, far=IN_F, torso=-72, head=16)),
    (DIG[1], dict()),
    (PULL[1], dict(hand=SHIRT_N, far=SHIRT_F, torso=-82, head=4)),         # holds the old shirt up
    (LOOK_DOWN[0], dict()),
    (LOOK_DOWN[1], dict(head=26)),                                          # looks at the ticket
    (SAG[0], dict()),
    (SAG[1], dict(hand=R(46, 46), far=R(28, 52), torso=-76, head=30, neck=9)),   # sags, shirt droops
    (LOOK_UP[0], dict()),
    (LOOK_UP[1], dict(head=-12, torso=-80)),                                # looks up at the sun
    (STRAIGHTEN[1], dict(TALL, hand=R(62, -14), far=R(42, -10), head=-6)),        # straightens up, shirt up
    (SWING_UP[1], dict(hand=R(16, -92), far=R(-2, -95), head=-8, torso=-88)),      # shirt over his head
    (SWING_UP[1]+.14, dict(hand=R(34, -40), far=R(20, -38), head=0)),                # shirt comes down over his head
    (SWING_UP[1]+.28, dict(hand=R(42, -6), far=R(30, -2))),
    (SWING_ON[1], dict(hand=R(22, 24), far=R(16, 26), head=-2)),                  # onto his shoulders
    (TUG[0], dict(head=4)),                          # collar
    (TUG[0]+.22, dict(hand=R(23, 34), far=R(17, 36), head=8)),                      # tug down
    (TUG[1], dict(hand=R(22, 26), far=R(16, 28), head=-2)),
]
for k, t0 in enumerate(BEATS):
    if k % 2 == 1:
        FINAL.append((t0, dict(hand=R(36, -80), hip=(307, 689), head=-10, torso=-84)))   # points up, hip out
    else:
        FINAL.append((t0, dict(hand=R(42, 30), hip=(293, 689), head=6, torso=-92)))     # points down, hip back
    if k == 1:
        FINAL[-1][1]['far'] = R(-8, 96)                                                  # far hand on his hip
    FINAL.append((t0+.20, dict()))
FINAL += [
    (TADA[0], dict(hand=R(30, 40), far=R(-2, 115), hip=(300, 688), torso=-88, head=0)),
    (TADA[0]+.03, dict(fb=-1)),
    (TADA[1], dict(hand=R(68, -58), far=R(-58, -60), torso=-90, head=-12, hip=(300, 686))),   # ta-da
    (20.0, dict()),
]
_FKEYS = keys(*FINAL)


def lid_angle(t):
    """Lid opening angle (deg): 0 = shut."""
    name = seg_name(t)
    a = SEGMENTS[NAMES.index(name)][0]
    if name == 'c1':
        if t < C1_LID[0]:
            return OPEN
        return mix(OPEN, 0, smooth((t-C1_LID[0])/(C1_LID[1]-C1_LID[0])))
    if name != 'final':
        u = t-a
        if u < M_LID[0]:
            return OPEN
        return mix(OPEN, PROP[name], smooth((u-M_LID[0])/(M_LID[1]-M_LID[0])))
    if t < LID_PUSH[0]:
        return PROP['final']
    if t < LID_PUSH[1]:
        return mix(PROP['final'], 80, smooth((t-LID_PUSH[0])/(LID_PUSH[1]-LID_PUSH[0])))
    # falls back against the wall, small bounce
    q = clamp((t-LID_PUSH[1])/(LID_FALL_END-LID_PUSH[1]))
    ang = mix(80, 112, q*q)
    if t > LID_FALL_END:
        ang = 112 - 4*math.exp(-(t-LID_FALL_END)*12)*math.sin((t-LID_FALL_END)*40)
    return ang


def him_pose(t):
    name = seg_name(t)
    a = SEGMENTS[NAMES.index(name)][0]
    if name != 'final':
        p = sample_keys(t, _KEYS[name])
    else:
        p = sample_keys(t, _FKEYS)
    # the hand stays on the lid edge while it pushes the lid
    if name == 'c1' and C1_LID[0] <= t < C1_LID[1]:
        p['hand'] = A(*_lid_contact(lid_angle(t)))
    elif name not in ('c1', 'final') and M_LID[0] <= t-a < M_LID[1]:
        p['hand'] = A(*_lid_contact(lid_angle(t)))
    elif name == 'final' and LID_PUSH[0] <= t < LID_PUSH[1]:
        p['hand'] = A(*lid_edge(lid_angle(t)))
    # head shake: "not today"
    if name == 'c1':
        w = SHAKE
    elif name != 'final':
        w = (a+M_SHAKE[0], a+M_SHAKE[1])
    else:
        w = None
    if w and w[0] <= t < w[1]:
        u = (t-w[0])/(w[1]-w[0])
        p['head'] += 9*math.sin(u*2*math.pi*2)*math.sin(math.pi*u)
    # rummaging
    if name == 'final' and DIG[0]+.06 <= t < DIG[1]:
        u = t-DIG[0]
        env = math.sin(math.pi*clamp((t-DIG[0])/(DIG[1]-DIG[0])))
        for k, ph in (('hand', 0), ('far', 1.9)):
            _offset(p, k, 4*env*math.sin(u*17+ph), -3*env*abs(math.sin(u*13+ph)))
    # old man: a slight tremble in the hands while holding the old shirt
    if name == 'final' and PULL[1] <= t < STRAIGHTEN[0]:
        for k, ph in (('hand', 0), ('far', 1.3)):
            _offset(p, k, .6*math.sin(t*31+ph), .5*math.sin(t*27+ph))
    # sigh: chest rises then falls
    if name == 'final' and SAG[0] <= t < SAG[1]+.3:
        u = (t-SAG[0])/(SAG[1]+.3-SAG[0])
        p['torso'] -= 4*math.sin(math.pi*min(1, u*2))*(1 if u < .5 else 0)
    # dance: head bobs on the off-beats, hip bounces
    if name == 'final' and BEATS[0]-.2 <= t < TADA[0]:
        p['head'] += 3*math.sin((t-BEATS[0])*2*math.pi/.55*2)
        hx, hy = p['hip']
        p['hip'] = (hx, hy - 2.2*abs(math.sin((t-BEATS[0])*math.pi/.55)))
    # proud sway at the end
    if name == 'final' and t >= TADA[1]:
        u = t-TADA[1]
        env = smooth(u/.6)
        hx, hy = p['hip']
        p['hip'] = (hx + 4*env*math.sin(u*2*math.pi*.55), hy)
        p['head'] += 2.5*env*math.sin(u*2*math.pi*.55+.8)
        for k, sg in (('hand', 1), ('far', -1)):
            _offset(p, k, 0, 3*env*math.sin(u*2*math.pi*.55+sg))
    # breathing (slower and deeper when old)
    p['fb'] = 1 if p['fb'] >= 0 else -1
    g = age(t)
    p['torso'] += (.45+.3*g)*math.sin(t*(3.0-.8*g))
    return p


def _lid_contact(phi):
    """Hand point on the lid while closing it: the free edge, moving toward the middle as it shuts."""
    return pat_point(phi)


def _offset(p, key, dx, dy):
    v = p[key]
    if isinstance(v[0], str):
        kind, (x, y) = v
        p[key] = (kind, (x+dx, y+dy))
    else:
        (ka, (xa, ya)), (kb, (xb, yb)), q = v
        p[key] = ((ka, (xa+dx, ya+dy)), (kb, (xb+dx, yb+dy)), q)


def him_state(t):
    s = skeleton(him_pose(t), t)
    s['age'] = age(t)
    s['worn'] = worn(t)
    s['fade'] = shirt_fade(t)
    return s


# ------------------------------------------------------------- props
def worn(t):
    """0 = shirt not worn, 1 = on his shoulders."""
    if seg_name(t) != 'final':
        return 0.
    return smooth((t-WORN+.06)/.12)


def shirt_fade(t):
    """0 = bright new shirt, 1 = faded old shirt; the sun brings the colour back."""
    if seg_name(t) != 'final':
        return 0.
    return mix(1., .25, smooth((t-COLOUR[0])/(COLOUR[1]-COLOUR[0])))


def held_item(t):
    """(kind, where) of the item in his hands, or None.  where: 'shirt' (two hands), 'near'."""
    name = seg_name(t)
    a = SEGMENTS[NAMES.index(name)][0]
    if name == 'c1':
        return ('shirt', 'two') if t < C1_RELEASE else None
    if name != 'final':
        return (ITEM[name], 'near') if t-a < M_RELEASE else None
    if PULL[0] <= t < WORN:
        return ('shirt', 'two')
    return None


def fold(t):
    """How folded the shirt is while it goes into the box (0 flat, 1 folded)."""
    if seg_name(t) == 'c1':
        return smooth((t-C1_INSERT[0]-.1)/(C1_INSERT[1]-C1_INSERT[0]-.1))
    if seg_name(t) == 'final' and t < PULL[1]:
        return 1-smooth((t-PULL[0])/(PULL[1]-PULL[0]))
    return 0.


def box_items(t):
    """Items lying in the box at time t."""
    name = seg_name(t)
    i = NAMES.index(name)
    a = SEGMENTS[i][0]
    out = [ITEM[n] for n in NAMES[:i] if n in ITEM]
    if name == 'c1' and t >= C1_RELEASE:
        out.append('shirt')
    elif name in ITEM and name != 'c1' and t-a >= M_RELEASE:
        out.append(ITEM[name])
    if name == 'final':
        if t >= PULL[0]:
            out.remove('shirt')
        if t >= TICKET_DROP[0]:
            pass        # the ticket was caught in the shirt: it is no longer in the box
        if t >= PULL[0] and 'ticket' in out:
            out.remove('ticket')
    return out


def ticket_state(t):
    """The expired plane ticket in the final act: (x, y, angle, where) or None."""
    if seg_name(t) != 'final' or t < PULL[0]:
        return None
    if t < TICKET_DROP[0]:
        return ('shirt', None)       # tucked in the shirt fold (hidden)
    q = clamp((t-TICKET_DROP[0])/(TICKET_DROP[1]-TICKET_DROP[0]))
    s0 = skeleton(him_pose(TICKET_DROP[0]), TICKET_DROP[0])
    sx, sy = (s0['hand'][0]+s0['farhand'][0])/2, s0['hand'][1]+60
    x = mix(sx, TICKET_FLOOR[0], smooth(q)) + 10*math.sin(q*math.pi*2.2)*(1-q)
    y = mix(sy, TICKET_FLOOR[1], q*q)
    ang = 28*math.sin(q*math.pi*2.5)*(1-q) - 4*q
    return (x, y, ang, 'floor' if q >= 1 else 'air')


def moth(t):
    """Moth flying out of the shirt: (x, y, flap) or None."""
    if seg_name(t) != 'final' or not MOTH <= t < MOTH+1.5:
        return None
    u = t-MOTH
    x = 350 + 80*u + 12*math.sin(u*9)
    y = 630 - 170*u + 8*math.sin(u*13)
    return (x, y, math.sin(u*2*math.pi*13))


def sun(t):
    if seg_name(t) != 'final':
        return 0.
    return smooth((t-SUN[0])/(SUN[1]-SUN[0]))
