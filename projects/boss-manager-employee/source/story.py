"""Authored timeline for "Boss vs Manager vs Employee: 365 Days" (VERSUS 365 series, 9:16, 60 fps).

Three office lanes, three seated stickmen, one $ counter each.

  BOSS (gold)       feet on the desk, sipping coffee; his money grows on its own.
  MANAGER (violet)  phone at the ear, pointing, yelling "ASAP!", slamming the desk,
                    hands on his head at the deadline.  Busy, but his counter crawls.
  EMPLOYEE (cyan)   types 9 to 5 for $15 a burst; after 5 PM (night lane) he studies
                    on his own laptop, lands a first client on day 120, quits on day
                    240 (label: FOUNDER) and on day 365 his counter overtakes the boss
                    (label: BOSS) and he leans back, feet on his own desk.

Ending (one line per lane): "The boss owns it." / "The manager runs it." /
"The employee builds his own."  Header: "Build yours."
"""
import math

from drawing import clamp, mix
from rig import A, R, skeleton, smooth, ANKLE, SOLE

FPS, DURATION = 60, 32.0
ACTORS = ('boss', 'manager', 'employee')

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
            if t >= c1 - .16:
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


def seg_t(t):
    """Time inside the current segment, frozen while a card covers it."""
    s0, s1, name, _ = segment(t)
    return clamp(t, s0, s1) - s0


# --------------------------------------------------------- office geometry (world units, floor SOLE = 827)
HIP = (175.0, 748.0)              # seated hip
DESK = (238.0, 740.0, 402.0)      # x0, top y, x1
KEY_NEAR, KEY_FAR = (255.0, 734.0), (264.0, 736.0)
FOOT_FLOOR, FOOT_FLOOR_FAR = (233.0, ANKLE), (223.0, ANKLE)
FOOT_DESK, FOOT_DESK_FAR = (300.0, 731.0), (290.0, 733.0)
CUP_REST = (40.0, 52.0)           # near hand rel. shoulder: cup resting on the belly


def H(x, y):
    """Hand target relative to the head centre."""
    return ('head', (x, y))


def base_pose():
    return dict(hip=HIP, torso=-84, head=8, neck=0, hand=A(*KEY_NEAR), far=A(*KEY_FAR),
                foot=FOOT_FLOOR, farfoot=FOOT_FLOOR_FAR, fp=0, ffp=0, facing=1,
                hb=-1, fb=-1, kb=-1, slump=0)


def typing(t, speed=1.):
    p = base_pose()
    j = 1.6*math.sin(t*31*speed); k = 1.6*math.sin(t*31*speed + 2.1)
    p.update(torso=-75 + .6*math.sin(t*2.2), head=22, hand=A(KEY_NEAR[0], KEY_NEAR[1] - abs(j)),
             far=A(KEY_FAR[0], KEY_FAR[1] - abs(k)))
    return p


def recline(t, sip_phase=0., phone=False, look=0.):
    """Boss pose: leaning back, feet crossed on the desk, cup (or phone) in hand."""
    p = base_pose()
    p.update(torso=-108 + 1.2*math.sin(t*1.3), head=-4 + look, foot=FOOT_DESK, farfoot=FOOT_DESK_FAR,
             fp=-18, ffp=-14, kb=-1, hb=1, fb=1, far=H(-30, -6))
    if phone:
        p['hand'] = H(6, 12)
        p['head'] = -10 + 3*math.sin(t*7)          # laughing
    else:
        # sip every ~3.4 s
        q = (t*0.29 + sip_phase) % 1
        s = smooth(clamp((q - .55)/.12))*(1 - smooth(clamp((q - .85)/.12)))
        p['hand'] = (R(*CUP_REST), H(30, 14), s)
        p['head'] = p['head'] - 6*s
    return p


def manager_pose(t):
    name = seg_name(t); u = seg_t(t)
    p = base_pose()
    p.update(torso=-86, head=6, hb=1, fb=1)
    if name == 'd120':                                  # deadline panic: hands on the head
        sh = 2.2*math.sin(t*38)
        p.update(torso=-80 + sh*.3, head=18 + sh, hand=H(14, -22), far=H(-20, -18))
        return p
    point_out = .5 + .5*math.sin(t*5.0)
    p['far'] = H(-4, 12)                               # phone at the ear (far hand)
    p['hand'] = (R(60, 46), R(90, 14), smooth(point_out))
    if name == 'd30':                                   # slams the desk
        if 10.95 <= t < 11.40:
            q = (t - 10.95)/.45
            up = smooth(clamp(q/.5)); down = smooth(clamp((q - .5)/.18))
            p['hand'] = (R(40, -40), A(255, 738), down) if q >= .5 else (R(70, 30), R(40, -40), up)
            p['torso'] = -86 + 8*down
    if name == 'd240':
        p['torso'] = -80
        p['head'] = 14 + 3*math.sin(t*9)
    return p


