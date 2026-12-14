"""Authored action timeline for "Five More Minutes" (20 s, 60 fps).

Every beat is trigger -> body/prop action -> visible consequence.  This file
is the single semantic cue source: picture, captions and sound read it.

Story: the alarm rings, he slaps snooze.  Again.  Again.  He jolts awake at
8:52 and runs to the window as his train pulls away.  Next day he does not
even try.  Then every snooze is a jump in time: the clock shows years, his hair
turns white, the city grows.  The clock dies; an old man shuffles to the
window and watches the last train leave.  The alarm rings again -- 7:00, he is
young -- and this time he is up on the first ring, in time for the train.
"""
import math

from drawing import clamp, mix
from rig import A, R, Walk, keys, sample_keys, skeleton, smooth, ANKLE, SOLE
import world as W

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- contact points
SLAP = (96.0, 688.5)                 # palm resting on the snooze bar
LIE = dict(hip=(328, 712), torso=-170, head=11, hand=A(298, 712), far=A(286, 716),
           foot=(452, 720), farfoot=(444, 724), facing=1, kb=-1, neck=0, hb=1, fb=1)
LEAN = dict(hip=(306, 708), torso=-163, head=6)
PROP = dict(hip=(330, 712), torso=-148, head=-14, hand=A(262, 716), far=A(250, 718))
SIT = dict(hip=(404, 716), torso=-86, head=8, hand=A(426, 716), far=A(392, 718),
           foot=(425.4, ANKLE), farfoot=(414.6, ANKLE), facing=1, kb=-1)
STAND = dict(hip=(420, 684), torso=-82, head=6, hand=R(8, 104), far=R(-4, 104),
             foot=(425.4, ANKLE), farfoot=(414.6, ANKLE))

# ------------------------------------------------------------- the alarm
# (ring start, slap contact) pairs.  A slap silences the ring on contact.
RINGS = [(0.00, .38), (1.55, 1.85), (2.40, 2.62), (3.15, 3.30),
         (6.04, 6.25), (6.47, 6.62), (6.84, 6.97)]
MONTAGE_SLAPS = W.MONTAGE_SLAPS
FULL_REACH = 5                        # first montage slaps are full reaches; later ones are taps
for k, s in enumerate(MONTAGE_SLAPS):
    lead = (min(.30, s-8.0) if k == 0 else .30) if k < FULL_REACH else min(.14, (s - MONTAGE_SLAPS[k-1])*.7)
    RINGS.append((round(s-lead, 3), s))
RINGS.append((12.40, None))           # last, weak ring: it dies before he reaches it
FINAL_RING = (17.05, 17.28)
RINGS.append(FINAL_RING)
CLOCK_DIES = 12.62
LATE_D1 = 3.62                        # display jumps to 8:52
LATE_D2 = 7.12                        # display jumps to 9:14


def years_for(k, n):
    return 2027 + round(34*(k/(n-1))**1.35)


def clock_display(t):
    """(text, colour, lit, dead) shown on the clock face."""
    amber = '#ffb347'
    red = '#ff5a4a'
    cyan = '#8ff0ff'
    if t >= FINAL_RING[0]:
        return '7:00', '#ffd36a', 1, 0
    if t >= CLOCK_DIES:
        q = clamp((t-CLOCK_DIES)/.35)
        flick = 1 if (q < .9 and math.sin((t-CLOCK_DIES)*70) > -.2) else 0
        return '2061', amber, (1-q)*flick*.9, smooth(q)
    if t >= MONTAGE_SLAPS[0]:
        k = max(i for i, s in enumerate(MONTAGE_SLAPS) if t >= s)
        return str(years_for(k, len(MONTAGE_SLAPS))), amber, 1, 0
    if t >= 8.0:
        return '7:00', cyan, 1, 0
    if t >= LATE_D2:
        blink = 1 if (t-LATE_D2) % .5 < .32 else .35
        return '9:14', red, blink, 0
    if t >= 6.0:
        return '7:00' if t < 6.47 else ('7:05' if t < 6.84 else '7:10'), cyan, 1, 0
    if t >= LATE_D1:
        blink = 1 if (t-LATE_D1) % .5 < .32 else .35
        return '8:52', red, blink, 0
    for start, label in ((3.15, '7:15'), (2.40, '7:10'), (1.55, '7:05')):
        if t >= start:
            return label, cyan, 1, 0
    return '7:00', cyan, 1, 0


def ring_amount(t):
    """0..1 ringing amplitude and the shake phase."""
    for start, stop in RINGS:
        end = stop if stop is not None else 12.58
        if start <= t < end:
            a = smooth((t-start)/.04)
            if stop is None:     # dying ring: weak and slowing
                a *= .55*(1-smooth((t-start)/(end-start)))
            elif start >= 8.0 and start < 12.4:
                a *= .8
            return a, t-start
    return 0., 0.


