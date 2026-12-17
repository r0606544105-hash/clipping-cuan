"""Authored action timeline for "Gym Starts Monday" (20 s, 60 fps).

One living room, one actor.  He sits on the couch facing LEFT: the new running
shoes stand on the floor right in front of him, the front door is further left,
a tear-off day calendar hangs on the wall.  Every beat is trigger -> body/prop
action -> visible consequence.  This file is the single semantic cue source:
picture, captions and sound all read it.

Story: Sunday night, chips in his lap, he points at the brand-new shoes: "Gym
starts Monday."  Monday: he leans forward ... and flops back, waving it off:
"Next Monday."  The Mondays tear off the calendar faster and faster; the bag of
chips never leaves his lap, his belly grows, wrappers pile up, dust and a
cobweb settle on the shoes.  Next January he tries to get up: rocks once,
twice, and falls back into the couch, out of breath.  He looks at the dusty
shoes.  He scoots to the edge, slides his feet into them, bends over his belly
and ties the laces, pushes himself up, walks to the door and opens it into the
winter sunrise: "Monday / is today."
"""
import math

from drawing import clamp, mix
from rig import A, R, H, Walk, keys, sample_keys, skeleton, smooth, ANKLE, SOLE

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- segments (calendar cuts)
SEGMENTS = [
    (0.00, 3.00, 'c1'), (3.00, 5.20, 'c2'),
    (5.20, 5.98, 'm0'), (5.98, 6.74, 'm1'), (6.74, 7.48, 'm2'),
    (7.48, 8.20, 'm3'), (8.20, 8.92, 'm4'), (8.92, 9.75, 'm5'),
    (9.75, 20.0, 'final'),
]
CUTS = [s[0] for s in SEGMENTS[1:]]
NAMES = [s[2] for s in SEGMENTS]
# tear-off calendar: (weekday, month, day, year)
CAL = {'c1': ('SUN', 'JAN', 3, 2027), 'c2': ('MON', 'JAN', 4, 2027), 'm0': ('MON', 'FEB', 1, 2027),
       'm1': ('MON', 'APR', 5, 2027), 'm2': ('MON', 'JUN', 7, 2027), 'm3': ('MON', 'AUG', 2, 2027),
       'm4': ('MON', 'OCT', 4, 2027), 'm5': ('MON', 'DEC', 6, 2027), 'final': ('MON', 'JAN', 3, 2028)}
SEASON = {'c1': 'winter', 'c2': 'winter', 'm0': 'winter', 'm1': 'spring', 'm2': 'summer',
          'm3': 'summer', 'm4': 'autumn', 'm5': 'winter', 'final': 'winter'}
# how far it has gone: belly, slump, wrappers, dust on the shoes
SAG = {'c1': 0., 'c2': .04, 'm0': .16, 'm1': .30, 'm2': .45, 'm3': .60, 'm4': .74, 'm5': .88, 'final': 1.}
LIGHT = {'c1': 'eve', 'c2': 'morning', 'm0': 'morning', 'm1': 'morning', 'm2': 'morning',
         'm3': 'morning', 'm4': 'morning', 'm5': 'morning', 'final': 'dawn'}


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def seg_name(t):
    return segment(t)[2]


def sag(t):
    return SAG[seg_name(t)]


# ------------------------------------------------------------- set geometry (world units, SOLE = 827)
SEAT_Y = 752.0                     # couch cushion top
COUCH = (452.0, 560.0)             # couch x range (side view: front edge at 452, back at 530-560)
SHOE_N = (392.0, ANKLE)            # where the shoes wait (ankle position when worn)
SHOE_F = (404.0, ANKLE)
DOOR = (196.0, 270.0)              # door opening x range
HINGE_X = 198.0
HANDLE = (262.0, 676.0)            # handle when the door is shut
DOOR_W = 66.0
OPEN_DEG = 62.0

# ------------------------------------------------------------- key times
POINT = 0.18                       # hook: he points at the shoes
BITES = [1.64, 2.42]               # chips to his mouth (crunch)
C2_LEAN, C2_FLOP, C2_WAVE = 3.42, 4.16, 4.40
# montage: one small action per Monday (wave it off / eat)
M_ACT = {'m0': ('wave', 5.42), 'm1': ('bite', 6.36), 'm2': ('wave', 6.98), 'm3': ('bite', 7.88),
         'm4': ('wave', 8.44), 'm5': ('bite', 9.34)}
