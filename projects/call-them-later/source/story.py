"""Authored action timeline for "Call Them Later" (20 s, 60 fps).

Split screen.  TOP: Mom's kitchen (she sits left of her table, facing right).
BOTTOM: his desk (he sits right of his desk, facing left, laptop open).
Every beat is trigger -> body/prop action -> visible consequence.  This file is
the single semantic cue source: picture, captions and sound all read it.

Story: Mom calls.  His phone buzzes on its stand: MOM.  He glances and taps
the red button: later.  Upstairs she lowers the phone and looks at it.  Next
month he declines without looking; then he lets it ring out.  The months cut
faster, she gets older (silver hair, a cane by the table), the calls get rarer
... then she just holds the phone in her lap, puts it down, looks at the snow.
Then: nothing.  His phone stays dark.  Her kitchen is dark, the chair empty.
He looks at the silent phone, closes the laptop, picks the phone up and calls
HER.  Her phone lights up on the empty table: SON.  It rings ... the hall light
comes on, and she walks in with her cane, picks it up and answers.  Warm light.
"""
import math

from drawing import clamp, mix
from rig import A, R, H, Walk, keys, sample_keys, skeleton, smooth, ANKLE, SOLE

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- segments (synchronised cuts in both panels)
SEGMENTS = [
    (0.00, 2.60, 'c1'), (2.60, 4.60, 'c2'), (4.60, 6.60, 'c3'),
    (6.60, 7.30, 'm0'), (7.30, 7.95, 'm1'), (7.95, 8.55, 'm2'),
    (8.55, 9.15, 'm3'), (9.15, 9.90, 'm4'), (9.90, 10.60, 'm5'),
    (10.60, 20.0, 'final'),
]
CUTS = [s[0] for s in SEGMENTS[1:]]
MONTHS = {'c1': ('MAR', 2027), 'c2': ('APR', 2027), 'c3': ('JUN', 2027), 'm0': ('SEP', 2027),
          'm1': ('DEC', 2027), 'm2': ('APR', 2028), 'm3': ('AUG', 2028), 'm4': ('NOV', 2028),
          'm5': ('FEB', 2029), 'final': ('FEB', 2029)}
SEASON = {'c1': 'spring', 'c2': 'spring', 'c3': 'summer', 'm0': 'autumn', 'm1': 'winter',
          'm2': 'spring', 'm3': 'summer', 'm4': 'autumn', 'm5': 'winter', 'final': 'winter'}
AGE = {'c1': 0., 'c2': .06, 'c3': .14, 'm0': .28, 'm1': .40, 'm2': .55, 'm3': .68, 'm4': .80,
       'm5': .90, 'final': 1.}
# his room: 'eve' (desk lamp + laptop), 'day', 'night' (laptop only)
HIS_LIGHT = {'c1': 'eve', 'c2': 'day', 'c3': 'night', 'm0': 'eve', 'm1': 'night', 'm2': 'day',
             'm3': 'night', 'm4': 'eve', 'm5': 'night', 'final': 'night'}


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def seg_name(t):
    return segment(t)[2]


def age(t):
    return AGE[seg_name(t)]


def grind(t):
    """0..1: how worn-out and buried in work he is (slump, mugs, hair)."""
    return {'c1': 0., 'c2': .1, 'c3': .25, 'm0': .4, 'm1': .5, 'm2': .6, 'm3': .7, 'm4': .8,
            'm5': .9, 'final': 1.}[seg_name(t)]


# ------------------------------------------------------------- props (world units, SOLE = 827)
# Bottom panel (his desk): desk x 170-425, top y 712.  Laptop hinge at (312, 707).
PHONE_H = (400.0, 681.0)        # his phone, centre, on its stand (screen to camera)
RED_H = (393.0, 697.0)          # decline button on his phone
GREEN_H = (407.0, 697.0)
GRIP_H = (400.0, 694.0)         # where his hand takes the phone
HINGE = (312.0, 707.0)
LID = 72.0
TYPE_NEAR, TYPE_FAR = (352.0, 705.0), (338.0, 706.0)
# Top panel (her kitchen): table x 334-474, top y 712.
PHONE_M = (404.0, 681.0)
GRIP_M = (404.0, 694.0)
DOOR = (600.0, 690.0)

