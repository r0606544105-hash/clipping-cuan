"""Authored timeline for "Boss vs Manager vs Employee" (VERSUS series, comeback cut, 9:16, 60 fps).

No day counters.  Six chapters, each with a big header word:

  THEY LAUGHED.   the employee pitches an idea; the boss and the manager laugh at him.
  MORE WORK.      the manager dumps a pile of work on him; he does it AND his own project at night.
  99%...          tense: his project climbs to 99%, stalls ... and crashes.  Back to 0%.
  FIRED.          the boss fires him; rain; he sits at an empty desk with a box.
  ONE MORE TRY.   he lifts his head and starts again from zero: 97% ... stall ... 100%: LAUNCHED.
  LET THEM LAUGH. his money rockets while the boss's company value falls; he overtakes the boss,
                  the label flips FIRED -> FOUNDER -> BOSS and he leans back, feet on his own desk.
"""
import math

from drawing import clamp, mix
from rig import A, R, skeleton, smooth, ANKLE, SOLE

FPS, DURATION = 60, 36.0
ACTORS = ('boss', 'manager', 'employee')

SEGMENTS = [  # (start, end, name, header)
    (0.00, 6.00, 'b1', 'THEY LAUGHED.'),
    (6.35, 11.60, 'b2', 'MORE WORK.'),
    (11.95, 17.60, 'b3', '99%...'),
    (17.95, 23.00, 'b4', 'FIRED.'),
    (23.35, 28.80, 'b5', 'ONE MORE TRY.'),
    (29.15, DURATION, 'b6', 'LET THEM LAUGH.'),
]
CARDS = [(s1, n0, None) for (_, s1, _, _), (n0, _, _, _) in zip(SEGMENTS, SEGMENTS[1:])]


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    for c0, c1, _ in CARDS:
        if c0 <= t < c1:
            if t >= c1 - .10:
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
    s0, s1, _, _ = segment(t)
    return clamp(t, s0, s1) - s0


# --------------------------------------------------------- key moments
PITCH = (0.80, 4.40)          # employee holds his idea up
DUMP = 7.00                   # manager's pile lands on the employee's desk
STALL = 15.30                 # progress freezes at 99%
CRASH = 16.20                 # ... and crashes
FIRED_T = 18.40               # "You're fired."
LIFT = (23.90, 24.50)         # he lifts his head
RESTART = 24.50
STALL2 = (27.30, 27.95)       # 97% ... (silence) ...
LAUNCH = 28.20
PANIC = 30.70                 # the boss sees his value falling
LEAN_BACK_D = .8

# --------------------------------------------------------- office geometry (world units, floor SOLE = 827)
HIP = (175.0, 748.0)
DESK = (238.0, 740.0, 402.0)
KEY_NEAR, KEY_FAR = (255.0, 734.0), (264.0, 736.0)
FOOT_FLOOR, FOOT_FLOOR_FAR = (233.0, ANKLE), (223.0, ANKLE)
FOOT_DESK, FOOT_DESK_FAR = (300.0, 731.0), (290.0, 733.0)
CUP_REST = (40.0, 52.0)


def H(x, y):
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


def frozen(t):
    """Hands hovering over the keys, leaning in, not breathing."""
    p = typing(0.)
    p.update(torso=-70, head=26, hand=A(KEY_NEAR[0], KEY_NEAR[1] - 5), far=A(KEY_FAR[0], KEY_FAR[1] - 5))
    return p


def recline(t, sip=True, laugh=False):
    p = base_pose()
    p.update(torso=-108 + 1.2*math.sin(t*1.3), head=-4, foot=FOOT_DESK, farfoot=FOOT_DESK_FAR,
             fp=-18, ffp=-14, hb=1, fb=1, far=H(-30, -6))
    if laugh:
        p['hand'] = R(*CUP_REST)
        p['head'] = -12 + 5*abs(math.sin(t*9))
        p['torso'] = -108 + 3*abs(math.sin(t*9))
    elif sip:
        q = (t*0.29) % 1
        s = smooth(clamp((q - .55)/.12))*(1 - smooth(clamp((q - .85)/.12)))
        p['hand'] = (R(*CUP_REST), H(30, 14), s)
        p['head'] = p['head'] - 6*s
    else:
        p['hand'] = R(*CUP_REST)
    return p


