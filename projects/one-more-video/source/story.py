"""Authored action timeline for "One More Video" (20 s, 60 fps).

Every beat is trigger -> body/prop action -> visible consequence.  This file
is the single semantic cue source: picture, captions and sound read it.

Story: 3 a.m., lying in bed, phone held above his face, thumb flicking: one
more video.  His arms get tired and the phone drops on his face.  He lifts it
again.  Morning comes; at the office he nods off and his head hits the desk.
Night again: scrolling.  Then the nights and days cut faster and faster while
the calendar tears itself away, mugs pile up and his hair goes wild.  The
phone hits his face once more; he sits up, looks at it ... and at the thin
silver line under the blinds.  He gets up, puts the phone in the drawer,
shuts it (dark), pulls the blinds: the sky is full of stars, and the first
sunrise he has seen in a year begins.
"""
import math

from drawing import clamp, mix
from rig import A, R, Walk, keys, sample_keys, skeleton, smooth, ANKLE, SOLE

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- segments (cuts)
def _montage():
    out = []
    t, d, k = 7.0, .62, 0
    while t < 11.95:
        nd = d if t + d < 11.95 else 12.0 - t
        if 12.0 - (t + nd) < .16:
            nd = 12.0 - t
        out.append((round(t, 3), round(t + nd, 3), 'day' if k % 2 == 0 else 'night', k))
        t += nd; d = max(.2, d*.86); k += 1
    return out


SEGMENTS = [(0.0, 4.0, 'night', -2), (4.0, 6.2, 'day', -1), (6.2, 7.0, 'night', -1)] + _montage() + \
           [(12.0, 20.0, 'final', 99)]


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def escalation(t):
    """0 at the start of the montage, 1 at the consequence."""
    if t >= 12.0:
        return 1.
    return smooth((t-6.6)/5.4)


def mess(t):
    """Hair messiness: grows night after night, it stays (he is still him)."""
    return .15 + .85*escalation(t)


# ------------------------------------------------------------- bedroom poses
# Lying on his back, head on the pillow (left), the phone held above the face.
LIE = dict(hip=(328, 712), torso=-170, head=11, hand=A(206, 603), far=A(186, 605),
           foot=(452, 720), farfoot=(444, 724), facing=1, kb=-1, neck=0, hb=1, fb=1)
HOLD = (A(206, 603), A(186, 605))
SAG = (A(207, 613), A(187, 615))
SLACK = (A(262, 706), A(248, 708))
ON_FACE = (A(199, 635), A(179, 637))
FACE_TOP = (189, 637.5)               # phone resting on his face (top of the head circle)

# Office: seated at the desk, facing right.
SEAT = dict(hip=(300, 744), torso=-78, head=8, hand=A(398, 706), far=A(388, 708),
            foot=(372.4, ANKLE), farfoot=(361.6, ANKLE), facing=1, kb=-1, neck=0, hb=1, fb=1)
NOD = dict(SEAT, torso=-62, head=26, hand=A(404, 706), far=A(394, 708))
DESK = dict(SEAT, torso=-34, head=8, hand=A(432, 704), far=A(420, 705))      # head down on folded arms

# Twist positions
SIT = dict(hip=(404, 716), torso=-86, head=8, foot=(425.4, ANKLE), farfoot=(414.6, ANKLE), facing=1, kb=-1)
STAND = dict(hip=(420, 678), torso=-84, head=6, foot=(425.4, ANKLE), farfoot=(414.6, ANKLE))
KNOB = (537.0, 676.0)                 # drawer knob when closed (dresser front face x=540)
PULL = 26.0                           # how far the drawer slides out
CORD = (556.0, 598.0)                 # blind cord grip
CORD_PULL = 52.0