# ------------------------------------------------------------- calls (his phone buzzing: MOM)
TAP1 = 0.98
CALLS = [            # (ring start, ring end, outcome)
    (0.00, TAP1, 'declined'),
    (3.10, 3.55, 'declined'),
    (4.62, 5.90, 'missed'),
    (6.62, 6.95, 'declined'),
    (7.32, 7.90, 'missed'),
    (7.97, 8.50, 'missed'),
]
GLANCE3 = (4.92, 5.34)            # call 3: he glances at it ... and looks away
# final act
LOOK = 11.15                      # looks at the silent phone
LID_GRAB, LID_CLOSE = 12.00, (12.12, 12.42)
PICK_H = 12.70                    # takes his phone off the stand
DIAL = 13.40                      # taps the green button: calling MOM
EAR_H = 13.92                     # phone at his ear
RINGS = [14.10, 15.10, 16.10]     # her phone rings (his ringback) - 0.55 s each
RING_LEN = .55
LIGHT_ON = 14.42                  # the hall light comes on in her doorway
WALK = Walk(14.66, 16.30, 662, 490, 5, hip_y=692, bob=1.2, lift=5, ramp=.14, facing=-1)
GRAB_M = 16.56                    # her hand on the phone
ANSWER = 16.66                    # she answers: ringing stops, warm light
EAR_M = 17.14
RELIEF = 16.80                    # he hears her: head up


def vib(t, t0, t1, period=.62, on=.42):
    """Vibration envelope of a buzzing phone (pulses)."""
    if not t0 <= t < t1:
        return 0.
    u = (t-t0) % period
    return 1. if u < on else 0.


def his_ringing(t):
    for a, b, _ in CALLS:
        if a <= t < b:
            return vib(t, a, b) * (1 if (t-a) % .62 < .42 else 0)
    return 0.


def his_screen(t):
    """What his phone shows: ring / declined / missed / off / contact / calling / talk."""
    if t >= DIAL:
        return 'talk' if t >= ANSWER else 'calling'
    if t >= PICK_H + .25:
        return 'contact'
    for a, b, out in CALLS:
        if a <= t < b:
            return 'ring'
        if b <= t < b + (.30 if out == 'declined' else .55):
            return out
    return 'off'


def missed_count(t):
    return sum(1 for a, b, out in CALLS if out == 'missed' and t >= b)


def her_ringing(t):
    for r in RINGS:
        if r <= t < min(r + RING_LEN, ANSWER):
            return 1.
    return 0.


def her_screen(t):
    name = seg_name(t)
    if name == 'final':
        if t < RINGS[0] - .05:
            return 'off'
        return 'ring' if t < ANSWER else 'talk'
    if name == 'm3':
        return 'contact'
    if name in ('m4', 'm5'):
        return 'off' if t > 9.62 else 'contact'
    # after each of her calls: "Busy" on the screen while she looks at it
    for a, b, out in CALLS:
        if b <= t < b + 1.6 and segment(a) == segment(t):
            return 'busy' if out == 'declined' else 'noanswer'
    return 'calling'


# ------------------------------------------------------------- HIM (bottom panel, faces left)
HIM = dict(hip=(460, 744), torso=-70, head=14, hand=A(*TYPE_NEAR), far=A(*TYPE_FAR),
           foot=(392, ANKLE), farfoot=(403, ANKLE), facing=-1, kb=-1, hb=1, fb=1, neck=0)
LOOKDOWN = 32


def lid_angle(t):
    """Laptop lid angle from the base: 100 deg open (tilted back), 0 closed."""
    if t < LID_CLOSE[0]:
        return 100.
    return mix(100, 0, smooth((t-LID_CLOSE[0])/(LID_CLOSE[1]-LID_CLOSE[0])))


def lid_top(t):
    a = math.radians(lid_angle(t))
    # the lid rotates about the hinge; 0 deg = lying on the base (pointing right, toward him)
    return (HINGE[0] + LID*math.cos(a), HINGE[1] - LID*math.sin(a))


def lid_grip(t):
    a = math.radians(lid_angle(t))
    return (HINGE[0] + (LID-4)*math.cos(a), HINGE[1] - (LID-4)*math.sin(a))


