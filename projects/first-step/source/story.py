"""Authored action timeline for "One a Day" (idea slug: first-step; 20 s, 60 fps).

One small room, one actor, always facing RIGHT.  On the right a water dispenser
stands empty; a full 19-litre water jug waits on the floor in front of it.
Behind the exercise mat the wall is painted with chalkboard paint (the tally
board, 10 x 8 cells, one tally group of five per cell, filled bottom row first,
left to right).  A DAY card hangs between the window (left) and the board.
This file is the single semantic cue source: picture, captions and sound all read it.

Story: DAY 1 he tries to lift the jug onto the dispenser: it barely leaves the
floor, he drops it and holds his back ("Too heavy.").  He steps back, drops
into a plank and manages ONE shaky push-up, kneels and chalks ONE tally mark
("Just one.").  The days flip (30, 90, 180, 270): the reps climb, his form gets
straighter and faster, the tally marks climb the wall.  DAY 365: the board is
full; three crisp reps (98, 99, 100), he springs up, looks at the full wall,
walks to the jug, lifts it in one smooth move, tips it onto the dispenser
(glug glug), dusts his hands and flexes.  "Small steps, / big years."
"""
import math

from drawing import clamp, mix
from rig import A, R, keys, sample_keys, skeleton, smooth, roll, Walk, ANKLE, SOLE

FPS, DURATION = 60, 20.0

# ------------------------------------------------------------- segments (day cuts)
SEGMENTS = [(0.00, 4.80, 'c1'), (4.80, 6.10, 'm0'), (6.10, 7.40, 'm1'), (7.40, 8.70, 'm2'),
            (8.70, 10.00, 'm3'), (10.00, 20.0, 'final')]
CUTS = [s[0] for s in SEGMENTS[1:]]
NAMES = [s[2] for s in SEGMENTS]
DAY = {'c1': 1, 'm0': 30, 'm1': 90, 'm2': 180, 'm3': 270, 'final': 365}
MOOD = {'c1': 'morning', 'm0': 'noon', 'm1': 'sunset', 'm2': 'night', 'm3': 'rain', 'final': 'sunrise'}
FIT = {'c1': 0., 'm0': .25, 'm1': .5, 'm2': .7, 'm3': .85, 'final': 1.}


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def seg_name(t):
    return segment(t)[2]


def seg_start(t):
    return segment(t)[0]


def fit(t):
    return FIT[seg_name(t)]


# ------------------------------------------------------------- set geometry (world units, SOLE = 827)
JUG_FLOOR = (458.0, 779.0)          # jug centre standing on the floor (upright)
JUG_HALF = 48.0                     # half length base -> neck tip
DISP = (468.0, 532.0, 692.0)        # dispenser x0, x1, top y
JUG_MOUNT = (500.0, 644.0)          # jug centre when seated neck-down on the dispenser
GRIP_NEAR = (-12.0, 12.0)           # (u along the jug axis base->neck, v across) in jug frame
GRIP_FAR = (22.0, 12.0)
HOOK_NEAR = (40.0, -4.0)            # DAY 1: he grabs it by the neck
HOOK_FAR = (32.0, 16.0)
BOARD = (268.0, 485.0, 453.0, 705.0)  # chalkboard x0, y0, x1, y1
COLS, ROWS = 8, 10
TRAY_Y = 708.0
CHALK_REST = (285.0, 705.0)
WIN = (60.0, 420.0, 150.0, 580.0)
CARD = (156.0, 430.0, 200.0, 488.0)

# plank geometry
PL_ANK = (77.4, 809.0)              # ankle when on the toes (pitch 75): toes on the floor
PL_ANK_FAR = (74.4, 809.0)
PL_HAND = (310.0, 820.0)
PL_HAND_FAR = (302.0, 820.0)
PL_R = 250.0                        # ankle -> shoulder (straight body line)
PL_TOP_Y, PL_BOT_Y = 712.0, 782.0
TOE_PITCH = 75.0

# ------------------------------------------------------------- key times
HEAVE = (0.12, 0.62)                # the jug lifts a few units, he shakes
DROP = (0.62, 0.84)                 # it drops back to the floor (thump at DROP[1])
LET_GO = (0.86, 1.06)
BACK_HOLD = (1.00, 1.50)            # straightens, near hand on the lower back
STEPS_BACK = (1.50, 2.18)           # four short steps back
SQUAT = (2.20, 2.48)                # hands to the floor
JUMP = (2.48, 2.76)                 # feet jump back into the plank
REP1 = (2.84, 3.08, 3.50)           # down, bottom, up (shaky)
KNEEL = (3.56, 3.96)                # drops to the knees, kneels upright
CHALK_REACH = (3.96, 4.12)          # near hand picks up the chalk from the tray
CHALK_UP = (4.12, 4.24)
MARK = (4.24, 4.42)                 # draws tally mark 1
NOD = (4.50, 4.78)

