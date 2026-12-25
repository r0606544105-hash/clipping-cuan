"""Authored timeline for "Motivation vs Discipline vs Obsession: 365 Days" (9:16, 60 fps).

Three glowing stickmen do push-ups in three stacked lanes, each with its own
rep counter.  The days jump (1, 30, 120, 240, 365) on black title cards.

  MOTIVATION (gold)   fast start, quits on day 1, scrolls his phone, tries
                      once more on day 120, quits again.  Stuck at 15.
  DISCIPLINE (cyan)   the same calm tempo every single day.  Never stops.
  OBSESSION  (red)    frantic, no rest days, shaking by day 120; on day 240
                      his arms give out mid-set: burned out.  Day 365 he is
                      kneeling, holding his arm.

Ending (one line per lane): "Motivation starts it." / "Obsession burns out." /
"Discipline finishes it."  Picture, captions and sound all read this file.
"""
import math

from drawing import clamp, mix
from rig import A, R, skeleton, smooth, ANKLE, SOLE

FPS, DURATION = 60, 31.5
ACTORS = ('motivation', 'discipline', 'obsession')

# --------------------------------------------------------- segments and title cards
SEGMENTS = [  # (start, end, name, day)
    (0.00, 8.00, 'd1', 1),
    (8.90, 12.90, 'd30', 30),
    (13.80, 18.10, 'd120', 120),
    (19.00, 23.70, 'd240', 240),
    (24.60, DURATION, 'd365', 365),
]
CARDS = [(8.00, 8.90, 30), (12.90, 13.80, 120), (18.10, 19.00, 240), (23.70, 24.60, 365)]


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    for c0, c1, day in CARDS:
        if c0 <= t < c1:
            if t >= c1 - .16:                       # the card fades out onto the next day
                return [s for s in SEGMENTS if s[0] >= c1 - 1e-6][0]
            return [s for s in SEGMENTS if s[1] <= c0 + 1e-6][-1]
    return SEGMENTS[-1]


def card(t):
    for c in CARDS:
        if c[0] <= t < c[1]:
            return c
    return None


def seg_name(t):
    return segment(t)[2]


# --------------------------------------------------------- plank geometry (world units)
PL_ANK = (77.4, 809.0)
PL_ANK_FAR = (74.4, 809.0)
PL_HAND = (310.0, 820.0)
PL_HAND_FAR = (302.0, 820.0)
PL_R = 250.0
PL_TOP_Y, PL_BOT_Y = 712.0, 782.0
TOE_PITCH = 75.0
KNEEL_HIP = (165.4, 754.5)


def plank(d, ft=1., head=None):
    """Plank / push-up.  d: 0 arms straight .. 1 chest low .. 1.32 lying on the floor."""
    y = PL_TOP_Y + (PL_BOT_Y - PL_TOP_Y)*d
    th = math.atan2(y - PL_ANK[1], math.sqrt(PL_R**2 - (y - PL_ANK[1])**2))
    sx, sy = PL_ANK[0] + PL_R*math.cos(th), PL_ANK[1] + PL_R*math.sin(th)
    ux, uy = math.cos(th), math.sin(th)
    sag = (1 - ft)*(6 + 8*min(d, 1))
    hx, hy = sx - 107.1*ux, sy - 107.1*uy + sag
    torso = math.degrees(math.atan2(sy - hy, sx - hx))
    hd = (-6 + 4*min(d, 1)) if head is None else head
    if d > 1:                              # lying down: lift the face off the floor
        hd = mix(hd, -36, clamp((d - 1)/.32))
    return dict(hip=(hx, hy), torso=torso, head=hd, neck=0, hand=A(*PL_HAND), far=A(*PL_HAND_FAR),
                foot=PL_ANK, farfoot=PL_ANK_FAR, fp=TOE_PITCH, ffp=TOE_PITCH, facing=1,
                hb=-1, fb=-1, kb=-1, slump=0)


def kneel(kind, t):
    """Kneeling poses: 'phone' (scrolling, head down) or 'hurt' (holding the far arm)."""
    p = dict(hip=KNEEL_HIP, torso=-80, head=8, neck=0, foot=PL_ANK, farfoot=PL_ANK_FAR,
             fp=TOE_PITCH, ffp=TOE_PITCH, facing=1, hb=1, fb=1, kb=-1, slump=0)
    if kind == 'phone':
        thumb = 1.2*math.sin(t*9.0)*(math.sin(t*1.7) > -.2)
        p.update(torso=-58, head=46, hand=R(40, 46 + thumb*.5), far=R(34, 52), hb=1, fb=1)
    else:
        breathe = 1.4*math.sin(t*2.6)
        p.update(torso=-60 + breathe*.4, head=48, hand=R(-4, 40), far=R(6, 94), hb=1, fb=1)
    return p