# ------------------------------------------------------------- night 0 (hook)
SWIPES = [.20, .55, .90, 2.40, 2.75, 3.10, 3.42, 6.33, 6.58, 6.83]
BONK1 = 1.55
PHONE_DROP1 = 1.42
REGRAB = (1.82, 2.14)        # hands reach the phone on the face, lift it back up
PHONE_ALARM = 3.62           # 7:00: the phone alarm rings in his hands
DESK_THUD = 5.74
NOD_SNAP = 4.97

# ------------------------------------------------------------- final act
BONK2 = 12.38
PHONE_DROP2 = 12.27
NOTICE = 13.30               # looks up at the silver line under the blinds
WALK = Walk(14.32, 14.98, 420, 480, 3, hip_y=678, bob=2.6, lift=10, ramp=.32)
WALKS = [WALK]
GRAB = 15.05                 # near hand on the knob
OPEN = (15.10, 15.30)        # drawer slides out
RELEASE = 15.52              # phone leaves the far hand
LANDS = 15.66                # phone lands in the drawer
CLOSE = (15.76, 15.94)       # drawer pushed shut: darkness
CORD_GRAB = 16.30
BLINDS = (16.42, 16.86)      # blinds rise
SHOOTING_STAR = 17.72
DAWN = (17.9, 20.0)


def drawer_open(t):
    if t < OPEN[0] or t >= CLOSE[1] + 1:
        return 0.
    if t < OPEN[1]:
        return smooth((t-OPEN[0])/(OPEN[1]-OPEN[0]))
    if t < CLOSE[0]:
        return 1.
    return 1 - smooth((t-CLOSE[0])/(CLOSE[1]-CLOSE[0]))


def blinds_up(t):
    return smooth((t-BLINDS[0])/(BLINDS[1]-BLINDS[0]))


def knob(t):
    return (KNOB[0] - PULL*drawer_open(t), KNOB[1])


def cord_grip(t):
    q = blinds_up(t)
    return (CORD[0], CORD[1] + CORD_PULL*q)


_HOOK = [
    (0.00, dict(LIE)),
    (1.05, dict(head=12)),
    (1.36, dict(hand=SAG[0], far=SAG[1], head=13)),          # arms tire, phone sinks
    (PHONE_DROP1, dict()),
    (1.60, dict(hand=SLACK[0], far=SLACK[1])),                # fingers let go, arms flop
    (1.63, dict(head=4)),                                     # flinch
    (1.68, dict(head=10)),
    (REGRAB[0], dict(hand=ON_FACE[0], far=ON_FACE[1])),
    (REGRAB[1], dict(hand=HOLD[0], far=HOLD[1], head=11)),    # ... and up again
    (3.50, dict()),
    (PHONE_ALARM + .08, dict(head=6)),                        # alarm: head lifts a little
    (3.85, dict(head=14, hand=A(207, 609), far=A(187, 611))), # ... and sinks back
]

_DAY1 = [
    (4.00, dict(SEAT, torso=-74, head=12)),
    (4.25, dict()),
    (4.86, dict(NOD)),                                        # slowly nods off
    (NOD_SNAP, dict(SEAT, torso=-82, head=0)),                # snaps awake
    (5.10, dict(SEAT, torso=-78, head=8)),
    (5.20, dict()),
    (5.66, dict(DESK, torso=-42, head=14)),                   # drops ...
    (DESK_THUD, dict(DESK)),                                  # ... thud
    (5.80, dict(DESK, torso=-36)),
    (6.20, dict(DESK)),
]

