"""Authored action timeline for "Tomorrow I'll Start" (20 s, 60 fps).

Every beat is trigger -> body/prop action -> visible consequence.  This file
is the single semantic cue source: picture, captions and sound read it.
"""
import math

from drawing import clamp, ease, mix
from poses import point, fast
from rig import (A, R, Walk, keys, sample_keys, skeleton, smooth, ANKLE, SOLE)
from world import guitar_points

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- props
G_REST = ((558.1, 789.4), 8.0)          # leaning in the corner
G_LAP = ((512.0, 716.0), -62.0)          # on the seated old man's lap
CANE_LEN = 120.0


def gtr(origin, angle):
    return guitar_points(origin, angle)

NECK_GRIP = gtr(*G_REST)(0, -120)       # (596.8, 670.6)
SIT = dict(hip=(282, 716), torso=-88, head=12, hand=A(320, 712), far=A(300, 716),
           foot=(306, ANKLE), farfoot=(294, ANKLE), facing=1, kb=-1, neck=0)
STAND_BED = dict(hip=(300, 684), torso=-84, foot=(305.4, ANKLE), farfoot=(294.6, ANKLE))
LIE = dict(hip=(228, 708), torso=-155, head=40, hand=R(44, -46), far=A(196, 716),
           foot=(300, 712), farfoot=(286, 710))

# ------------------------------------------------------------- walks
WALKS = [
    # scene 1: eager, brisk walk to the guitar
    Walk(0.92, 1.92, 300, 488, 4, hip_y=684, bob=2.6, lift=11),
    # attempt 1: phone in hand, back to bed
    Walk(3.66, 4.30, 440, 300, 3, hip_y=684, bob=2.2, lift=9),
    # attempt 2: two steps toward the guitar ...
    Walk(5.32, 5.62, 300, 362, 2, hip_y=684, bob=2.0, lift=9, ramp=.3),
    # ... and two steps backing away to the TV-facing bed
    Walk(5.84, 6.22, 362, 300, 2, hip_y=684, bob=1.4, lift=6, ramp=.3, facing=1,
         start=(367.4, 356.6)),
    # scene 4: old, heavy, cane-supported walk
    Walk(14.75, 16.35, 300, 440, 4, hip_y=694, bob=1.5, lift=5.5, ramp=.12),
]