# --------------------------------------------------------- rep schedules
def steady(t0, t1, period, length=None):
    length = length or period*.92
    out = []
    t = t0
    while t + length <= t1:
        out.append((t, length))
        t += period
    return out


def accel(t0, periods):
    out = []
    t = t0
    for per in periods:
        out.append((t, per*.94))
        t += per
    return out


# Motivation, DAY 1: nine eager reps, three slow ones, then he drops.
M_D1 = accel(1.30, [.34]*9 + [.62, .86, 1.12])
M_D1_DROP = M_D1[-1][0] + M_D1[-1][1] + .20
# DAY 120: "new me", three reps, drops again.
M_D120 = accel(14.20, [.40, .60, .95])
M_D120_DROP = M_D120[-1][0] + M_D120[-1][1] + .25

D_PERIOD = .66
O_FAST = .27

# Obsession, DAY 240: frantic set, three failing reps, arms give out.
O_D240 = steady(19.10, 19.95, .22) + accel(19.95, [.45, .55]) + [(20.95, .90)]
O_D240_FAIL = O_D240[-1][0] + O_D240[-1][1]
O_COLLAPSE = 20.95 + .27 + .62                          # down, stuck shaking, the arms buckle

SCHEDULE = {
    'motivation': {'d1': M_D1, 'd30': [], 'd120': M_D120, 'd240': [], 'd365': []},
    'discipline': dict({name: steady(s0 + .25, s1 - .05, D_PERIOD) for s0, s1, name, _ in SEGMENTS},
                       d1=steady(1.20, 7.95, D_PERIOD)),
    'obsession': {
        'd1': steady(1.10, 7.95, O_FAST),
        'd30': steady(9.00, 12.85, .25),
        'd120': steady(13.90, 18.05, .26),
        'd240': O_D240,
        'd365': [],
    },
}
BASE = {
    'motivation': {'d1': 0, 'd30': 12, 'd120': 12, 'd240': 15, 'd365': 15},
    'discipline': {'d1': 0, 'd30': 600, 'd120': 2400, 'd240': 4800, 'd365': 7300},
    'obsession': {'d1': 0, 'd30': 3000, 'd120': 12000, 'd240': 21450, 'd365': None},
}


def o_final():
    return BASE['obsession']['d240'] + len(O_D240) - 1   # the last rep never finishes


BASE['obsession']['d365'] = o_final()


def reps_of(actor, t):
    s0, s1, name, _ = segment(t)
    return SCHEDULE[actor][name]


def count(actor, t):
    """Counter value: base of the segment + completed reps (counted at the top)."""
    s0, s1, name, _ = segment(t)
    base = BASE[actor][name]
    done = 0
    for i, (r0, ln) in enumerate(SCHEDULE[actor][name]):
        if actor == 'obsession' and name == 'd240' and i == len(O_D240) - 1:
            break
        if t >= r0 + ln:
            done += 1
    return base + done


def count_events(actor):
    """(time, value) for every counter increment (sound + pop)."""
    ev = []
    for s0, s1, name, _ in SEGMENTS:
        base = BASE[actor][name]
        for i, (r0, ln) in enumerate(SCHEDULE[actor][name]):
            if actor == 'obsession' and name == 'd240' and i == len(O_D240) - 1:
                break
            ev.append((r0 + ln, base + i + 1))
    return ev


def rep_depth(t, reps, style):
    """Depth 0..1 inside a rep, plus a tremble amplitude."""
    for r0, ln in reps:
        if r0 <= t < r0 + ln:
            q = (t - r0)/ln
            down = .42 if style != 'struggle' else .30
            if q < down:
                return smooth(q/down), 0.
            u = (q - down)/(1 - down)
            if style == 'struggle':
                return 1 - smooth(u), 1.6*math.sin(math.pi*u)
            return 1 - smooth(u), 0.
    return 0., 0.