def upright_point(t, phone=False, laugh=False):
    p = base_pose()
    p.update(torso=-86, head=6, hb=1, fb=1)
    p['far'] = H(-4, 12) if phone else R(30, 60)
    out = .5 + .5*math.sin(t*5.0)
    p['hand'] = (R(60, 46), R(90, 14), smooth(out)) if not laugh else R(88, 10)
    if laugh:
        p['head'] = -6 + 5*abs(math.sin(t*9))
        p['torso'] = -90 + 3*abs(math.sin(t*9))
        p['far'] = R(*CUP_REST)
    return p


def hands_on_head(t, shake=1.):
    p = base_pose()
    sh = 2.2*math.sin(t*38)*shake
    p.update(torso=-80 + sh*.3, head=18 + sh, hand=H(14, -22), far=H(-20, -18), hb=1, fb=1)
    return p


def slump(t):
    p = base_pose()
    p.update(torso=-62 + .8*math.sin(t*1.1), head=46, hand=A(262, 738), far=A(272, 739))
    return p


def cheer(t):
    p = typing(t)
    p.update(torso=-92, head=-12, hand=R(18, -92 + 4*math.sin(t*14)), far=R(4, -94 + 4*math.sin(t*14 + 1)),
             hb=1, fb=1)
    return p


def present(t):
    p = typing(t)
    p.update(torso=-84, head=0, hand=R(54, -66 + 2*math.sin(t*3)), far=R(44, 48), hb=1)
    return p


def blend(a, b, q):
    if q <= 0:
        return a
    if q >= 1:
        return b
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if k in ('hand', 'far'):
            va = va[1] if isinstance(va, tuple) and len(va) == 3 and isinstance(va[2], float) else va
            vb = vb[1] if isinstance(vb, tuple) and len(vb) == 3 and isinstance(vb[2], float) else vb
            out[k] = (va, vb, q) if va != vb else va
        elif k == 'facing':
            out[k] = va
        elif k in ('hb', 'fb', 'kb'):
            out[k] = va if q < .5 else vb
        elif isinstance(va, tuple):
            out[k] = tuple(mix(x, y, q) for x, y in zip(va, vb))
        else:
            out[k] = mix(va, vb, q)
    return out


def window_q(t, t0, t1, d=.25):
    """1 inside [t0, t1], easing in and out over d."""
    return smooth(clamp((t - t0)/d))*(1 - smooth(clamp((t - t1)/d)))


def employee_pose(t):
    n = seg_name(t)
    if n == 'b1':
        q = window_q(t, PITCH[0], PITCH[1])
        sad = smooth(clamp((t - PITCH[1])/.4))*(1 - smooth(clamp((t - 5.2)/.4)))
        p = blend(typing(t, .8), present(t), q)
        if sad > 0:
            s = typing(t, .4); s.update(head=44, torso=-70)
            p = blend(p, s, sad)
        return p
    if n == 'b2':
        p = typing(t, 1.3)
        dt = t - DUMP
        if 0 <= dt < .5:
            p['head'] = 22 - 14*math.sin(math.pi*dt/.5)
        return p
    if n == 'b3':
        if t < STALL:
            return typing(t, 1.6)
        if t < CRASH:
            return blend(typing(t, 1.6), frozen(t), smooth((t - STALL)/.2))
        return blend(frozen(t), hands_on_head(t, 1.), smooth((t - CRASH)/.25))
    if n == 'b4':
        return slump(t)
    if n == 'b5':
        if t < LIFT[0]:
            return slump(t)
        if t < RESTART:
            up = typing(t, .2); up.update(head=4, torso=-77)
            return blend(slump(t), up, smooth((t - LIFT[0])/(LIFT[1] - LIFT[0])))
        if STALL2[0] <= t < LAUNCH:
            return blend(typing(t, 1.8), frozen(t), smooth((t - STALL2[0])/.15))
        if t >= LAUNCH:
            return blend(frozen(t), cheer(t), smooth((t - LAUNCH)/.2))
        return typing(t, 1.8)
    # b6
    if OVERTAKE and t >= OVERTAKE + .3:
        return blend(typing(t, 1.), recline(t, sip=False), smooth((t - OVERTAKE - .3)/LEAN_BACK_D))
    return typing(t, 1.1)