# ------------------------------------------------------------- walks
WALKS = [
    # day 1: he jumps up and hurries to the window (too late)
    Walk(4.36, 4.92, 420, 500, 3, hip_y=684, bob=2.8, lift=11, ramp=.32),
    # old age: two slow shuffles to the window
    Walk(15.15, 16.05, 420, 488, 3, hip_y=694, bob=1.2, lift=4.5, ramp=.35),
    # twist: brisk, light steps to the window in the morning sun
    Walk(17.92, 18.44, 420, 496, 3, hip_y=684, bob=2.6, lift=11, ramp=.32),
]


def slap_keys(contact, windup=.13, hold=.07, back=.28, body=LEAN, rest=None, extra=None):
    """Reach over the head to the snooze bar: wind up, contact, hold, return."""
    rest = rest or LIE
    out = [
        (contact-windup, dict(body, hand=A(156, 636), head=body.get('head', 6)+4)),
        (contact, dict(body, hand=A(*SLAP))),
        (contact+hold, dict(hand=A(*SLAP))),
        (contact+hold+back, dict(rest)),
    ]
    if extra:
        out[-1][1].update(extra)
    return out


def tap_keys(contacts):
    """Late montage: the hand stays on the clock, tapping faster and faster."""
    out = []
    for i, c in enumerate(contacts):
        gap = contacts[i+1]-c if i+1 < len(contacts) else .2
        out.append((c, dict(LEAN, hand=A(*SLAP))))
        out.append((c + min(.05, gap*.3), dict(hand=A(*SLAP))))
        out.append((c + gap*.6, dict(hand=A(SLAP[0]+6, SLAP[1]-12))))
    return out


_K = [
    # ---------------- DAY 1.  Close on the clock: it rings; a hand slaps snooze.
    (0.00, dict(LIE)),
    (0.12, dict(head=15)),
    *slap_keys(.38, windup=.14, back=.34),
    (0.98, dict(head=14, hand=A(296, 714))),      # snuggles back in
    (1.55, dict()),
    (1.62, dict(head=16)),
    *slap_keys(1.85, windup=.14),
    (2.40, dict()),
    *slap_keys(2.62, windup=.12, back=.30),
    (3.15, dict()),
    *slap_keys(3.30, windup=.10, hold=.10, back=.20),   # lazier each time
    (LATE_D1, dict(LIE)),
    (3.78, dict(head=-4)),                               # lifts his head: 8:52?!
    (3.86, dict(head=-8)),
    # jolt: sits up, swings out, stands
    (4.04, dict(hip=(356, 714), torso=-104, head=4, hand=A(368, 716), far=A(356, 718),
                foot=(434, 742), farfoot=(424, 748))),
    (4.20, dict(SIT, torso=-80, head=6)),
    (4.34, dict(STAND, torso=-76, head=4, hand=R(20, 96), far=R(-8, 100))),
    (4.36, dict()),
    (4.92, dict(hip=(500, 684), foot=(505.4, ANKLE), farfoot=(494.6, ANKLE), torso=-78, head=0,
                hand=R(20, 96), far=R(-8, 100))),
    (4.98, dict(torso=-76, head=-12, hand=R(96, -44), far=R(-4, 100))),   # reaches after the train   # palms on the glass
    (5.30, dict(torso=-78, head=-8, hand=R(92, -36))),
    (5.62, dict(hip=(500, 690), torso=-74, head=24, neck=5, hand=R(6, 104), far=R(-4, 104))),  # slumps
    (5.99, dict(hip=(500, 691), torso=-72, head=28, neck=6)),
    # ---------------- DAY 2 (cut).  Snooze, snooze, snooze ... he looks, and lies back down.
    (6.00, dict(LIE)),
    *slap_keys(6.25, windup=.12, back=.17),
    *slap_keys(6.62, windup=.11, back=.17),
    *slap_keys(6.97, windup=.10, hold=.10, back=.12),
    (7.20, dict(LIE)),
    (7.34, dict(PROP)),                                   # props up: 9:14, train leaving
    (7.52, dict(PROP, head=-18)),
    (7.78, dict(LIE, head=18)),                           # flops back, face into the pillow
    (7.999, dict(LIE, head=17)),
    # ---------------- YEARS.  Every snooze jumps time.
    (8.00, dict(LIE)),
]
for k, s in enumerate(MONTAGE_SLAPS[:FULL_REACH]):
    nxt = MONTAGE_SLAPS[k+1]
    back = min(.30, (nxt - s)*.45)
    ks = slap_keys(s, windup=min(.14, (s - (MONTAGE_SLAPS[k-1] if k else 8.0))*.3), back=back)
    _K += ks if k < FULL_REACH-1 else ks[:-1]        # the last full reach stays on the clock