# final act
GRIP = 10.05                       # hands to his knees
ROCK1, ROCK2, FLOP = 10.40, 10.98, 11.36
LOOK = 11.90                       # looks at the dusty shoes
SCOOT = (12.16, 12.56)             # scoots to the edge of the couch
SLIP_N, SLIP_F = (12.62, 12.96), (12.80, 13.14)   # feet slide into the shoes
BEND = (13.14, 13.60)
TIE = (13.64, 14.36)               # tying the laces
BOWS = 14.30
SIT_UP = 14.70
RISE = (14.84, 15.56)              # pushes himself up
WALK = Walk(15.72, 17.10, 402, 300, 3, hip_y=680, bob=2.2, lift=10, ramp=.24, facing=-1, start=(SHOE_N[0], SHOE_F[0]))
REACH_DOOR = 17.26
DOOR_OPEN = (17.36, 17.92)
LET_GO = 17.96
WALK2 = Walk(18.20, 19.20, 300, 246, 2, hip_y=680, bob=2.0, lift=10, ramp=.3, facing=-1,
             start=(WALK.final['near'], WALK.final['far']))


# ------------------------------------------------------------- poses
LOUNGE = dict(hip=(505, 744), torso=-108, head=10, hand=A(468, 709), far=A(470, 716),
              foot=(440, ANKLE), farfoot=(451, ANKLE), facing=-1, kb=-1, hb=1, fb=1, neck=0)
BAG = (470.0, 716.0)               # the chips bag in his lap (held by the far hand)
DIP = A(466, 708)                  # near hand in the bag
MOUTH = H(28, 16)                  # near hand at his mouth
POINT_AT = A(420, 690)             # arm out toward the shoes


def lounge(name):
    g = SAG[name]
    d = dict(LOUNGE, torso=-108-6*g, head=10+6*g)
    return d


def bite_keys(t0, base):
    """Hand from the bag to the mouth and back (the crunch lands at t0)."""
    return [(t0-.38, dict(hand=DIP)), (t0-.04, dict(hand=MOUTH, head=base['head']-6)), (t0+.10, dict()),
            (t0+.44, dict(hand=DIP, head=base['head']))]


def wave_keys(t0, base):
    """Dismissive back-hand wave toward the shoes: 'nah'."""
    return [(t0-.04, dict()), (t0+.14, dict(hand=R(58, 40), head=base['head']-10)),
            (t0+.26, dict(hand=R(50, 18))), (t0+.38, dict(hand=R(60, 34))),
            (t0+.62, dict(hand=DIP, head=base['head']))]


def _keys_for(name):
    a, b, _ = SEGMENTS[NAMES.index(name)]
    base = lounge(name)
    if name == 'c1':
        k = [(0.00, dict(base, torso=-98, head=4, hand=DIP)),
             (POINT, dict(hand=POINT_AT, torso=-86, head=14)),      # hook: points at the shoes
             (0.95, dict()),
             (1.15, dict(head=2, hand=DIP, torso=-102)),              # nods: Monday, for sure
             (1.25, dict(head=8))]
        for t0 in BITES:
            k += bite_keys(t0, base) if t0 != BITES[0] else [(t0-.38, dict(hand=DIP, torso=-104, head=10)),
                                                             (t0-.04, dict(hand=MOUTH, head=4)),
                                                             (t0+.10, dict()), (t0+.44, dict(hand=DIP, head=10))]
        return k
    if name == 'c2':
        return [(a, dict(base, hand=DIP)),
                (C2_LEAN-.20, dict()),
                (C2_LEAN, dict(torso=-80, head=24, hand=R(28, 82), far=R(22, 84))),   # leans forward, looks at them
                (3.90, dict()),
                (C2_FLOP, dict(torso=-112, head=6, hand=DIP, far=A(*BAG))),             # ... and flops back
                (C2_WAVE-.02, dict())] + wave_keys(C2_WAVE, dict(base, head=6))
    act, t0 = M_ACT[name]
    k = [(a, dict(base, hand=DIP))]
    k += wave_keys(t0, base) if act == 'wave' else bite_keys(t0, base)
    return k


_KEYS = {n: keys(*_keys_for(n)) for n in NAMES if n != 'final'}