# --------------------------------------------------------- employee beats
FIRST_CLIENT = 15.55
QUIT = 19.30
LEAN_BACK = (29.00, 29.70)


def employee_pose(t):
    name = seg_name(t)
    if name == 'd120' and FIRST_CLIENT <= t < FIRST_CLIENT + 1.4:      # both arms up
        q = smooth(clamp((t - FIRST_CLIENT)/.22))*(1 - smooth(clamp((t - FIRST_CLIENT - 1.15)/.25)))
        a = typing(t)
        p = dict(a)
        p['torso'] = mix(a['torso'], -92, q)
        p['head'] = mix(a['head'], -12, q)
        p['hand'] = (a['hand'], R(18, -92 + 4*math.sin(t*14)), q)
        p['far'] = (a['far'], R(4, -94 + 4*math.sin(t*14 + 1)), q)
        p['hb'] = p['fb'] = 1 if q > .5 else -1
        return p
    if name == 'd240' and QUIT <= t < QUIT + .9:                        # pushes the old laptop away
        q = smooth(clamp((t - QUIT)/.35))*(1 - smooth(clamp((t - QUIT - .55)/.35)))
        a = typing(t)
        p = dict(a)
        p['hand'] = (a['hand'], A(300, 734), q)
        p['torso'] = mix(a['torso'], -62, q)
        return p
    if name == 'd365' and t >= LEAN_BACK[0]:
        q = smooth((t - LEAN_BACK[0])/(LEAN_BACK[1] - LEAN_BACK[0]))
        a = typing(t, 1.4)
        b = recline(t, .2)
        b['hand'] = R(*CUP_REST)
        return blend(a, b, q)
    speed = {'d1': 1., 'd30': 1.2, 'd120': 1.25, 'd240': 1.5, 'd365': 1.6}[name]
    return typing(t, speed)


def blend(a, b, q):
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if k in ('hand', 'far'):
            out[k] = (va, vb, q) if va != vb else va
        elif k == 'facing':
            out[k] = va
        elif k in ('hb', 'fb', 'kb'):
            out[k] = va if q < .5 else vb
        elif isinstance(va, tuple):
            out[k] = tuple(mix(x, y, q) for x, y in zip(va, vb))
        else:
            out[k] = mix(va, vb, q)
    # nested blends are not allowed for hands: flatten (a,b,q) inputs to their end points
    for k in ('hand', 'far'):
        v = out[k]
        if isinstance(v, tuple) and len(v) == 3 and isinstance(v[0], tuple) and len(v[0]) == 3:
            out[k] = (v[0][1] if isinstance(v[0][0], tuple) else v[0], v[1], v[2])
    return out


def pose(actor, t):
    name = seg_name(t)
    if actor == 'boss':
        return recline(t, 0., phone=(name == 'd30'), look=(14 if name == 'd240' else 0))
    if actor == 'manager':
        return manager_pose(t)
    return employee_pose(t)


def body(actor, t):
    return skeleton(pose(actor, t), t)


# --------------------------------------------------------- money
BOSS_BASE = {'d1': 0, 'd30': 210000, 'd120': 840000, 'd240': 1680000, 'd365': 2550000}
MAN_BASE = {'d1': 0, 'd30': 28000, 'd120': 112000, 'd240': 224000, 'd365': 340000}
EMP_BASE = {'d1': 0, 'd30': 3600, 'd120': 14400, 'd240': 60000, 'd365': 900000}
EMP_GROWTH = math.log(3)/6.0
BURST = .9