F_REPS = [10.08, 10.46, 10.84]      # three crisp reps (98, 99, 100)
REP_LEN_F = .36
JUMP_IN = (11.34, 11.60)
RISE = (11.62, 12.10)
LOOK_BOARD = (12.10, 12.34)
WALK = (12.70, 13.62)               # three steps to the jug
SQUAT2 = (13.66, 14.06)             # squats, hugs the jug
LIFT = (14.12, 14.74)               # lifts it to chest height
TIP = (14.74, 15.40)                # tips it neck-down onto the dispenser
SEAT = 15.40
LET2 = (15.48, 15.80)
GLUG = (15.50, 19.60)
DUST = (15.92, 16.40)               # dusts off his hands (two claps)
FLEX = (16.50, 17.00)               # flexes the near arm
FLEX_END = (17.66, 18.16)

# montage reps: (segment, [(start, length)], counts)
M_REPS = {
    'm0': ([.12, .68], .52, [11, 12]),
    'm1': ([.10, .62], .48, [24, 25]),
    'm2': ([.08, .48, .88], .38, [39, 40, 41]),
    'm3': ([.08, .48, .88], .36, [55, 56, 57]),
}


def reps():
    """All reps: list of (t0, length, count, fit)."""
    out = [(REP1[0], REP1[2]-REP1[0], 1, 0.)]
    for name, (starts, ln, counts) in M_REPS.items():
        a = SEGMENTS[NAMES.index(name)][0]
        out += [(a+s, ln, c, FIT[name]) for s, c in zip(starts, counts)]
    out += [(s, REP_LEN_F, c, 1.) for s, c in zip(F_REPS, (98, 99, 100))]
    return out


REPS = reps()
REP_TOPS = [r[0]+r[1] for r in REPS]          # rep completed (counter pops)


def marks(t):
    """Tally marks on the board at time t."""
    name = seg_name(t)
    if name == 'c1':
        return 1 if t >= MARK[0] else 0
    return DAY[name]


def mark_progress(t):
    """Drawing progress of the newest mark on DAY 1 (0..1)."""
    if seg_name(t) != 'c1':
        return 1.
    return smooth((t-MARK[0])/(MARK[1]-MARK[0]))


def cell_box(k):
    x0, y0, x1, y1 = BOARD
    cw, ch = (x1-x0)/COLS, (y1-y0)/ROWS
    c, r = k % COLS, k // COLS
    return (x0+c*cw, y1-(r+1)*ch, x0+(c+1)*cw, y1-r*ch)