EDGE = (472, 748)                  # hip at the front edge of the cushion
STAND = (402, 680)
FINAL = [
    (9.75, dict(lounge('final'), hand=DIP)),
    (GRIP-.25, dict()),
    (GRIP, dict(hand=A(478, 724), far=A(486, 728), torso=-104, head=8)),            # hands to knees
    (ROCK1, dict(torso=-74, head=18, hip=(499, 743))),                            # rock 1
    (ROCK1+.26, dict(torso=-106, head=6, hip=(505, 744))),
    (ROCK2, dict(torso=-66, head=20, hip=(494, 738))),                            # rock 2, harder: butt lifts
    (FLOP, dict(torso=-120, head=-4, hip=(506, 746), hand=R(-16, 96), far=R(-10, 94))),  # falls back
    (11.50, dict(torso=-116, head=-2)),
    (LOOK-.1, dict()),
    (LOOK+.22, dict(head=26)),                                                    # looks at the dusty shoes
    (SCOOT[0], dict(torso=-112, head=22)),
    (SCOOT[1], dict(hip=EDGE, torso=-90, head=22, hand=A(440, 730), far=A(448, 733))),   # scoots to the edge
    (SLIP_N[0], dict()),
    (SLIP_F[1], dict(head=26)),
    (BEND[0], dict()),
    (BEND[1], dict(torso=-32, head=14, hand=A(SHOE_N[0]+5, 801), far=A(SHOE_F[0]+4, 803))),   # bends over: laces
    (TIE[1], dict()),
    (SIT_UP, dict(torso=-84, head=12, hand=A(436, 728), far=A(444, 731))),          # sits up, hands on knees
    (RISE[0], dict(torso=-62, head=10)),                                          # leans to push off
    (RISE[0]+.40, dict(hip=(436, 716), torso=-60, head=6, hand=R(34, 84), far=R(28, 86))),
    (RISE[1], dict(hip=STAND, torso=-84, head=0, hand=R(10, 98), far=R(-2, 98))), # up!
    (15.62, dict(torso=-86, head=-2)),
    (WALK.t0, dict(torso=-82, head=2)),
    (WALK.t1, dict(hip=(300, 680), torso=-82, head=4)),
    (REACH_DOOR, dict(hand=A(*HANDLE), torso=-80)),
    (DOOR_OPEN[0], dict()),
    (DOOR_OPEN[1], dict(hand=A(HINGE_X + DOOR_W*math.cos(math.radians(OPEN_DEG)) - 2, HANDLE[1]-4), torso=-82)),
    (LET_GO, dict()),
    (LET_GO+.34, dict(hand=R(4, 98), torso=-84, head=-6)),                       # lets go, looks out
    (WALK2.t0, dict(torso=-84, head=-4)),
    (WALK2.t1, dict(hip=(246, 680), torso=-86, head=-8)),
    (20.0, dict(torso=-87, head=-9)),
]
_FKEYS = keys(*FINAL)


def door_angle(t):
    """0 = shut, 1 = open as far as it goes (swings outward)."""
    return smooth((t-DOOR_OPEN[0])/(DOOR_OPEN[1]-DOOR_OPEN[0]))


def handle(t):
    q = door_angle(t)
    w = DOOR_W*math.cos(math.radians(OPEN_DEG*q))
    return (HINGE_X + w - 2, HANDLE[1] - 4*q)


def _slip(t, key, start_x, end, win):
    """Foot lifted a little and slid forward into the waiting shoe."""
    a, b = win
    q = smooth((t-a)/(b-a))
    x = mix(start_x, end[0], q)
    y = ANKLE - 7*math.sin(math.pi*q)
    return (x, y), -8*math.sin(math.pi*q)