def boss_pose(t):
    n = seg_name(t)
    if n == 'b1':
        return recline(t, laugh=t > 1.7)
    if n == 'b4':
        if t < 21.2:
            return blend(recline(t), upright_point(t), smooth((t - 17.95)/.3))
        return blend(upright_point(t), recline(t, laugh=True), smooth((t - 21.2)/.3))
    if n == 'b6':
        if t < PANIC:
            return recline(t)
        return blend(recline(t, sip=False), hands_on_head(t, .7), smooth((t - PANIC)/.3))
    return recline(t)


def manager_pose(t):
    n = seg_name(t)
    if n == 'b1':
        return upright_point(t, laugh=t > 2.6)
    if n == 'b2':
        p = upright_point(t, phone=True)
        if DUMP - .45 <= t < DUMP + .2:      # slams the pile down
            q = (t - DUMP + .45)/.65
            up = smooth(clamp(q/.6)); down = smooth(clamp((q - .6)/.2))
            p['hand'] = (R(40, -40), A(255, 738), down) if q >= .6 else (R(70, 30), R(40, -40), up)
            p['torso'] = -86 + 8*down
        return p
    if n == 'b4':
        return upright_point(t, laugh=True)
    if n == 'b6':
        if t < 31.6:
            return upright_point(t, phone=True)
        return blend(upright_point(t, phone=True), hands_on_head(t, .6), smooth((t - 31.6)/.3))
    return upright_point(t, phone=True)


def pose(actor, t):
    if actor == 'boss':
        return boss_pose(t)
    if actor == 'manager':
        return manager_pose(t)
    return employee_pose(t)


def body(actor, t):
    return skeleton(pose(actor, t), t)


# --------------------------------------------------------- counters
def progress(t):
    """Employee's project, percent (chapters b1..b5)."""
    n = seg_name(t)
    if n == 'b1':
        return 0
    if n == 'b2':
        return int(48*smooth(seg_t(t)/(11.6 - 6.35)))
    if n == 'b3':
        if t >= CRASH:
            return 0
        q = clamp((t - 11.95)/(STALL - 11.95))
        return int(48 + 51*(1 - (1 - q)**3))
    if n == 'b4':
        return 0
    if t < RESTART:
        return 0
    if t < STALL2[0]:
        q = (t - RESTART)/(STALL2[0] - RESTART)
        return int(97*q**1.4)
    if t < LAUNCH:
        return 97 + (t >= STALL2[1])*2
    return 100


E_K = 1.9


def money(actor, t):
    n = seg_name(t)
    u = t - 29.15
    if actor == 'boss':
        if n != 'b6':
            return int(2_400_000 + 900*t)
        top = 2_400_000 + 900*29.15
        return int(1_150_000 + (top - 1_150_000)*math.exp(-max(0, u - .6)/2.2))
    if actor == 'manager':
        if n != 'b6':
            return int(180_000 + 60*t)
        top = 180_000 + 60*29.15
        return int(top - 60_000*smooth(clamp((u - 2.2)/2.0)))
    if n != 'b6':
        return 0
    uu = max(0., u - .2)
    return int(1500*math.exp(E_K*min(uu, 3.9)) + 260_000*max(0., uu - 3.9))


def _overtake():
    t = 29.2
    while t < DURATION:
        if money('employee', t) > money('boss', t):
            return round(t, 3)
        t += 1/600
    return None


OVERTAKE = _overtake()


def count(actor, t):
    return money(actor, t)


def falling(actor, t):
    return actor in ('boss', 'manager') and seg_name(t) == 'b6' and t > 29.9