# --------------------------------------------------------- poses
def pose(actor, t):
    s0, s1, name, _ = segment(t)
    reps = SCHEDULE[actor][name]
    if actor == 'motivation':
        if name == 'd1':
            if t >= M_D1_DROP:
                return plank(mix(0, 1.32, smooth((t - M_D1_DROP)/.30)), .2)
            slow = t >= M_D1[9][0]
            d, sh = rep_depth(t, reps, 'struggle' if slow else 'fast')
            p = plank(d, .5)
            return tremble(p, sh*1.2, t)
        if name == 'd120':
            if t >= M_D120_DROP:
                return plank(mix(0, 1.32, smooth((t - M_D120_DROP)/.30)), .2)
            slow = t >= M_D120[1][0]
            d, sh = rep_depth(t, reps, 'struggle' if slow else 'fast')
            return tremble(plank(d, .5), sh, t)
        return kneel('phone', t)
    if actor == 'discipline':
        d, _ = rep_depth(t, reps, 'calm')
        return plank(d, 1.)
    # obsession
    if name == 'd365':
        return kneel('hurt', t)
    if name == 'd240' and t >= O_D240[-1][0]:
        last0, ln = O_D240[-1]
        if t < last0 + .27:                          # goes down
            return tremble(plank(smooth((t - last0)/.27), .6), .8, t)
        if t < O_COLLAPSE:                           # stuck, arms shaking hard
            u = clamp((t - last0 - .27)/(O_COLLAPSE - last0 - .27))
            return tremble(plank(1 - .35*math.sin(math.pi*u*.5), .6), 3.2, t)
        return plank(mix(.82, 1.32, smooth((t - O_COLLAPSE)/.16)), .3)
    style = 'fast' if name in ('d1', 'd30') else 'struggle'
    d, sh = rep_depth(t, reps, style)
    shake = {'d1': 0, 'd30': .3, 'd120': 1.3, 'd240': 2.0}[name]
    return tremble(plank(d, .85), shake + sh, t)


def tremble(p, amp, t):
    if amp <= 0:
        return p
    hx, hy = p['hip']
    p = dict(p)
    p['hip'] = (hx + amp*.35*math.sin(t*61), hy + amp*math.sin(t*47 + 1.3))
    p['head'] = p['head'] + amp*.6*math.sin(t*39)
    return p


def body(actor, t):
    return skeleton(pose(actor, t), t)


# --------------------------------------------------------- states that picture and sound share
def obsession_burnt(t):
    """0 → 1 as the red flame dies on day 240 (and stays out)."""
    if seg_name(t) == 'd365':
        return 1.
    if seg_name(t) != 'd240':
        return 0.
    return smooth((t - O_COLLAPSE)/.9)


def lane_level(actor, t):
    """Lane brightness 0..1."""
    name = seg_name(t)
    if t < 1.0:                                   # lanes switch on one by one
        k = ACTORS.index(actor)
        return smooth((t - .15 - .22*k)/.18)
    if name == 'd365':
        q = smooth((t - 29.6)/.8)
        return {'motivation': .55 - .25*q, 'discipline': 1., 'obsession': .55 - .25*q}[actor]
    if actor == 'obsession':
        return 1 - .45*obsession_burnt(t)
    if actor == 'motivation' and name in ('d30', 'd240'):
        return .78
    return 1.


# lane captions: (start, end, actor, text, colour key)
CAPTIONS = [
    (3.10, 7.90, 'obsession', 'Again. Again.', 'accent'),
    (M_D1_DROP + .25, 7.90, 'motivation', 'Too hard.', 'white'),
    (6.00, 7.90, 'discipline', '10 a day.', 'white'),
    (9.25, 12.80, 'motivation', "I'll start Monday.", 'white'),
    (10.00, 12.80, 'obsession', 'No rest days.', 'accent'),
    (10.80, 12.80, 'discipline', 'Same as yesterday.', 'white'),
    (14.05, M_D120_DROP + .10, 'motivation', 'New me!', 'accent'),
    (M_D120_DROP + .35, 18.00, 'motivation', '…never mind.', 'white'),
    (14.70, 18.00, 'obsession', 'More. MORE.', 'accent'),
    (19.40, 23.60, 'motivation', 'Tomorrow.', 'white'),
    (O_COLLAPSE + .45, 23.60, 'obsession', 'Burned out.', 'accent'),
    (22.50, 23.60, 'discipline', 'Still here.', 'white'),
    (25.40, DURATION, 'motivation', 'Motivation starts it.', 'accent'),
    (26.90, DURATION, 'obsession', 'Obsession burns out.', 'accent'),
    (28.40, DURATION, 'discipline', 'Discipline finishes it.', 'accent'),
]
HOOK = (0.30, 3.00, 'Who lasts 365 days?')
PHONE_PINGS = [9.35, 10.70, 19.55, 21.90, 25.0]