_HIM_KEYS = {
    'c1': [
        (0.00, dict(HIM)),
        (0.34, dict()),
        (0.50, dict(head=LOOKDOWN)),                       # glances down at the buzzing phone
        (0.70, dict()),
        (0.92, dict(hand=A(*RED_H), torso=-68)),           # ... reaches: tap red
        (1.02, dict()),
        (1.32, dict(hand=A(*TYPE_NEAR), torso=-70, head=20)),
        (1.55, dict(head=14)),                             # back to work
    ],
    'c2': [   # daytime video meeting: upright, talking to the screen
        (2.60, dict(HIM, torso=-76, head=4, hand=A(354, 705), far=A(343, 706))),
        (3.30, dict()),
        (3.47, dict(hand=A(*RED_H), torso=-73)),           # taps red without looking
        (3.57, dict()),
        (3.86, dict(hand=A(354, 705), torso=-76)),
    ],
    'c3': [   # late night, slumped, typing; it rings out
        (4.60, dict(HIM, torso=-64, head=20)),
        (GLANCE3[0], dict()),
        (GLANCE3[0]+.14, dict(head=LOOKDOWN)),              # sees it ...
        (GLANCE3[1]-.16, dict()),
        (GLANCE3[1], dict(head=20)),                       # ... and looks away
    ],
    'm0': [
        (6.60, dict(HIM, torso=-66, head=18)),
        (6.80, dict()),
        (6.93, dict(hand=A(*RED_H))),
        (6.99, dict()),
        (7.16, dict(hand=A(*TYPE_NEAR))),
    ],
}


def _typing_base(name):
    g = grind(SEGMENTS[[s[2] for s in SEGMENTS].index(name)][0])
    return dict(HIM, torso=-70+8*g, head=14+8*g)


def him_keys(name):
    if name in _HIM_KEYS:
        return _HIM_KEYS[name]
    a = SEGMENTS[[s[2] for s in SEGMENTS].index(name)][0]
    return [(a, _typing_base(name))]


FINAL_H = [
    (10.60, dict(HIM, torso=-62, head=22)),
    (11.00, dict()),                                       # stops typing
    (LOOK, dict(hand=A(356, 706), far=A(340, 707))),
    (LOOK+.30, dict(head=LOOKDOWN+2, torso=-64)),          # stares at the silent phone
    (11.62, dict()),
    (LID_GRAB, dict(hand=A(*lid_grip(0)), torso=-58, head=18)),   # turns to the laptop ... and closes it
    (LID_CLOSE[0], dict()),
    (LID_CLOSE[1], dict(hand=A(*lid_grip(99)), far=A(372, 709), torso=-62, head=24)),
    (12.48, dict()),
    (PICK_H, dict(hand=A(*GRIP_H), torso=-66, head=LOOKDOWN)),
    (12.80, dict()),
    (13.12, dict(hand=A(362, 650), torso=-78, head=16)),   # phone up in front of his face: MOM
    (13.30, dict()),
    (DIAL, dict()),                                        # thumb on green (offset below)
    (13.52, dict()),
    (EAR_H, dict(hand=H(6, 22), torso=-78, head=6)),       # to his ear
    (14.30, dict()),
    (15.40, dict(torso=-72, head=18)),                     # it rings ... and rings; his head sinks
    (16.60, dict(torso=-70, head=24)),
    (RELIEF, dict()),
    (RELIEF+.24, dict(torso=-82, head=-6)),                # she answers: head up
    (17.30, dict(torso=-84, head=-2)),
    (20.00, dict(torso=-86, head=-4)),
]


def him_pose(t):
    name = seg_name(t)
    if name == 'final':
        p = sample_keys(t, keys(*FINAL_H))
    else:
        p = sample_keys(t, keys(*him_keys(name)))
    g = grind(t)
    # typing: both hands peck at the keys (small, alternating), only while on the keyboard
    if typing(t):
        k = 2*math.pi*5.5*t
        for key, ph in (('hand', 0), ('far', math.pi)):
            v = p[key]
            if isinstance(v[0], str) and v[0] == 'abs':
                x, y = v[1]
                if y > 700:
                    p[key] = ('abs', (x + .6*math.sin(k+ph), y - 2.4*max(0, math.sin(k+ph))**2))
    # talking in the meeting (head bob)
    if name == 'c2' and t < 3.30:
        p['head'] += 3*math.sin((t-2.6)*9)
    # thumb press on the green button
    if DIAL - .08 <= t < DIAL + .12:
        q = math.sin(math.pi*(t-DIAL+.08)/.2)
        _offset(p, 'hand', -2*q, 2*q)
    # laughing / nodding on the phone
    if t > 17.2:
        u = t-17.2
        p['head'] += 3*math.sin(u*6.5)*math.exp(-u*.4)
        p['torso'] += 1.2*math.sin(u*6.5+1)*math.exp(-u*.5)
    # the far hand follows the lid while closing it (contact)
    if LID_GRAB <= t < LID_CLOSE[1] + .06:
        p['hand'] = A(*lid_grip(t))
    # breathing while still
    p['torso'] += .5*math.sin(t*3.1)
    return p