def money(actor, t):
    s0, s1, name, _ = segment(t)
    u = seg_t(t)
    if actor == 'boss':
        return int(BOSS_BASE[name] + 900*u)
    if actor == 'manager':
        return int(MAN_BASE[name] + 120*u)
    if name in ('d1', 'd30', 'd120'):
        start = 1.0 if name == 'd1' else .4
        bursts = max(0, int((u - start)/BURST) + 1) if u >= start else 0
        v = EMP_BASE[name] + 15*bursts
        if name == 'd120' and s0 + u >= FIRST_CLIENT:
            v += 500
        return v
    if name == 'd240':
        return int(EMP_BASE[name] + (4000*(u - (QUIT - s0)) if s0 + u >= QUIT else 0))
    return int(EMP_BASE[name]*math.exp(EMP_GROWTH*u))


def _overtake():
    t = 24.6
    while t < DURATION:
        if money('employee', t) > money('boss', t):
            return t
        t += 1/600
    return None


OVERTAKE = _overtake()


def count(actor, t):
    return money(actor, t)


def count_events(actor):
    """Times when the counter visibly steps (tick sounds + number pops)."""
    ev = []
    if actor == 'employee':
        for s0, s1, name, _ in SEGMENTS:
            if name in ('d1', 'd30', 'd120'):
                start = s0 + (1.0 if name == 'd1' else .4)
                t = start
                while t < s1:
                    ev.append((t, money('employee', t)))
                    t += BURST
        ev.append((FIRST_CLIENT, money('employee', FIRST_CLIENT)))
        t = QUIT
        while t < 23.7:
            ev.append((t, 0)); t += .22
        t = 24.7; per = .30
        while t < DURATION - .3:
            ev.append((t, 0)); t += per; per = max(.07, per*.93)
    else:
        per = .55 if actor == 'boss' else 1.1
        for s0, s1, name, _ in SEGMENTS:
            t = s0 + .3
            while t < s1:
                ev.append((t, 0)); t += per
    return sorted(ev)


# --------------------------------------------------------- labels, lane looks, captions
def label(actor, t):
    if actor != 'employee':
        return actor.upper(), None
    name = seg_name(t)
    if name == 'd240':
        return ('FOUNDER', 'EMPLOYEE') if t >= QUIT + .35 else ('EMPLOYEE', None)
    if name == 'd365':
        return ('BOSS', 'FOUNDER') if OVERTAKE and t >= OVERTAKE else ('FOUNDER', None)
    return 'EMPLOYEE', None


def night(actor, t):
    """The employee's lane after 5 PM (days 30 and 120)."""
    return actor == 'employee' and seg_name(t) in ('d30', 'd120')


def lane_level(actor, t):
    if t < 1.0:
        k = ACTORS.index(actor)
        return smooth((t - .15 - .22*k)/.18)
    if seg_name(t) == 'd365' and OVERTAKE:
        q = smooth((t - OVERTAKE)/.6)
        return 1 - .35*q if actor != 'employee' else 1.
    return 1.


CAPTIONS = [  # (start, end, actor, text, colour key)
    (2.60, 7.90, 'boss', 'Coffee break.', 'white'),
    (3.40, 7.90, 'manager', 'ASAP!!', 'accent'),
    (4.60, 7.90, 'employee', '9 to 5, every day.', 'white'),
    (9.30, 12.80, 'employee', 'After 5 PM: learning.', 'accent'),
    (10.00, 12.80, 'boss', 'Golf at 2.', 'white'),
    (10.80, 12.80, 'manager', 'Another meeting.', 'white'),
    (14.30, FIRST_CLIENT - .05, 'employee', 'Still learning.', 'white'),
    (FIRST_CLIENT + .05, 18.00, 'employee', 'First client!', 'accent'),
    (14.80, 18.00, 'manager', 'Deadline!!', 'accent'),
    (16.00, 18.00, 'boss', 'Bonus for me.', 'white'),
    (QUIT, 23.60, 'employee', 'I quit.', 'accent'),
    (20.20, 23.60, 'manager', 'Who does the work now?', 'white'),
    (21.40, 23.60, 'boss', 'Where is he?', 'white'),
    (25.40, DURATION, 'boss', 'The boss owns it.', 'accent'),
    (26.90, DURATION, 'manager', 'The manager runs it.', 'accent'),
    (28.40, DURATION, 'employee', 'The employee builds his own.', 'accent'),
]
HOOK = (0.30, 3.00, "Who's rich after 365 days?")
ENDING = (OVERTAKE + .35 if OVERTAKE else 30.6, 'Build yours.')
BILLS = 16.00            # the boss throws his bonus in the air
SLAM = 11.20             # the manager slams the desk
PHONE_RINGS = [1.40, 9.10, 19.20]