_FINAL = [
    (12.00, dict(LIE, hand=A(206, 617), far=A(186, 619), head=15)),
    (12.20, dict(hand=A(207, 622), far=A(187, 624))),
    (PHONE_DROP2, dict()),
    (12.44, dict(hand=SLACK[0], far=SLACK[1])),
    (12.47, dict(head=0)),
    (12.54, dict(head=6)),
    # sits half up rubbing his face; the phone is picked up off the pillow
    (12.80, dict(hip=(320, 712), torso=-138, head=12, hand=A(250, 598), far=A(214, 642))),   # rubs his face
    (12.95, dict(hand=A(254, 604))),
    (13.22, dict(hip=(318, 712), torso=-112, head=24, hand=A(346, 640), far=A(336, 644))),  # stares at the phone
    (NOTICE, dict()),
    (13.46, dict(torso=-108, head=-10)),                      # ... and up at the blinds
    (13.62, dict()),
    (13.86, dict(hip=(372, 714), torso=-104, head=-4, hand=A(394, 654), far=A(392, 700),
                 foot=(436, 744), farfoot=(426, 750))),
    (14.10, dict(SIT, torso=-84, head=-6, hand=R(34, 62), far=A(418, 714))),
    (14.30, dict(STAND, torso=-84, head=-4, hand=R(34, 62), far=R(-10, 104))),
    (14.32, dict()),
    (14.98, dict(hip=(480, 678), foot=(485.4, ANKLE), farfoot=(474.6, ANKLE), torso=-84, head=4)),
    (GRAB, dict(far=A(*KNOB), head=14)),
    (OPEN[1], dict(far=A(KNOB[0]-PULL, KNOB[1]), hand=A(512, 628), torso=-80, head=18)),
    (15.42, dict(hand=A(522, 636))),
    (RELEASE, dict()),
    (15.68, dict(hand=R(16, 98))),
    (CLOSE[0], dict(far=A(KNOB[0]-PULL, KNOB[1]))),
    (CLOSE[1], dict(far=A(*KNOB), torso=-82, head=10)),
    (16.10, dict(far=A(*KNOB), head=-6)),                     # a beat in the dark
    (CORD_GRAB, dict(hand=A(*CORD), far=R(-8, 102), torso=-86, head=-14)),
    (BLINDS[0], dict()),
    (BLINDS[1], dict(hand=A(CORD[0], CORD[1]+CORD_PULL), head=-20)),
    (17.10, dict(hand=A(553, 596), far=A(546, 598), torso=-74, head=-24)),   # hands on the sill, looking up
    (17.60, dict(head=-30)),
    (18.60, dict(torso=-75, head=-26)),
    (20.00, dict(torso=-76, head=-20)),
]

KEYS_HOOK = keys(*_HOOK)
KEYS_DAY1 = keys(*_DAY1)
KEYS_FINAL = keys(*_FINAL)


def _hand_offset(p, key, dx, dy):
    v = p[key]
    if isinstance(v[0], str):
        kind, (x, y) = v
        p[key] = (kind, (x+dx, y+dy))
    else:
        (ka, (xa, ya)), (kb, (xb, yb)), q = v
        p[key] = ((ka, (xa+dx, ya+dy)), (kb, (xb+dx, yb+dy)), q)


def swipe_lift(t):
    """Thumb flick: the near hand twitches up and back in 0.14 s."""
    for s in SWIPES + montage_swipes():
        if s <= t < s+.14:
            return math.sin(math.pi*(t-s)/.14)
    return 0.


def montage_swipes():
    out = []
    for a, b, kind, k in SEGMENTS:
        if kind == 'night' and k >= 0:
            out.append(round(a + min(.12, (b-a)*.35), 3))
            if b - a > .3:
                out.append(round(a + (b-a)*.68, 3))
    return out


def montage_pose(t, seg):
    a, b, kind, k = seg
    esc = escalation(t)
    u = t - a
    if kind == 'night':
        p = sample_keys(0, keys((0, dict(LIE))))
        hold_dy = 12*esc
        p['hand'] = A(206, 603 + hold_dy); p['far'] = A(186, 605 + hold_dy)
        p['head'] = 11 + 4*esc
        return p
    # day: alternate nodding at the screen and head down on the desk
    if k % 4 == 0:
        p = sample_keys(u, keys((0, dict(DESK, torso=-36)), (.25, dict(DESK)), (.6, dict(DESK, torso=-35))))
    elif k % 4 == 2:
        p = sample_keys(u, keys((0, dict(NOD)), (.30, dict(NOD, torso=-56, head=30))))
    else:
        p = sample_keys(u, keys((0, dict(DESK)),))
    p['torso'] += 4*esc*(1 if p['torso'] < -50 else .3)
    return p