def mark_line(i):
    """Endpoints of tally mark i (0-based): four uprights then a diagonal per cell."""
    bx0, by0, bx1, by1 = cell_box(i // 5)
    j = i % 5
    if j < 4:
        x = bx0 + 5 + j*4.6
        return (x, by0+4.5), (x-.6, by1-3.5)
    return (bx0+2, by0+8), (bx1-3, by1-7)


MARK1 = mark_line(0)


# ------------------------------------------------------------- the jug
def jug_frame(cx, cy, ang, u, v):
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = math.cos(a+math.pi/2), math.sin(a+math.pi/2)
    return (cx + u*ux + v*vx, cy + u*uy + v*vy)


def _arc(q):
    """Jug centre and angle while tipping: up, over and neck-down into the dispenser."""
    a0 = (454.0, 666.0)
    ang = mix(-90, 90, smooth(q))
    x = mix(a0[0], JUG_MOUNT[0], smooth(q))
    y = mix(a0[1], JUG_MOUNT[1], smooth(q)) - 34*math.sin(math.pi*clamp(q*1.05))
    return x, y, ang


def jug_state(t):
    """(centre x, centre y, axis angle deg, wobble); axis -90 = upright, +90 = neck down."""
    name = seg_name(t)
    x, y = JUG_FLOOR
    if name == 'c1':
        lift = 0.
        if HEAVE[0] <= t < DROP[0]:
            q = (t-HEAVE[0])/(HEAVE[1]-HEAVE[0])
            lift = 14*smooth(q/.6) - 3*smooth((q-.7)/.3) + 1.2*math.sin(t*44)*smooth(q/.3)
        elif DROP[0] <= t < DROP[1]:
            q = (t-DROP[0])/(DROP[1]-DROP[0])
            lift = (11.0)*(1-q*q)
        ang = -90.
        if DROP[1] <= t < DROP[1]+.5:          # rocks after the thump
            u = t-DROP[1]
            ang += 3.5*math.exp(-u*9)*math.sin(u*38)
        return (x, y-lift, ang)
    if name != 'final' or t < LIFT[0]:
        return (x, y, -90.)
    if t < LIFT[1]:
        q = smooth((t-LIFT[0])/(LIFT[1]-LIFT[0]))
        return (mix(x, 454.0, q), mix(y, 666.0, q), -90.)
    if t < TIP[1]:
        return _arc((t-TIP[0])/(TIP[1]-TIP[0]))
    ang = 90.
    if SEAT <= t < SEAT+.4:
        u = t-SEAT
        return (JUG_MOUNT[0], JUG_MOUNT[1]+1.5*math.exp(-u*14)*math.sin(u*40), ang)
    return (JUG_MOUNT[0], JUG_MOUNT[1], ang)


def jug_grips(t, js=None):
    x, y, ang = js or jug_state(t)
    return jug_frame(x, y, ang, *GRIP_NEAR), jug_frame(x, y, ang, *GRIP_FAR)


def holding_jug(t):
    name = seg_name(t)
    if name == 'c1':
        return 0 <= t < DROP[1]
    if name == 'final':
        return SQUAT2[1] <= t < SEAT
    return False


def water_level(t):
    """Fraction of water left in the jug (it empties slowly into the dispenser)."""
    if seg_name(t) != 'final' or t < GLUG[0]:
        return .92
    return .92 - .16*smooth((t-GLUG[0])/(GLUG[1]-GLUG[0]))


def glugs():
    """Bubble bursts while the dispenser fills (time list)."""
    out, t, k = [], GLUG[0]+.05, 0
    while t < GLUG[1]:
        out.append(round(t, 3))
        t += .24 + .26*min(1, k/6)            # fast at first, then slower
        k += 1
    return out


GLUGS = glugs()


# ------------------------------------------------------------- poses
def plank(d, ft, t):
    """Plank / push-up pose. d = depth 0 (arms straight) .. 1 (chest low)."""
    th_top = math.atan2(PL_TOP_Y-PL_ANK[1], math.sqrt(PL_R**2-(PL_TOP_Y-PL_ANK[1])**2))
    th_bot = math.atan2(PL_BOT_Y-PL_ANK[1], math.sqrt(PL_R**2-(PL_BOT_Y-PL_ANK[1])**2))
    th = mix(th_top, th_bot, d)
    sx, sy = PL_ANK[0]+PL_R*math.cos(th), PL_ANK[1]+PL_R*math.sin(th)
    ux, uy = math.cos(th), math.sin(th)
    sag = (1-ft)*(6 + 8*d)
    hx, hy = sx-107.1*ux, sy-107.1*uy + sag
    torso = math.degrees(math.atan2(sy-hy, sx-hx))
    return dict(hip=(hx, hy), torso=torso, head=-6 + 4*d, neck=0, hand=A(*PL_HAND), far=A(*PL_HAND_FAR),
                foot=PL_ANK, farfoot=PL_ANK_FAR, fp=TOE_PITCH, ffp=TOE_PITCH, facing=1, hb=-1, fb=-1, kb=-1, slump=0)


def rep_depth(t):
    """Push-up depth at t (0 when not in a rep) and the shake amplitude."""
    for t0, ln, c, ft in REPS:
        if t0 <= t < t0+ln:
            q = (t-t0)/ln
            if c == 1:          # DAY 1: quick drop, short hold, slow shaky push up
                if t < REP1[1]:
                    return smooth((t-REP1[0])/(REP1[1]-REP1[0])), 0.
                u = (t-REP1[1])/(REP1[2]-REP1[1])
                d = 1 - smooth(u)
                return d, 1.6*math.sin(math.pi*clamp(u*1.1))
            down = .45
            if q < down:
                return smooth(q/down), 0.
            return 1-smooth((q-down)/(1-down)), (1-ft)*.8*math.sin(math.pi*(q-down)/(1-down))
    return 0., 0.


STAND_HOOK = dict(hip=(390, 684), torso=-86, head=6, neck=0, hand=R(10, 96), far=R(-8, 98),
                  foot=(402, ANKLE), farfoot=(378, ANKLE), fp=0, ffp=0, facing=1, hb=1, fb=1, kb=-1, slump=0)
LIFT_SQUAT = dict(hip=(374, 714), torso=-40, head=38, foot=(402, ANKLE), farfoot=(378, ANKLE), kb=-1, hb=-1, fb=-1)
STAND_BACK = (290.0, (302.0, 278.0))         # hip x, feet (near, far) after stepping back
SQUAT_HANDS = dict(hip=(232, 778), torso=-40, head=18, hand=A(*PL_HAND), far=A(*PL_HAND_FAR),
                   foot=(302, ANKLE), farfoot=(278, ANKLE), kb=-1, hb=-1, fb=-1)
KNEEL_HIP = (165.4, 754.5)
KNEEL_POSE = dict(hip=KNEEL_HIP, torso=-77, head=8, foot=PL_ANK, farfoot=PL_ANK_FAR, fp=TOE_PITCH, ffp=TOE_PITCH,
             hand=R(26, 70), far=A(178, 742), kb=-1, hb=1, fb=1)
END_FEET = (285.0, 262.0)
F_STAND_X = 272.0
JUG_X = 400.0                                  # standing hip x at the jug (final)


def c1_pose(t):
    if t < LET_GO[1]:
        # bent over the jug, hugging it; heaves with the legs
        p = dict(STAND_HOOK)
        p.update(LIFT_SQUAT)
        n, f = hook_grips(t)
        heave = 0.
        if HEAVE[0] <= t < DROP[1]:
            heave = math.sin(math.pi*clamp((t-HEAVE[0])/(DROP[1]-HEAVE[0])))
        hx, hy = p['hip']
        p['hip'] = (hx, hy-9*heave + .9*math.sin(t*44)*heave)
        p['torso'] = -40 - 3*heave
        p['head'] = 38 - 22*heave
        if t < LET_GO[0]:
            p['hand'], p['far'] = A(*n), A(*f)
        else:
            q = smooth((t-LET_GO[0])/(LET_GO[1]-LET_GO[0]))
            n0, f0 = hook_grips(LET_GO[0])
            p['hand'] = A(n0[0]-8*q, n0[1]-18*q)
            p['far'] = A(f0[0]-10*q, f0[1]-12*q)
        return p
    ks = keys(
        (LET_GO[1], dict(STAND_HOOK, **LIFT_SQUAT, hand=A(*_c1_hand_let()[0]), far=A(*_c1_hand_let()[1]))),
        (BACK_HOLD[1], dict(hip=(390, 688), torso=-96, head=-4, hand=R(-24, 46), far=R(2, 94), kb=-1, hb=1, fb=1)),
        (STEPS_BACK[0], dict()),
        (STEPS_BACK[1], dict(hip=(STAND_BACK[0], 686), torso=-90, head=8, hand=R(8, 98), far=R(-6, 98))),
        (SQUAT[0], dict()),
        (SQUAT[1], dict(SQUAT_HANDS)),
        (JUMP[0], dict()),
    )
    if t < JUMP[0]:
        p = sample_keys(t, ks)
        if SQUAT[0] <= t:
            # the hands reach the floor only once the body has come down
            q = smooth(clamp(((t-SQUAT[0])/(SQUAT[1]-SQUAT[0])-.45)/.55))
            p['hand'] = (R(8, 98), A(*PL_HAND), q)
            p['far'] = (R(-6, 98), A(*PL_HAND_FAR), q)
        # feet: two backward steps (toe lands first)
        if t >= STEPS_BACK[0]:
            p['foot'], p['fp'], p['farfoot'], p['ffp'] = back_steps(t)
        else:
            p['foot'], p['farfoot'], p['fp'], p['ffp'] = (402, ANKLE), (378, ANKLE), 0, 0
        if t >= STEPS_BACK[1]:
            p['foot'], p['farfoot'], p['fp'], p['ffp'] = (STAND_BACK[1][0], ANKLE), (STAND_BACK[1][1], ANKLE), 0, 0
        # hip travel during the steps: continuous, one acceleration and one brake
        if STEPS_BACK[0] <= t < STEPS_BACK[1]:
            q = (t-STEPS_BACK[0])/(STEPS_BACK[1]-STEPS_BACK[0])
            hx = mix(390, STAND_BACK[0], _trap(q))
            p['hip'] = (hx, p['hip'][1] - 2.0*math.sin(2*math.pi*q*2)**2)
        return p
    if t < JUMP[1]:
        return jump_back(t)
    d, shake = rep_depth(t)
    if t < KNEEL[0]:
        p = plank(d, 0., t)
        _shake(p, shake, t)
        return p
    # kneel: knees drop, hips back, torso up; hands leave the floor
    q = smooth((t-KNEEL[0])/(KNEEL[1]-KNEEL[0]))
    a = plank(0., 0., t)
    p = dict(a)
    hx = mix(a['hip'][0], KNEEL_HIP[0], q)
    hy = mix(a['hip'][1], KNEEL_HIP[1], q) + 18*math.sin(math.pi*q)
    p['hip'] = (hx, hy)
    p['torso'] = mix(a['torso'], KNEEL_POSE['torso'], smooth(clamp(q*1.25-.2)))
    p['head'] = mix(a['head'], KNEEL_POSE['head'], q)
    p['kb'] = -1
    # hands push off the floor then come up
    s = skeleton(dict(p, hand=A(*PL_HAND), far=A(*PL_HAND_FAR)), t) if False else None
    p['hand'] = (A(*PL_HAND), R(26, 70), smooth(clamp((q-.15)/.75)))
    p['far'] = (A(*PL_HAND_FAR), A(178, 742), smooth(clamp((q-.1)/.8)))
    if t >= KNEEL[1]:
        p = dict(p, hip=KNEEL_HIP, torso=KNEEL_POSE['torso'], head=KNEEL_POSE['head'])
        p['far'] = A(178, 742)
        hand = R(26, 70)
        if t >= CHALK_REACH[0]:
            q1 = smooth((t-CHALK_REACH[0])/(CHALK_REACH[1]-CHALK_REACH[0]))
            hand = (R(26, 70), A(*CHALK_REST), q1)
        if t >= CHALK_REACH[1]:
            q2 = smooth((t-CHALK_UP[0])/(CHALK_UP[1]-CHALK_UP[0]))
            hand = (A(*CHALK_REST), A(*chalk_tip_to_hand(MARK1[0])), q2)
        if t >= MARK[0]:
            q3 = smooth((t-MARK[0])/(MARK[1]-MARK[0]))
            a0, b0 = MARK1
            tip = (mix(a0[0], b0[0], q3), mix(a0[1], b0[1], q3))
            hand = A(*chalk_tip_to_hand(tip))
        if t >= MARK[1]:
            q4 = smooth((t-MARK[1]-.06)/.3)
            hand = (A(*chalk_tip_to_hand(MARK1[1])), A(214, 728), q4)
        p['hand'] = hand
        if NOD[0] <= t < NOD[1]:
            p['head'] += 7*math.sin(math.pi*(t-NOD[0])/(NOD[1]-NOD[0]))
        # proud little breath
        p['torso'] += -1.2*math.sin(math.pi*clamp((t-4.42)/.5))
    return p


def chalk_tip_to_hand(tip):
    """The chalk sticks out of the fist toward the board: hand = tip + offset."""
    return (tip[0]-6, tip[1]+5)


def hook_grips(t):
    x, y, ang = jug_state(t)
    return jug_frame(x, y, ang, *HOOK_NEAR), jug_frame(x, y, ang, *HOOK_FAR)


def _c1_hand_let():
    n0, f0 = hook_grips(LET_GO[0])
    return (n0[0]-8, n0[1]-18), (f0[0]-10, f0[1]-12)


def _trap(u, r=.3):
    u = clamp(u)
    vmax = 1/(1-r)
    if u < r:
        return .5*vmax*u*u/r
    if u > 1-r:
        v = 1-u
        return 1-.5*vmax*v*v/r
    return .5*vmax*r + vmax*(u-r)


BACK_STEPS = [('far', 1.50, 1.67, 378.0, 330.0), ('near', 1.67, 1.84, 402.0, 352.0),
              ('far', 1.84, 2.01, 330.0, STAND_BACK[1][1]), ('near', 2.01, 2.18, 352.0, STAND_BACK[1][0])]


def back_steps(t):
    """Two backward steps: lift with the toe last, land toe first, lower the heel."""
    out = {}
    for who, a, b, x0, x1 in BACK_STEPS:
        if t < a:
            out.setdefault(who, ((x0, ANKLE), 0.))
        elif t >= b:
            out[who] = ((x1, ANKLE), 0.)
        else:
            q = (t-a)/(b-a)
            if q < .18:
                pitch = 14*smooth(q/.18)
                out[who] = (roll(x0, pitch, 1, toe=True), pitch)
            elif q < .8:
                u = (q-.18)/.62
                sx, sy = roll(x0, 14, 1, toe=True)
                ex, ey = roll(x1, 14, 1, toe=True)
                us = smooth(u)
                out[who] = ((mix(sx, ex, us), mix(sy, ey, us) - 10*math.sin(math.pi*u)), 14.)
            else:
                pitch = 14*(1-smooth((q-.8)/.2))
                out[who] = (roll(x1, pitch, 1, toe=True), pitch)
    (n, np_), (f, fp_) = out['near'], out['far']
    return n, np_, f, fp_


def _pike(q, a, b, pike):
    """Hands planted: the shoulder stays over the hands while the hips travel in an arc
    (up = pike) between pose a and pose b; torso length is kept exact."""
    qs = smooth(q)
    sa = _shoulder(a); sb = _shoulder(b)
    sh = (mix(sa[0], sb[0], qs), mix(sa[1], sb[1], qs))
    guess = (mix(a['hip'][0], b['hip'][0], qs), mix(a['hip'][1], b['hip'][1], qs) - pike*math.sin(math.pi*q))
    dx, dy = sh[0]-guess[0], sh[1]-guess[1]
    d = math.hypot(dx, dy)
    hip = (sh[0]-107.1*dx/d, sh[1]-107.1*dy/d)
    return hip, math.degrees(math.atan2(dy, dx))


def _shoulder(p):
    a = math.radians(p['torso'])
    return (p['hip'][0]+107.1*math.cos(a), p['hip'][1]+107.1*math.sin(a))


def jump_back(t):
    """Squat thrust: hands planted, hips lift a little, both feet hop back into the plank."""
    q = (t-JUMP[0])/(JUMP[1]-JUMP[0])
    a = dict(STAND_HOOK); a.update(SQUAT_HANDS)
    b = plank(0., 0., t)
    qs = smooth(q)
    p = dict(b)
    p['hip'], p['torso'] = _pike(q, a, b, 16)
    p['head'] = mix(a['head'], b['head'], qs)
    for k, k2, x0 in (('foot', 'fp', STAND_BACK[1][0]), ('farfoot', 'ffp', STAND_BACK[1][1])):
        end = PL_ANK if k == 'foot' else PL_ANK_FAR
        p[k] = (mix(x0, end[0], qs), mix(ANKLE, end[1], qs) - 16*math.sin(math.pi*q))
        p[k2] = TOE_PITCH*smooth(clamp(q*1.4))
    p['kb'] = -1
    return p


def jump_in(t):
    """Plank -> squat: hips pike up over the planted hands, feet hop in next to the hands."""
    q = (t-JUMP_IN[0])/(JUMP_IN[1]-JUMP_IN[0])
    a = plank(0., 1., t)
    b = dict(STAND_HOOK); b.update(SQUAT_HANDS)
    b['foot'], b['farfoot'] = (END_FEET[0], ANKLE), (END_FEET[1], ANKLE)
    b['hip'] = (238, 776)
    qs = smooth(q)
    p = dict(a)
    p['hip'], p['torso'] = _pike(q, a, b, 30)
    p['head'] = mix(a['head'], b['head'], qs)
    for k, k2, x1 in (('foot', 'fp', END_FEET[0]), ('farfoot', 'ffp', END_FEET[1])):
        st = PL_ANK if k == 'foot' else PL_ANK_FAR
        p[k] = (mix(st[0], x1, qs), mix(st[1], ANKLE, qs) - 14*math.sin(math.pi*q))
        p[k2] = TOE_PITCH*(1-smooth(clamp(q*1.3-.3)))
    p['kb'] = -1
    return p


WALK_F = Walk(WALK[0], WALK[1], F_STAND_X, JUG_X, 3, start=(END_FEET[0], END_FEET[1]), stance=20, hip_y=678)


def final_pose(t):
    if t < JUMP_IN[0]:
        d, shake = rep_depth(t)
        p = plank(d, 1., t)
        _shake(p, shake, t)
        if F_REPS[-1]+REP_LEN_F <= t:          # 100: a proud little hold
            p['head'] += -5*smooth((t-F_REPS[-1]-REP_LEN_F)/.2)
        return p
    if t < JUMP_IN[1]:
        return jump_in(t)
    feet_end = WALK_F.final
    stand = dict(STAND_HOOK, hip=(F_STAND_X, 677), torso=-89, head=4, hand=R(8, 98), far=R(-6, 98),
                 foot=(END_FEET[0], ANKLE), farfoot=(END_FEET[1], ANKLE), kb=-1, hb=1, fb=1)
    sq = dict(STAND_HOOK); sq.update(SQUAT_HANDS)
    sq['hip'] = (238, 776); sq['foot'], sq['farfoot'] = (END_FEET[0], ANKLE), (END_FEET[1], ANKLE)
    at_jug = dict(stand, hip=(JUG_X, 677), foot=(feet_end['near'], ANKLE), farfoot=(feet_end['far'], ANKLE))
    lift_sq = dict(at_jug, hip=(JUG_X-22, 762), torso=-46, head=20, kb=-1, hb=-1, fb=-1)
    ks = keys(
        (JUMP_IN[1], sq),
        (RISE[0]+.04, dict()),
        (RISE[1], stand),
        (LOOK_BOARD[0], dict()),
        (LOOK_BOARD[1], dict(head=-30, torso=-93)),           # looks up at the full board
        (LOOK_BOARD[1]+.18, dict(head=-24)),
        (WALK[0], dict(head=6, torso=-87, hand=R(8, 96), far=R(-6, 96))),
    )
    if t < WALK[0]:
        p = sample_keys(t, ks)
        if t < RISE[0]+.04:
            p['hand'], p['far'] = A(*PL_HAND), A(*PL_HAND_FAR)
        elif t < RISE[1]:
            q = smooth(clamp((t-RISE[0]-.04)/(RISE[1]-RISE[0]-.04)*1.8))
            p['hand'] = (A(*PL_HAND), R(8, 98), q)
            p['far'] = (A(*PL_HAND_FAR), R(-6, 98), q)
        if LOOK_BOARD[1] <= t < LOOK_BOARD[1]+.4:            # small nod
            p['head'] += 6*math.sin(math.pi*(t-LOOK_BOARD[1])/.4)
        return p
    if t < WALK[1]:
        p = dict(stand)
        st = WALK_F.state(t)
        p.update(hip=st['hip'], foot=st['foot'], farfoot=st['farfoot'], fp=st['fp'], ffp=st['ffp'])
        sw = st['swing']
        p['hand'] = R(8+22*sw, 96-3*abs(sw))
        p['far'] = R(-6-22*sw, 96-3*abs(sw))
        p['torso'] = -87
        p['head'] = 6
        return p
    ks2 = keys(
        (WALK[1], dict(at_jug, torso=-87, head=6)),
        (SQUAT2[0], dict()),
        (SQUAT2[1], dict(lift_sq)),
    )
    if t < SQUAT2[1]:
        p = sample_keys(t, ks2)
        if t >= SQUAT2[0]:
            q = smooth(clamp(((t-SQUAT2[0])/(SQUAT2[1]-SQUAT2[0])-.4)/.6))
            n, f = jug_grips(SQUAT2[1])
            p['hand'] = (R(8, 98), A(*n), q)
            p['far'] = (R(-6, 98), A(*f), q)
        return p
    if t < SEAT:
        # carrying the jug: body follows the jug; hands are on the grips
        n, f = jug_grips(t)
        p = dict(lift_sq)
        if t < LIFT[0]:
            pass
        elif t < LIFT[1]:
            q = smooth((t-LIFT[0])/(LIFT[1]-LIFT[0]))
            p['hip'] = (mix(JUG_X-22, JUG_X, q), mix(762, 686, q))
            p['torso'] = mix(-46, -84, q)
            p['head'] = mix(20, 10, q)
            p['kb'] = -1
        else:
            q = smooth((t-TIP[0])/(TIP[1]-TIP[0]))
            p['hip'] = (JUG_X + 6*q, 686 - 4*math.sin(math.pi*q))
            p['torso'] = -84 - 4*math.sin(math.pi*q)
            p['head'] = mix(10, 12, q) - 14*math.sin(math.pi*q)
            p['kb'] = -1
        p['hand'], p['far'] = A(*n), A(*f)
        return p
    # after seating the jug
    n, f = jug_grips(SEAT)
    end = dict(at_jug, hip=(JUG_X+6, 686), torso=-84, head=12, hand=A(*n), far=A(*f), kb=-1, hb=-1, fb=-1)
    clap_n, clap_f = R(34, 54), R(30, 56)
    flex_hand = R(52, -50)
    ks3 = keys(
        (LET2[0], end),
        (LET2[1], dict(hip=(JUG_X, 677), torso=-88, head=4, hand=R(26, 62), far=R(20, 66), hb=1, fb=1)),
        (DUST[0], dict()),
        (DUST[1], dict()),
        (DUST[1]+.14, dict(hand=R(8, 96), far=R(-6, 98), torso=-89, head=0)),
        (FLEX[0], dict()),
        (FLEX[1], dict(hand=flex_hand, far=R(-30, 62), torso=-91, head=-8)),
        (FLEX_END[0], dict()),
        (FLEX_END[1], dict(hand=R(8, 96), far=R(-6, 98), torso=-89, head=-14)),
        (20.0, dict(head=-16)),
    )
    p = sample_keys(t, ks3)
    if DUST[0] <= t < DUST[1]:
        # two quick claps: hands meet in front of the chest
        u = (t-DUST[0])/(DUST[1]-DUST[0])
        c = abs(math.sin(math.pi*u*2))
        p['hand'] = R(26+8*(1-c), 62-6*(1-c))
        p['far'] = R(20-6*(1-c), 66-4*(1-c))
    if FLEX[0] <= t < FLEX_END[1]:
        # upper arm swings forward to horizontal, forearm folds up (elbow forward)
        q = smooth((t-FLEX[0])/(FLEX[1]-FLEX[0]))
        if t >= FLEX_END[0]:
            q = 1-smooth((t-FLEX_END[0])/(FLEX_END[1]-FLEX_END[0]))
        x, y = flex_path(q)
        w = smooth(clamp(q*2.5))
        p['hand'] = R(mix(8, x, w), mix(96, y, w))
        p['hb'] = FLEX_HB
        if FLEX[1]+.05 <= t < FLEX_END[0]:
            u = t-FLEX[1]-.05
            x, y = flex_path(1.)
            p['hand'] = R(x, y - 2.0*math.sin(u*9)*math.exp(-u*2.5))
    return p


FLEX_HB = 1


def flex_path(q):
    """Hand relative to the shoulder: arm hanging (q=0) -> biceps flex (q=1).
    Upper arm angle goes from down (90 deg) to forward (0); forearm from down to up."""
    ua = math.radians(mix(88, 4, q))
    fa = math.radians(mix(92, -82, smooth(clamp(q*1.15-.1))))
    ex, ey = 54.6*math.cos(ua), 54.6*math.sin(ua)
    return (ex+60.9*math.cos(fa), ey+60.9*math.sin(fa))


def _shake(p, a, t):
    if a <= 0:
        return
    hx, hy = p['hip']
    p['hip'] = (hx, hy + a*math.sin(t*2*math.pi*13))
    p['torso'] += .5*a*math.sin(t*2*math.pi*11+1)


def him_pose(t):
    name = seg_name(t)
    if name == 'c1':
        p = c1_pose(t)
    elif name == 'final':
        p = final_pose(t)
    else:
        d, shake = rep_depth(t)
        p = plank(d, FIT[name], t)
        _shake(p, shake, t)
    # breathing (not while hands are locked to a prop that is itself still)
    p['torso'] += .35*math.sin(t*2.8)
    return p


def him_state(t):
    s = skeleton(him_pose(t), t)
    s['fit'] = fit(t)
    return s


def chalk_pos(t):
    """Chalk piece: (x, y, angle, in_hand)."""
    if seg_name(t) != 'c1' or t < CHALK_REACH[1]:
        return (CHALK_REST[0], CHALK_REST[1]-1.5, 0., False)
    s = him_state(t)
    hx, hy = s['hand']
    return (hx+4, hy-3.5, -40., True)


def counter(t):
    """Rep counter: (number, age since the rep top) for the latest completed rep in this segment."""
    best = None
    a = seg_start(t)
    first = None
    for (t0, ln, c, ft) in REPS:
        top = t0+ln
        if a <= top < segment(t)[1] and first is None:
            first = c
        if a <= top <= t:
            best = (c, t-top)
    if best is None and first and first > 1:
        best = (first-1, 9.)                  # yesterday's count is already on screen after the cut
    if seg_name(t) == 'c1' and t >= KNEEL[1]+.4:
        return None
    if seg_name(t) == 'final' and t >= RISE[1]:
        return None
    return best