_K += tap_keys(MONTAGE_SLAPS[FULL_REACH:])
_K += [
    (12.66, dict(LEAN, hand=A(*SLAP))),                   # the ring has already stopped
    (12.98, dict(hand=A(*SLAP))),
    (13.40, dict(LIE, neck=4, head=12)),                  # the hand slides back
    # ---------------- OLD.  Sits up slowly, stands, shuffles to the window.
    (13.62, dict(LIE, neck=4, head=6)),
    (14.00, dict(hip=(338, 712), torso=-140, head=8, neck=6, hand=A(266, 716), far=A(252, 718))),
    (14.34, dict(hip=(372, 714), torso=-104, head=14, neck=8, hand=A(384, 716), far=A(370, 718),
                 foot=(436, 744), farfoot=(426, 750))),
    (14.62, dict(SIT, torso=-70, head=18, neck=9, hand=A(452, 724), far=A(444, 726))),   # hands on knees
    (14.80, dict(hip=(410, 708), torso=-58, head=24, neck=10, hand=A(456, 726), far=A(448, 728))),
    (15.12, dict(STAND, hip=(420, 694), torso=-68, head=20, neck=9, hand=R(-6, 104), far=R(-8, 102))),
    (15.15, dict()),
    (16.05, dict(hip=(488, 694), foot=(493.4, ANKLE), farfoot=(482.6, ANKLE))),
    (16.12, dict()),
    (16.46, dict(torso=-72, head=4, neck=7, hand=R(70, 2))),   # a weak reach toward the last train    # an old palm on the glass
    (16.80, dict(torso=-71, head=14, neck=9, hand=R(-6, 104))),
    (17.049, dict(torso=-71, head=18, neck=10)),
    # ---------------- TWIST (cut).  7:00 again.  Up on the first ring.
    (17.05, dict(LIE, neck=0)),
    (17.10, dict(head=4)),
    *slap_keys(FINAL_RING[1], windup=.12, hold=.05, back=.12, rest=dict(LIE, head=0)),
    (17.58, dict(hip=(352, 714), torso=-102, head=-2, hand=A(366, 716), far=A(354, 718),
                 foot=(434, 742), farfoot=(424, 748))),
    (17.74, dict(SIT, torso=-82, head=-4)),
    (17.90, dict(STAND, torso=-80, head=-2, hand=R(18, 98), far=R(-8, 100))),
    (17.92, dict()),
    (18.44, dict(hip=(496, 684), foot=(501.4, ANKLE), farfoot=(490.6, ANKLE), torso=-82)),
    (18.50, dict(torso=-84, head=-6, hand=R(10, 104), far=R(-4, 104))),
    (18.68, dict(torso=-88, head=-12, hand=R(92, 6), far=R(-84, 8))),          # arms open wide ...
    (18.92, dict(torso=-94, head=-22, hand=R(40, -104), far=R(-36, -104))),    # ... big stretch into the sun
    (19.10, dict(torso=-95, head=-24)),
    (19.24, dict(torso=-90, head=-14, hand=R(70, -84), far=R(-86, 6))),        # far arm lowers out to the side
    (19.40, dict(torso=-84, head=-8, hand=R(80, -70), far=R(-4, 104))),        # waves at the train
    (20.00, dict(torso=-84, head=-6)),
]
KEYS = keys(*sorted(_K, key=lambda k: k[0]))


def walk_at(t):
    for w in WALKS:
        if w.t0 <= t <= w.t1:
            return w
    return None


def age(t):
    if t >= 17.05:
        return 0.
    return smooth((t-8.25)/4.0)


def pose(t):
    p = sample_keys(t, KEYS)
    w = walk_at(t)
    if w:
        ws = w.state(t)
        p['hip'] = ws['hip']; p['foot'] = ws['foot']; p['farfoot'] = ws['farfoot']
        p['fp'] = ws['fp']; p['ffp'] = ws['ffp']; p['facing'] = ws['facing']
        sw = ws['swing']
        amp = 18 if w is not WALKS[1] else 5
        for k, sgn in (('hand', 1), ('far', -1)):
            v = p[k]
            if isinstance(v[0], str) and v[0] == 'rel':
                x, y = v[1]
                p[k] = ('rel', (x + sgn*sw*amp, y - abs(sw)*3))
    # sleeping breath
    for a, b in ((.98, 1.55), (7.80, 8.0), (13.0, 13.6), (5.62, 6.0)):
        if a < t < b:
            k = math.sin((t-a)*4.0)
            p['hip'] = (p['hip'][0], p['hip'][1] + .7*k)
            p['torso'] += .7*k
    if t >= 19.40:     # waving at the train
        u = t-19.40
        p['hand'] = ('rel', (80 + 10*math.sin(u*11)*smooth(u/.15), -70 + 3*math.cos(u*11)))
    return p


def state(t):
    p = pose(t)
    s = skeleton(p, t)
    s['age'] = age(t)
    return s


def blanket_lift(t):
    """0 = covering a lying sleeper, 1 = thrown back.  None when he is not in bed."""
    if t < 3.86:
        return 0.
    if t < 6.0:
        return smooth((t-3.86)/.24)
    if t < 13.62:
        return 0.
    if t < 17.05:
        return smooth((t-13.62)/.6)
    if t < 17.36:
        return 0.
    return smooth((t-17.36)/.22)


def in_bed(t):
    """True while his body is under (or in) the blanket: draw the blanket in front."""
    return blanket_lift(t) < .55


# sound sync points
JOLT = 3.86
GLASS_TOUCH = (4.98, 16.46)
STRETCH = 18.92