def pose(t):
    a, b, kind, k = segment(t)
    if t < 4.0:
        p = sample_keys(t, KEYS_HOOK)
    elif t < 6.2:
        p = sample_keys(t, KEYS_DAY1)
    elif t < 7.0:
        p = sample_keys(t, keys((6.2, dict(LIE))))
    elif t < 12.0:
        p = montage_pose(t, (a, b, kind, k))
    else:
        p = sample_keys(t, KEYS_FINAL)
    w = WALK if WALK.t0 <= t <= WALK.t1 else None
    if w:
        ws = w.state(t)
        p['hip'] = ws['hip']; p['foot'] = ws['foot']; p['farfoot'] = ws['farfoot']
        p['fp'] = ws['fp']; p['ffp'] = ws['ffp']; p['facing'] = ws['facing']
        sw = ws['swing']
        v = p['far']
        if isinstance(v[0], str) and v[0] == 'rel':
            x, y = v[1]
            p['far'] = ('rel', (x - sw*16, y - abs(sw)*3))
    # thumb flicks while holding the phone above the face
    s = swipe_lift(t)
    if s and holding(t) == 'above':
        _hand_offset(p, 'hand', 1.5*s, -6*s)
    # contacts that must follow animated props exactly
    if GRAB <= t < CLOSE[1] + .14:
        p['far'] = A(*knob(t))
    if BLINDS[0] <= t < BLINDS[1] + .02:
        p['hand'] = A(*cord_grip(t))
    # breathing while asleep / still
    for lo, hi in ((5.80, 6.2), (16.0, 16.3), (17.2, 20.0)):
        if lo < t < hi:
            kk = math.sin((t-lo)*3.6)
            p['hip'] = (p['hip'][0], p['hip'][1] + .6*kk)
            p['torso'] += .5*kk
    if kind == 'day' and k >= 0 and t >= 7.0:
        kk = math.sin((t-a)*4)
        p['torso'] += .6*kk
    return p


def state(t):
    p = pose(t)
    s = skeleton(p, t)
    s['mess'] = mess(t)
    return s


# ------------------------------------------------------------- the phone
def holding(t):
    """Where the phone is: 'above' (held over his face), 'face' (lying on it),
    'falling', 'view' (held up, screen to him), 'drawer', or None (day scenes)."""
    kind = segment(t)[2]
    if kind == 'day':
        return None
    if t < PHONE_DROP1:
        return 'above'
    if t < BONK1:
        return 'falling'
    if t < REGRAB[0]:
        return 'face'
    if t < 12.0:
        return 'above' if t >= REGRAB[0] else 'face'
    if t < PHONE_DROP2:
        return 'above'
    if t < BONK2:
        return 'falling'
    if t < 12.80:
        return 'face'
    if t < RELEASE:
        return 'view'
    if t < LANDS:
        return 'dropping'
    return 'drawer'