def typing(t):
    name = seg_name(t)
    if name == 'c1':
        return t < .40 or 1.40 <= t
    if name == 'c2':
        return False
    if name == 'c3':
        return not (GLANCE3[0] < t < GLANCE3[1] + .1)
    if name == 'm0':
        return t < 6.80 or t > 7.18
    if name == 'final':
        return t < 11.0
    return True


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
    s['mess'] = .15 + .6*grind(t)
    return s


def his_phone(t, s):
    """(x, y, angle, mode). Modes: stand / hand / ear."""
    buzz = his_ringing(t)
    jx = 1.6*math.sin(t*2*math.pi*31)*buzz
    if t < PICK_H:
        return (PHONE_H[0]+jx, PHONE_H[1], -6., 'stand')
    hx, hy = s['hand']
    if t < 13.52:
        q = smooth((t-PICK_H)/.42)
        return (hx, hy - 13, mix(-6, 0, q), 'hand')
    q = smooth((t-13.52)/(EAR_H-13.52))
    return (hx + mix(0, 2, q), hy - 13 - 4*q, mix(0, 14, q), 'ear' if q > .5 else 'hand')


# ------------------------------------------------------------- MOM (top panel, sits facing right)
MOM = dict(hip=(300, 744), torso=-84, head=6, hand=H(9, 22), far=A(366, 708),
           foot=(372.4, ANKLE), farfoot=(361.6, ANKLE), facing=1, kb=-1, hb=1, fb=1, neck=0)
EAR = H(9, 22)
LOOKAT = R(40, 22)        # phone held in front of her chest, she looks at it
LAP = R(30, 60)
SET = A(*GRIP_M)          # hand at the phone on the stand

_MOM_KEYS = {
    'c1': [
        (0.00, dict(MOM)),
        (0.60, dict(head=4)),
        (TAP1+.06, dict()),                                 # the line goes dead
        (1.30, dict(head=12)),
        (1.86, dict(hand=LOOKAT, head=24)),                 # lowers the phone, looks at it: Busy
        (2.06, dict()),
        (2.40, dict(hand=SET, torso=-74, head=18)),         # puts it back on its stand
        (2.60, dict(hand=A(398, 708), torso=-80, head=14)),
    ],
    'c2': [
        (2.60, dict(MOM, hand=LOOKAT, head=24)),            # dials ...
        (2.84, dict()),
        (3.08, dict(hand=EAR, head=4)),                     # ... and listens
        (3.55+.06, dict()),
        (3.78, dict(head=12)),
        (4.12, dict(hand=LOOKAT, head=24)),
        (4.24, dict()),
        (4.54, dict(hand=SET, torso=-74, head=18)),
    ],
    'c3': [
        (4.60, dict(MOM, head=4)),
        (5.90, dict()),                                     # it rang out
        (6.04, dict(head=14)),
        (6.44, dict(hand=LAP, head=28)),                    # phone down to her lap
    ],
    'm0': [(6.60, dict(MOM, head=4)), (6.95+.06, dict()), (7.12, dict(head=14))],
    'm1': [(7.30, dict(MOM, head=4)), (7.90, dict()), (7.95, dict(head=12))],
    'm2': [(7.95, dict(MOM, head=6)), (8.40, dict()), (8.55, dict(head=12))],
    'm3': [(8.55, dict(MOM, hand=LAP, head=28)), (9.15, dict(head=30))],
    'm4': [
        (9.15, dict(MOM, hand=LAP, head=28)),
        (9.25, dict()),
        (9.60, dict(hand=SET, torso=-74, head=20)),         # puts the phone down without calling
        (9.70, dict()),
        (9.90, dict(hand=LAP, far=R(24, 62), torso=-82, head=-8)),
    ],
    'm5': [(9.90, dict(MOM, hand=LAP, far=R(24, 62), head=-12)), (10.6, dict(head=-14))],
}

_W0 = WALK.init
STAND_M = dict(hip=(662, 692), torso=-76, head=8, neck=9, hand=R(6, 98), far=A(0, 0),
               foot=(_W0['near'], ANKLE), farfoot=(_W0['far'], ANKLE), facing=-1, kb=-1, hb=1, fb=1)