def him_pose(t):
    name = seg_name(t)
    if name != 'final':
        p = sample_keys(t, _KEYS[name])
        g = SAG[name]
    else:
        p = sample_keys(t, _FKEYS)
        g = 1.
        # feet: slide into the shoes, then they stay in them
        if t >= SLIP_N[0]:
            (p['foot'], p['fp']) = _slip(t, 'foot', LOUNGE['foot'][0], SHOE_N, SLIP_N)
        if t >= SLIP_F[0]:
            (p['farfoot'], p['ffp']) = _slip(t, 'farfoot', LOUNGE['farfoot'][0], SHOE_F, SLIP_F)
        for w in (WALK, WALK2):
            if w.t0 <= t <= w.t1:
                ws = w.state(t)
                p['hip'] = ws['hip']; p['foot'] = ws['foot']; p['farfoot'] = ws['farfoot']
                p['fp'] = ws['fp']; p['ffp'] = ws['ffp']
                sw = ws['swing']
                for k, sgn in (('hand', 1), ('far', -1)):
                    v = p[k]
                    if isinstance(v[0], str) and v[0] == 'rel':
                        x, y = v[1]
                        p[k] = ('rel', (x + sgn*sw*12, y - abs(sw)*3))
        if WALK.t1 < t < WALK2.t0:
            p['foot'] = (WALK.final['near'], ANKLE); p['farfoot'] = (WALK.final['far'], ANKLE)
            p['fp'] = p['ffp'] = 0.
        if t > WALK2.t1:
            p['foot'] = (WALK2.final['near'], ANKLE); p['farfoot'] = (WALK2.final['far'], ANKLE)
            p['fp'] = p['ffp'] = 0.
        # the near hand follows the door handle while it opens (contact)
        if DOOR_OPEN[0] <= t < DOOR_OPEN[1]:
            p['hand'] = A(*handle(t))
        # tying: both hands loop the laces
        if TIE[0] <= t < TIE[1]:
            u = t-TIE[0]
            env = math.sin(math.pi*clamp(u/(TIE[1]-TIE[0])))
            for k, ph in (('hand', 0), ('far', 2.1)):
                _offset(p, k, 3.2*env*math.sin(u*19+ph), -2.6*env*abs(math.cos(u*19+ph)))
        # panting after the failed rocks (chest heaves)
        if FLOP < t < 12.6:
            env = smooth((t-FLOP)/.2)*(1-smooth((t-12.0)/.6))
            p['torso'] += 2.2*env*math.sin((t-FLOP)*2*math.pi*2.4)
            p['head'] += 1.5*env*math.sin((t-FLOP)*2*math.pi*2.4+.6)
        # strain while bending over his belly
        if BEND[1] <= t < TIE[1]:
            p['torso'] += .8*math.sin(t*23)
        # heavy breathing after getting up
        if RISE[1] < t < WALK.t0+.3:
            p['torso'] += 1.2*math.sin((t-RISE[1])*2*math.pi*2)
    # chewing (head bob) after every bite
    for t0 in all_bites():
        if t0 < t < t0+.55:
            p['head'] += 2.0*math.sin((t-t0)*2*math.pi*6)*(1-(t-t0)/.55)
    # breathing while still (bigger with the belly)
    p['torso'] += (.4+.6*g)*math.sin(t*2.9)
    return p


def _offset(p, key, dx, dy):
    v = p[key]
    if isinstance(v[0], str):
        kind, (x, y) = v
        p[key] = (kind, (x+dx, y+dy))
    else:
        (ka, (xa, ya)), (kb, (xb, yb)), q = v
        p[key] = ((ka, (xa+dx, ya+dy)), (kb, (xb+dx, yb+dy)), q)


def all_bites():
    out = list(BITES)
    out += [t0 for act, t0 in M_ACT.values() if act == 'bite']
    return out


def all_waves():
    return [C2_WAVE] + [t0 for act, t0 in M_ACT.values() if act == 'wave']


def him_state(t):
    s = skeleton(him_pose(t), t)
    s['sag'] = .15 + .85*sag(t) if seg_name(t) != 'c1' else .0
    s['mess'] = .1 + .7*sag(t)
    return s


# ------------------------------------------------------------- props
def bag_state(t, s):
    """(x, y, angle, where): the chips bag is in his lap until he leans to the laces."""
    if seg_name(t) != 'final' or t < FLOP:
        fx, fy = s['farhand']
        return (fx, fy-2, -8., 'hand')
    # it slips out of his hand when he falls back and lands on the floor
    sx, sy = _bag_release()
    q = clamp((t-FLOP)/BAG_FALL)
    x = mix(sx, BAG_FLOOR[0], q)
    y = mix(sy, BAG_FLOOR[1], q*q) - 14*math.sin(math.pi*min(1, q*1.4))*(1-q)
    return (x, y, mix(-8, 78, smooth(q)), 'floor' if q >= 1 else 'air')


BAG_FALL = .38
BAG_FLOOR = (482., 812.)


def _bag_release():
    fx, fy = skeleton(him_pose(FLOP), FLOP)['farhand']
    return (fx, fy-2)


def wearing(t):
    """Per foot: 0 = shoe waits on the floor, 1 = on his foot."""
    n = 1. if t >= SLIP_N[1]-.02 and seg_name(t) == 'final' else 0.
    f = 1. if t >= SLIP_F[1]-.02 and seg_name(t) == 'final' else 0.
    return n, f


def dust(t):
    """Dust/cobweb on the shoes; mostly knocked off when he steps in."""
    d = sag(t)
    if seg_name(t) == 'final' and t >= SLIP_N[1]-.04:
        d *= mix(1, .25, smooth((t-SLIP_N[1]+.04)/.5))
    return d


def laces_tied(t):
    return seg_name(t) == 'final' and t >= BOWS


def wrappers(t):
    """How many empty chip bags / cans lie on the floor."""
    return round(9*sag(t))