def phone(t, s):
    """(x, y, angle_deg, screen_on 0..1, mode).  Angle 0: lying flat, screen down."""
    h = holding(t)
    if h is None:
        return None
    if h == 'above':
        x = (s['hand'][0] + s['farhand'][0])/2
        y = (s['hand'][1] + s['farhand'][1])/2 - 6
        return (x, y, 0., 1., h)
    if h == 'falling':
        t0, t1 = (PHONE_DROP1, BONK1) if t < 6 else (PHONE_DROP2, BONK2)
        y0 = 609 if t < 6 else 616
        q = clamp((t-t0)/(t1-t0))
        return (mix(197, FACE_TOP[0], q), mix(y0, FACE_TOP[1], q*q), 4*q, 1., h)
    if h == 'face':
        # bounce on impact, then rests; picked off the face at 12.80 in the final act
        b = BONK1 if t < 6 else BONK2
        u = t - b
        hop = 5*abs(math.sin(u*22))*math.exp(-u*14) if u > 0 else 0
        x, y = FACE_TOP
        if t >= 12.6:
            q = smooth((t-12.6)/.2)
            return (mix(x, s['farhand'][0], q), mix(y-hop, s['farhand'][1]-8, q), mix(4, 150, q), 1., h)
        return (x, y-hop, 4., 1., h)
    if h == 'view':
        # held up in front of him, screen toward his face
        hx, hy = s['farhand'] if t < 13.10 else ((s['hand'][0]+s['farhand'][0])/2, (s['hand'][1]+s['farhand'][1])/2)
        if t >= 13.86:
            hx, hy = s['hand']
        return (hx+4, hy-6, 150., 1., h)
    if h == 'dropping':
        q = clamp((t-RELEASE)/(LANDS-RELEASE))
        sx, sy = 526, 630
        return (sx, mix(sy, 664, q*q), mix(150, 95, q), 1., h)
    # in the drawer: visible only while it is open; the light dies as it closes
    return (522 - (PULL - PULL*drawer_open(t)), 664, -88., drawer_open(t), h)


def screen_colour(t):
    """Each swipe is a new video: a new screen colour (index)."""
    sw = SWIPES + montage_swipes()
    n = sum(1 for s in sw if t >= s + .05)
    if PHONE_ALARM <= t < 4.0:
        return 'alarm'
    if 12.80 <= t:
        return 'autoplay'
    return n


# ------------------------------------------------------------- clocks / calendar
def bed_clock(t):
    if t < 2.40:
        return '2:58'
    if t < 2.75:
        return '3:12'
    if t < 3.10:
        return '3:47'
    if t < 3.42:
        return '4:26'
    if t < PHONE_ALARM:
        return '5:58'
    if t < 6.2:
        return '7:00'
    if t < 7.0:
        return '2:51'
    if t < 12.0:
        return ['3:04', '3:33', '4:02', '4:41', '5:10'][segment(t)[3] % 5]
    return '4:47'


MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']


def calendar_index(t):
    """Number of torn pages so far (each page = one day; the montage tears in bursts)."""
    n = 0
    for a, b, kind, k in SEGMENTS:
        if t < a:
            break
        if a in (4.0, 6.2):
            n += 1
        elif kind in ('night', 'day') and k >= 0:
            n += 14 + 2*k
    return n


def calendar_page(t):
    n = calendar_index(t)
    day = 12 + n
    m = 0
    lens = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    while day > lens[m % 12]:
        day -= lens[m % 12]; m += 1
    return MONTHS[m % 12], day, 2027 + m//12


def tears(t):
    """Pages flying off the calendar: list of (age, k) for the pages torn at the latest cut."""
    out = []
    for a, b, kind, k in SEGMENTS:
        if a > t or a == 0:
            continue
        if a in (4.0, 6.2):
            n = 1
        elif kind in ('night', 'day') and k >= 0:
            n = 3
        else:
            continue
        for j in range(n):
            age = t - a - j*.035
            if 0 <= age < .7:
                out.append((age, j + int(a*10)))
    return out


def tear_times():
    return [a for a, b, kind, k in SEGMENTS if a in (4.0, 6.2) or (kind in ('night', 'day') and k >= 0)]


def mug_count(t):
    if t < 4.0:
        return 0
    if t < 7.0:
        return 1
    if t < 12.0:
        return 1 + sum(1 for a, b, kind, k in SEGMENTS if kind == 'day' and k >= 0 and a <= t)
    return 0


def blanket_lift(t):
    if t < 12.62:
        return 0.
    return smooth((t-12.62)/.5)


def in_bed(t):
    return segment(t)[2] != 'day' and blanket_lift(t) < .55