_WF = WALK.final
FINAL_M = [
    (LIGHT_ON, dict(STAND_M)),
    (WALK.t0, dict()),
    (WALK.t1, dict(hip=(490, 692), foot=(_WF['near'], ANKLE), farfoot=(_WF['far'], ANKLE), torso=-76, head=12)),
    (GRAB_M, dict(hand=A(*GRIP_M), torso=-62, head=22)),    # leans over the table, takes the phone
    (ANSWER, dict()),
    (EAR_M, dict(hand=H(9, 22), torso=-74, head=6)),        # at her ear
    (17.40, dict(torso=-78, head=-2)),                      # straightens: it's him
    (20.00, dict(torso=-79, head=0)),
]


def mom_present(t):
    name = seg_name(t)
    return name != 'final' or t >= LIGHT_ON


def mom_pose(t):
    name = seg_name(t)
    a = age(t)
    if name == 'final':
        p = sample_keys(t, keys(*FINAL_M))
        w = WALK if WALK.t0 <= t <= WALK.t1 else None
        if w:
            ws = w.state(t)
            p['hip'] = ws['hip']; p['foot'] = ws['foot']; p['farfoot'] = ws['farfoot']
            p['fp'] = ws['fp']; p['ffp'] = ws['ffp']; p['facing'] = ws['facing']
            sw = ws['swing']
            x, y = p['hand'][1] if isinstance(p['hand'][0], str) and p['hand'][0] == 'rel' else (None, None)
            if x is not None:
                p['hand'] = ('rel', (x + sw*7, y - abs(sw)*2))
        p['far'] = A(*cane_handle(t, p))
        if t > 17.4:
            p['head'] += 2.5*math.sin((t-17.4)*4.2)       # little nods: "yes, yes"
        p['torso'] += .4*math.sin(t*2.7)
        return p
    p = sample_keys(t, keys(*_MOM_KEYS[name]))
    # ageing: rounder back, head forward, she sits lower
    p['torso'] += 7*a
    p['neck'] = 9*a
    # dialing: thumb taps while the phone is in front of her
    if name == 'c2' and 2.62 < t < 2.84:
        u = (t-2.62) % .07
        _offset(p, 'hand', 0, -1.5*math.sin(math.pi*u/.07))
    if name == 'm3':       # thumb hovers over the call button, does not press
        _offset(p, 'hand', 0, -1.6*math.sin((t-8.55)*7))
    p['torso'] += .4*math.sin(t*2.7)
    return p


def mom_state(t):
    s = skeleton(mom_pose(t), t)
    s['age'] = age(t)
    return s


CANE_L = 128.0


def cane_tip(t):
    """Cane tip x on the floor (final act).  Planted; moves during each step."""
    x = WALK.x0 - 40
    if t < WALK.t0:
        return x, 0.
    for who, a, b, start, land in WALK.steps:
        target = land - 36
        if t < a:
            break
        if t < b:
            q = clamp((t-a)/((b-a)*.7))
            return mix(x, target, smooth(q)), 5*math.sin(math.pi*q)
        x = target
    return x, 0.


def cane_handle(t, p=None):
    x, lift = cane_tip(t)
    return (x + 8, SOLE - lift - CANE_L)


def cane_leaning(t):
    """In the earlier scenes the cane (once she needs it) leans on the table edge."""
    return seg_name(t) != 'final' and age(t) >= .5


def her_phone(t, s):
    """(x, y, angle, mode): stand / hand / ear / lap."""
    name = seg_name(t)
    buzz = her_ringing(t)
    jx = 1.6*math.sin(t*2*math.pi*29)*buzz
    on_stand = False
    if name == 'final':
        on_stand = t < GRAB_M
    elif name == 'c1':
        on_stand = t >= 2.40
    elif name == 'c2':
        on_stand = t >= 4.54
    elif name == 'm4':
        on_stand = t >= 9.60
    elif name == 'm5':
        on_stand = True
    if on_stand:
        return (PHONE_M[0]+jx, PHONE_M[1], -4., 'stand')
    hx, hy = s['hand']
    hd = s['head']
    near_ear = math.dist((hx, hy), (hd[0] + 9*s['facing'], hd[1]+22))
    q = clamp(1 - (near_ear-6)/40)        # 1 at the ear
    ang = mix(-4, -16*s['facing'], q)
    return (hx, hy - 13 - 3*q, ang, 'ear' if q > .5 else 'hand')