KEYS = keys(
    # SCENE 1 — hook.  He already wants it: seated, looking at the guitar.
    (0.00, dict(SIT, head=16)),
    (0.30, dict(head=20)),
    (0.55, dict(hip=(286, 714), torso=-66, head=6, hand=A(322, 716), far=A(304, 718))),
    (0.92, dict(STAND_BED, head=4, hand=R(6, 104), far=R(-4, 104))),
    (1.05, dict(torso=-82, head=8)),
    (1.92, dict(torso=-82, head=8, hand=R(6, 104), far=R(-4, 104),
                foot=(493.4, ANKLE), farfoot=(482.6, ANKLE), hip=(488, 684))),
    (2.20, dict(torso=-80, head=16, hand=A(567, 668), far=R(-10, 100))),
    (2.27, dict()),                                   # buzz at 2.25: freeze
    (2.31, dict(hand=A(562, 667), head=20)),          # flinch back
    (2.49, dict(torso=-86, head=30, hand=A(500, 692))),  # hand drops to pocket
    (2.80, dict(torso=-88, head=36, hand=R(36, 42))),    # phone up to chest
    (2.999, dict()),
    # SCENE 2 / attempt 1 (cut).  Reach again; phone wins; back to bed, lie down.
    (3.00, dict(hip=(440, 684), torso=-82, head=10, hand=R(34, 48), far=R(-6, 102),
                foot=(452, ANKLE), farfoot=(430, ANKLE), facing=1)),
    (3.25, dict(torso=-78, head=14, hand=A(540, 640))),
    (3.30, dict()),                                   # buzz at 3.28
    (3.42, dict(torso=-86, head=26, hand=A(448, 690))),
    (3.56, dict(torso=-88, head=34, hand=R(36, 42))),
    (3.66, dict(facing=-1, torso=-84, head=30, foot=(434.6, ANKLE), farfoot=(445.4, ANKLE))),
    (4.30, dict(hip=(300, 684), foot=(294.6, ANKLE), farfoot=(305.4, ANKLE))),
    (4.36, dict(facing=1, torso=-90, head=28)),
    (4.55, dict(hip=(282, 716), torso=-96, head=28, foot=(306, ANKLE), farfoot=(294, ANKLE))),
    (4.86, dict(LIE)),
    (5.049, dict()),
    # attempt 2 (cut).  Stands, two steps, reaches; TV clicks on; backs off, sits.
    (5.05, dict(SIT)),
    (5.15, dict(hip=(286, 714), torso=-66, head=6, hand=A(322, 716), far=A(304, 718))),
    (5.32, dict(STAND_BED, head=6, hand=R(10, 100), far=R(-4, 104))),
    (5.42, dict(torso=-80, head=10, hand=R(40, 80))),
    (5.62, dict(hip=(362, 684), torso=-76, head=12, hand=R(92, 40),
                foot=(367.4, ANKLE), farfoot=(356.6, ANKLE))),
    (5.66, dict()),                                   # TV click at 5.62
    (5.74, dict(torso=-86, head=-22, hand=R(60, 70))),
    (5.84, dict(torso=-90, head=-24, hand=R(10, 100))),
    (6.22, dict(hip=(300, 684), foot=(305.4, ANKLE), farfoot=(294.6, ANKLE))),
    (6.42, dict(hip=(282, 716), torso=-100, head=-20, hand=A(316, 712), far=A(300, 716),
                foot=(306, ANKLE), farfoot=(294, ANKLE))),
    (6.599, dict(torso=-102, head=-22)),
    # attempt 3 (cut).  Lying: reaches from the bed, yawns, falls asleep.
    (6.60, dict(hip=(232, 710), torso=-158, head=34, hand=A(190, 700), far=A(170, 712),
                foot=(302, 712), farfoot=(288, 710), facing=1)),
    (6.66, dict()),
    (6.90, dict(head=20, hand=A(228, 616))),
    (6.96, dict()),
    (7.25, dict(torso=-150, head=58, hand=A(118, 560), far=A(126, 562))),
    (7.33, dict()),
    (7.58, dict(hip=(234, 712), torso=-162, head=16, hand=A(196, 704), far=A(168, 714))),
    # SCENE 3 — the phone comes back; he lies still while decades pass.
    (8.05, dict()),
    (8.30, dict(hand=A(230, 712))),
    (8.58, dict(hip=(230, 709), torso=-157, head=36, hand=R(46, -44))),
    (12.95, dict(hip=(232, 712), torso=-166, head=18, neck=9, hand=R(40, -32))),
    # SCENE 4 — the screen dies.  He sits up, takes the cane, walks.
    (13.25, dict()),
    (13.50, dict(hand=A(196, 698))),
    (14.00, dict(hip=(262, 714), torso=-118, head=10, hand=A(226, 720), far=A(200, 722),
                 foot=(318, 770), farfoot=(306, 772))),
    (14.30, dict(hip=(282, 716), torso=-76, head=18, hand=A(326, 708), far=A(306, 716),
                 foot=(306, ANKLE), farfoot=(294, ANKLE))),
    (14.40, dict()),
    (14.75, dict(hip=(300, 694), torso=-64, head=22, hand=R(-16, 104), far=R(-8, 100),
                 foot=(305.4, ANKLE), farfoot=(294.6, ANKLE))),
    (16.35, dict(hip=(440, 694), foot=(445.4, ANKLE), farfoot=(434.6, ANKLE))),
    (16.55, dict(torso=-66, head=24, hip=(440, 696))),
    (16.98, dict(torso=-62, head=34, neck=11)),       # stays still, lowers his head
    # SCENE 5 — the twist.
    (17.02, dict()),
    (17.12, dict(torso=-70, head=24, neck=8)),        # inhale
    (17.32, dict(torso=-56, head=36, neck=14)),       # blow
    (17.42, dict(torso=-60, head=30, neck=11)),
    (17.58, dict(hand=A(468, 704))),                  # lets the cane go
    (17.72, dict(torso=-58, head=22, hand=('g', (0, -120)))),
    (17.78, dict()),
    (18.22, dict(hip=(462, 740), torso=-80, head=26, neck=9, hand=('g', (0, -120)),
                 far=R(-8, 96), foot=(520, ANKLE), farfoot=(505, ANKLE))),
    (18.32, dict(hand=('g', (6, -26)), far=('g', (0, -112)))),
    (18.46, dict(hand=('g', (7, -30)))),
    (18.58, dict(hand=('g', (-8, -16)))),             # pluck at 18.53
    (18.85, dict(head=14)),
    (19.30, dict(torso=-84, head=-4, neck=6)),         # lifts his head to the light
    (20.00, dict(head=-2)),
)



def guitar_transform(t):
    """Rest in the corner; lifted by the near hand at 17.78; on the lap by 18.22."""
    if t < 17.78:
        return G_REST
    q = smooth((t-17.78)/.44)
    (o0, a0), (o1, a1) = G_REST, G_LAP
    # a slight lift arc so it clears the stool corner
    lift = 18*math.sin(math.pi*q)
    o = (mix(o0[0], o1[0], q), mix(o0[1], o1[1], q) - lift)
    return o, mix(a0, a1, q)


def resolve_guitar_specs(p, t):
    o, a = guitar_transform(t)
    tr = gtr(o, a)
    for k in ('hand', 'far'):
        v = p[k]
        def fix(spec):
            if spec[0] == 'g':
                return ('abs', tr(*spec[1]))
            return spec
        if isinstance(v[0], str):
            p[k] = fix(v)
        else:
            sa, sb, q = v
            p[k] = (fix(sa), fix(sb), q)
    return p


def walk_at(t):
    for w in WALKS:
        if w.t0 <= t <= w.t1:
            return w
    return None


def age(t):
    return smooth((t-8.6)/4.1)