def count_events(actor):
    """Times when the counter visibly steps (number pops and ticks)."""
    ev = []
    if actor == 'employee':
        last = None
        t = 0.
        while t < 29.1:
            v = progress(t)
            if v != last:
                ev.append((t, v)); last = v
            t += 1/60
        t = 29.4; per = .30
        while t < DURATION - .3:
            ev.append((t, 0)); t += per; per = max(.07, per*.93)
    else:
        t = .4
        while t < DURATION:
            if card(t) is None:
                ev.append((t, 0))
            if seg_name(t) == 'b6' and actor == 'boss':
                t += .18
            else:
                t += .9 if actor == 'boss' else 1.3
    return sorted(ev)


# --------------------------------------------------------- labels, lanes, captions
LABEL_SWAPS = [(FIRED_T + .3, 'EMPLOYEE', 'FIRED'), (LAUNCH + 1.2, 'FIRED', 'FOUNDER')] + \
    ([(OVERTAKE, 'FOUNDER', 'BOSS')] if OVERTAKE else [])


def label(actor, t):
    if actor != 'employee':
        return actor.upper()
    text = 'EMPLOYEE'
    for tc, old, new in LABEL_SWAPS:
        if t >= tc:
            text = new
    return text


def night(actor, t):
    return actor == 'employee' and seg_name(t) in ('b2', 'b3', 'b5')


def rainy(actor, t):
    return actor == 'employee' and seg_name(t) == 'b4'


def tension(t):
    """0..1 red-pulse tension (the 99% crash, the second stall)."""
    a = window_q(t, 13.6, CRASH + .05, 1.2) if seg_name(t) == 'b3' else 0.
    b = window_q(t, STALL2[0] - .6, LAUNCH, .4) if seg_name(t) == 'b5' else 0.
    return max(a, b)


def lane_level(actor, t):
    if t < 1.0:
        k = ACTORS.index(actor)
        return smooth((t - .15 - .22*k)/.18)
    if actor != 'employee':
        n = seg_name(t)
        if n == 'b3':
            return 1 - .55*smooth((t - 13.4)/.6)
        if n == 'b5':
            return 1 - .55*smooth((t - 26.6)/.5)
        if n == 'b6' and OVERTAKE:
            return 1 - .35*smooth((t - OVERTAKE)/.6)
    return 1.


CAPTIONS = [  # (start, end, actor, text, colour key)
    (0.90, 5.90, 'employee', 'I have an idea!', 'white'),
    (1.70, 5.90, 'boss', 'You? HAHA!', 'accent'),
    (2.70, 5.90, 'manager', 'Back to work.', 'white'),
    (6.60, 11.50, 'manager', 'Finish ALL this. Tonight.', 'accent'),
    (7.60, 11.50, 'employee', 'Fine. And my project too.', 'white'),
    (8.60, 11.50, 'boss', 'Golf at 2.', 'white'),
    (12.30, STALL, 'employee', 'Almost there...', 'white'),
    (STALL + .1, CRASH, 'employee', 'Come on...', 'accent'),
    (CRASH + .15, 17.50, 'employee', 'CRASHED.', 'red'),
    (FIRED_T, 22.90, 'boss', "You're fired.", 'accent'),
    (19.40, 22.90, 'manager', 'Told you. HAHA!', 'white'),
    (20.40, 22.90, 'employee', 'Lost everything.', 'white'),
    (23.60, 26.60, 'manager', "He'll never make it.", 'white'),
    (LIFT[0] + .2, STALL2[0], 'employee', 'From zero. Again.', 'accent'),
    (STALL2[0] + .05, LAUNCH, 'employee', 'Please...', 'accent'),
    (LAUNCH + .05, 28.70, 'employee', 'LAUNCHED!', 'accent'),
    (29.60, 31.40, 'manager', 'Sir... his app is #1.', 'white'),
    (PANIC + .1, DURATION, 'boss', 'Buy his company!', 'red'),
    (32.10, DURATION, 'manager', 'They laughed.', 'accent'),
    ((OVERTAKE or 33.) + .4, DURATION, 'employee', 'Not for sale.', 'accent'),
]
HOOK = (0.30, 3.20, 'Boss vs Manager vs Employee')
ENDING = ((OVERTAKE or 33.) + 1.0, 'Who laughed at YOUR dream?')