def pose(t):
    p = sample_keys(t, KEYS)
    p = resolve_guitar_specs(p, t)
    w = walk_at(t)
    if w:
        ws = w.state(t)
        p['hip'] = ws['hip']; p['foot'] = ws['foot']; p['farfoot'] = ws['farfoot']
        p['fp'] = ws['fp']; p['ffp'] = ws['ffp']; p['facing'] = ws['facing']
        sw = ws['swing']
        amp = 16 if w is not WALKS[4] else 6
        for k, sgn in (('hand', 1), ('far', -1)):
            v = p[k]
            if w in (WALKS[1], WALKS[4]) and k == 'hand':
                continue     # the cane hand is driven by the cane, not by swing
            if isinstance(v[0], str) and v[0] == 'rel':
                x, y = v[1]
                p[k] = ('rel', (x + sgn*sw*amp, y - abs(sw)*3))
    # breathing / idle life
    if 7.58 < t < 8.30:      # asleep: slow breath
        b = math.sin((t-7.58)*4.2)
        p['hip'] = (p['hip'][0], p['hip'][1] + .8*b)
        p['torso'] += .8*b
    if 16.9 < t < 17.06:     # stillness has weight: a tiny settling breath
        p['hip'] = (p['hip'][0], p['hip'][1] + .6*math.sin((t-16.9)*20))
    if t >= 19.0:            # gentle playing: strumming hand and a little head bob
        u = t - 19.0
        p['head'] += 3*math.sin(u*5.2)
    return p


def hand_offset(t):
    """Small authored hand life: thumb flicks while scrolling; strumming."""
    if 8.58 < t < 13.0 or 4.86 < t < 5.05:
        rate = mix(2.6, 1.1, age(t))
        flick = max(0, math.sin((t-4.86)*rate*math.tau))**6
        return (0, -3.0*flick)
    if t >= 18.95:
        u = t-18.95
        return (0, 7*math.sin(u*math.tau*1.15)*smooth(u/.3))
    return (0, 0)


def cane(t, s):
    """Cane: (tip, handle) or None.  Leans on the bed, walks, then rests on the stool."""
    if t < 11.6:
        return None, 0.
    appear = smooth((t-11.6)/1.0)
    lean_bed = ((334, SOLE), (326, 706))
    if t < 14.30:
        return lean_bed, appear
    hand = s['hand']
    if t < 14.75:
        tip = (334, SOLE)
        return (tip, (hand[0], hand[1]-2)), 1
    if t < 17.58:
        w = WALKS[4]
        tipx = 334.0
        for who, a, b, start, land in w.steps:
            if t < a:
                break
            target = land + 22
            if t < b:
                q = smooth((t-a)/(b-a)*1.25)
                lift = 6*math.sin(math.pi*clamp((t-a)/(b-a)*1.25))
                return ((mix(tipx, target, q), SOLE-lift), (hand[0], hand[1]-2)), 1
            tipx = target
        return ((tipx, SOLE), (hand[0], hand[1]-2)), 1
    # released: it tips back and comes to rest against the stool seat
    tip = (CANE_TIP_FINAL, SOLE)
    q = smooth((t-17.58)/.26)
    top0 = HAND_AT_RELEASE
    ang0 = math.atan2(top0[1]-tip[1], top0[0]-tip[0])
    ang1 = math.atan2(746-SOLE, 452-CANE_TIP_FINAL)
    ang = mix(ang0, ang1, q)
    return (tip, (tip[0]+CANE_LEN*math.cos(ang), tip[1]+CANE_LEN*math.sin(ang))), 1

CANE_TIP_FINAL = WALKS[4].steps[-1][4] + 22
HAND_AT_RELEASE = (468, 702)
CANE_KNOCK = 17.84

PHONE_BUZZ = (2.25, 3.28)
TV_ON = 5.62
PHONE_DARK = 13.0
BLOW = 17.16
PLUCK = 18.53
STRUMS = (19.20, 19.64)


def phone(t, s):
    """Returns (mode, xy, angle, screen) with mode pocket/hand/bed/none."""
    if t < 2.49:
        return 'pocket', None, 0, 0
    if t < 3.00:
        return 'hand', s['hand'], -20, 1
    if t < 3.42:
        return 'pocket', None, 0, 0
    if t < 5.05:
        return 'hand', s['hand'], -20 if t < 4.5 else -60, 1
    if t < 6.60:
        return 'bed', (236, 718), 90, 0
    if t < 8.30:
        return 'bed', (230, 716), 90, 0
    if t < 13.50:
        on = 1 if t < PHONE_DARK else 0
        return 'hand', s['hand'], -60, on
    return 'bed', (205, 716), 90, 0


def state(t):
    p = pose(t)
    s = skeleton(p, t)
    dx, dy = hand_offset(t)
    if dx or dy:
        from poses import ik
        from actor import UPPER, FORE
        s['hand'] = (s['hand'][0]+dx, s['hand'][1]+dy)
        s['elbow'] = ik(s['shoulder'], s['hand'], UPPER, FORE, s['facing'])
    s['age'] = age(t)
    return s
