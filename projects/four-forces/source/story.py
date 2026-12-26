"""Authored timeline for "Motivation vs Ego vs Obsession vs Discipline" (VERSUS series, 9:16, 60 fps).

One cinematic world: 1,000 stone steps up a cliff to a gate, at night, a storm, then sunrise.
Four climbers (lane colours): MOTIVATION gold, EGO violet, OBSESSION red, DISCIPLINE cyan (the hero).

Edit time t is the film; action time a = act(t) equals t except in the cold open, which replays
Obsession's 99% moment.

  hook             CU Obsession one step from the top, 99%, "Almost there!!" ... he buckles.
  THE START.       bottom of the stairs; Motivation "LET'S GOOO!"; whip-tilt up the stairs; Ego mocks;
                   Obsession bolts; Discipline: "One step at a time."
  THE CLIMB.       fast side tracking on the sprinters; Ego filming himself; extreme wide crane
  THE STORM.       rain: Motivation sits "Not today..."; Ego's live has 0 viewers, he sits; Discipline keeps going
  99%...           crash zoom on Obsession at the top; he burns out and tumbles to the landing; silence
  ONE MORE STEP.   Discipline reaches him, offers a hand, climbs on; 99%: "One more step"
  DISCIPLINE WINS. sunrise at the gate; the other three look up; pull-out; "Which one are YOU?"
"""
import math
from bisect import bisect_right

from drawing import clamp, mix
from rig import A, R, H, skeleton, smooth, DEFAULTS

FPS, DURATION = 60, 38.0
ACTORS = ('mot', 'ego', 'obs', 'dis')
NAMES = {'mot': 'MOTIVATION', 'ego': 'EGO', 'obs': 'OBSESSION', 'dis': 'DISCIPLINE'}

HOOK_END = 1.80
HOOK_A0 = 18.30          # cold open: a = HOOK_A0 + t  (Obsession at 99%)


def act(t):
    return HOOK_A0 + t if t < HOOK_END else t


SEGMENTS = [
    (HOOK_END, 7.60, 'c1', 'THE START.'),
    (7.60, 12.60, 'c2', 'THE CLIMB.'),
    (12.60, 17.60, 'c3', 'THE STORM.'),
    (17.60, 23.60, 'c4', '99%...'),
    (23.60, 28.90, 'c5', 'ONE MORE STEP.'),
    (28.90, DURATION, 'c6', 'DISCIPLINE WINS.'),
]


def segment(a):
    for s in SEGMENTS:
        if s[0] <= a < s[1]:
            return s
    return SEGMENTS[0] if a < HOOK_END else SEGMENTS[-1]


def seg_name(a):
    return segment(a)[2]


# --------------------------------------------------------- world: the stairs
STEP_W, RISE = 105.0, 45.0
RISERS = [k*STEP_W - 4.5 for k in range(1, 51)] + [k*STEP_W - 4.5 for k in range(55, 65)]
LANDING = (50*STEP_W - 4.5, 55*STEP_W - 4.5)      # flat landing after riser 50
X_TOP = RISERS[-1]                                # top edge (6715.5)
Y_TOP = -RISE*len(RISERS)                         # -2700
X_START, X_GOAL = -150.0, X_TOP
X_GATE = X_TOP + 330
LIE_X = 5450.0
HELP_X = 5700.0
GRIP = (5590.0, -RISE*50 - 115)          # where their hands meet
STAND_H, RUN_H = 143.0, 136.0
STRIDE = 2*STEP_W                                 # feet land on tread centres


def gy(x):
    """Tread height under world x (stepped)."""
    return -RISE*bisect_right(RISERS, x)


def gr(x):
    """Smoothed stair line (hip path)."""
    i = bisect_right(RISERS, x)
    c = i
    if i < len(RISERS):
        c += clamp((x - RISERS[i] + 52.5)/STEP_W) if (x > RISERS[i] - 52.5) else 0
    if i > 0:
        c -= clamp((RISERS[i - 1] + 52.5 - x)/STEP_W) if (x < RISERS[i - 1] + 52.5) else 0
    return -RISE*c


def slope(x):
    return 0. if (x < -4 or LANDING[0] < x < LANDING[1] or x > X_TOP) else RISE/STEP_W


# --------------------------------------------------------- key moments (action time)
HYPE = 2.00
MOCK = 4.50
BOLT = {'mot': 5.70, 'obs': 5.95, 'ego': 6.60, 'dis': 7.20}
SIT_MOT = 13.40
DEAD_PHONE = 14.30
SIT_EGO = 15.00
STALL = 19.20
CRASH = 20.00
FALL_D = 1.00
LAND = CRASH + FALL_D
SILENCE = (LAND, 22.60)
LIGHTNING = [13.10, 16.40, 21.90]
HELP = (23.70, 25.20)
RUN2 = 25.20
STALL2 = (27.70, 28.90)
CREST = (28.90, 29.45)
STANDUP = (29.45, 29.95)
CHEER = 30.60
LOOKUP = {'mot': 32.75, 'ego': 32.95, 'obs': 33.55}
PULL = (34.30, 36.40)
FADE = (36.00, 36.50)
ENDING = (36.45, 'Which one are YOU?')
X_SUMMIT = X_TOP + 120
X_STALL2 = 6630.0

LINEUP = {'mot': -470.0, 'ego': -330.0, 'obs': -200.0, 'dis': -70.0}
SIT_X = {'mot': 2730.0, 'ego': 1890.0}

# (action time, world x) keys; a pair at one time is a jump hidden by a cut
KEYS = {
    'mot': [(0, LINEUP['mot']), (BOLT['mot'], LINEUP['mot']), (6.50, -120), (7.60, 380), (9.40, 1140),
            (12.60, 2560), (SIT_MOT - .2, SIT_X['mot']), (99, SIT_X['mot'])],
    'ego': [(0, LINEUP['ego']), (BOLT['ego'], LINEUP['ego']), (7.60, -80), (9.40, 600), (10.80, 950),
            (12.60, 1400), (14.20, 1800), (SIT_EGO - .3, SIT_X['ego']), (99, SIT_X['ego'])],
    'obs': [(0, LINEUP['obs']), (BOLT['obs'], LINEUP['obs']), (6.50, 60), (7.60, 620), (9.40, 1520),
            (10.80, 2200), (12.60, 3300), (17.60, 6540), (STALL, 6650), (CRASH, 6660), (99, 6660)],
    'dis': [(0, LINEUP['dis']), (BOLT['dis'], LINEUP['dis']), (7.60, -10), (9.40, 280), (10.80, 470),
            (12.60, 760), (15.60, 2700), (17.60, 3020), (22.60, 5380), (23.45, 5700), (RUN2, 5700),
            (26.50, 5900), (26.50001, 5900), (27.70, 6240), (27.70001, 6610), (28.90, X_STALL2),
            (CREST[1], X_SUMMIT - 50), (99, X_SUMMIT - 50)],
}


def pos(actor, a):
    ks = KEYS[actor]
    ts = [k[0] for k in ks]
    i = bisect_right(ts, a) - 1
    if i < 0:
        return ks[0][1]
    if i >= len(ks) - 1:
        return ks[-1][1]
    (t0, x0), (t1, x1) = ks[i], ks[i + 1]
    return mix(x0, x1, (a - t0)/(t1 - t0))


def moving(actor, a, dt=1/60):
    return abs(pos(actor, a + dt) - pos(actor, a)) > .05


def percent(actor, a):
    if seg_name(a) == 'c1' and a < BOLT[actor]:
        return 0
    x = pos(actor, a)
    if actor == 'obs':
        if a >= CRASH:
            lie = (LIE_X - X_START)/(X_GOAL - X_START)
            x = mix(6650, LIE_X, smooth((a - CRASH)/FALL_D))
    if actor == 'dis' and a >= CREST[0]:
        return 100
    return min(99, round(clamp((x - X_START)/(X_GOAL - X_START))*100))


# --------------------------------------------------------- poses
def base(**kw):
    p = dict(DEFAULTS)
    p.update(kw)
    return p


def stand_at(x, f=1, t=0., ys=None):
    ys = gy(x) if ys is None else ys
    b = 1.2*math.sin(t*2.1)
    return base(hip=(x, ys - STAND_H + b*.3), torso=-90, head=4, hand=R(8, 100), far=R(-6, 100),
                foot=(x + 12*f, ys - 9), farfoot=(x - 12*f, ys - 9), fp=0, ffp=0, facing=f,
                hb=1, fb=1, kb=-1)


def _reach(hip, pt, L=145.5):
    d = math.dist(hip, pt)
    if d > L:
        return (hip[0] + (pt[0] - hip[0])*L/d, hip[1] + (pt[1] - hip[1])*L/d)
    return pt


def run(x, t, tired=0., tremble=0., frantic=0.):
    """Side-view run up the stairs; feet land flat on the tread centres."""
    ph = x/STRIDE
    lift = mix(40, 10, tired)
    hip_h = mix(RUN_H, 138, tired)
    bob = mix(5, 2, tired)*math.cos(4*math.pi*ph)
    lean = mix(-78, -70, tired) - 4*(slope(x) > 0) - 6*frantic
    hip = (x, gr(x) - hip_h + bob)
    p = base(hip=hip, torso=lean, head=mix(6, 26, tired), facing=1, hb=-1, fb=-1, kb=-1)
    for key, pk, off in (('foot', 'fp', 0.), ('farfoot', 'ffp', .5)):
        u = (ph + off) % 1
        if u < .5:
            rx = mix(52.5, -52.5, u/.5); up = 0.
            fx = x + rx
            land = math.floor(ph + off)*STRIDE - off*STRIDE + 52.5      # the tread this foot is planted on
            fy = gy(land) - 9
        else:
            q = (u - .5)/.5
            rx = mix(-52.5, 52.5, smooth(q)); fx = x + rx
            a0, a1 = gy(x - 52.5), gy(x + 52.5)
            fy = mix(a0, a1, smooth(q)) - 9 - lift*math.sin(math.pi*q)
            up = 1
        if tremble:
            fx += tremble*1.5*math.sin(t*39 + off*7)
        p[key] = _reach(hip, (fx, fy))
        p[pk] = 0. if up == 0 else (10 if u > .75 else -10)
    sw = math.sin(2*math.pi*ph)
    amp = mix(1., .2, tired)*(1 + .5*frantic)
    def arm(s_):                                   # s_ = +1 hand forward, -1 hand back
        fx = mix(6, 40, (s_ + 1)/2); fy = mix(78, 40, (s_ + 1)/2)
        return R(mix(4, fx, amp), mix(92, fy - 14*frantic*max(0, s_), amp))
    p['hand'] = arm(-sw); p['far'] = arm(sw)
    p['hb'] = 1; p['fb'] = 1
    if tremble:
        p['head'] += tremble*2*math.sin(t*31)
    return p


def sit_step(x, t, phone=False, look=0., slump=0.):
    """Sitting on a step, feet on the tread below, facing right (up the stairs)."""
    y = gy(x)
    br = math.sin(t*1.6)
    p = base(hip=(x, y - 14), torso=-80 + 6*slump, head=8 + 30*slump + br, facing=1,
             foot=(x + 70, gy(x + 70) - 9), farfoot=(x + 58, gy(x + 58) - 9),
             hand=R(40, 70), far=R(30, 74), hb=1, fb=1, kb=-1)
    if gy(x + 70) < y:            # the next tread is higher: knees up
        p['foot'] = (x + 62, gy(x + 62) - 9); p['farfoot'] = (x + 50, gy(x + 50) - 9)
    if phone:
        p['hand'] = R(42, 42); p['far'] = R(34, 46); p['head'] = 30
    if look:
        p['head'] = mix(p['head'], -40, look); p['torso'] = mix(p['torso'], -96, look)
        if phone:
            p['hand'] = (R(42, 42), R(40, 72), look)
    return p


def lying(t, lift=0.):
    hx = LIE_X
    y = gy(hx)
    br = .8*math.sin(t*1.4)
    sh = (hx + 106.6, y - 23.3)
    return base(hip=(hx, y - 14), torso=-5 + br*.4, head=-10 - 22*lift, facing=1,
                hand=A(sh[0] + 22, y - 8), far=A(sh[0] - 30, y - 8),
                foot=(hx - 140, y - 9), farfoot=(hx - 130, y - 9), fp=-80, ffp=-80,
                hb=1, fb=1, kb=-1)


def rot(v, deg):
    a = math.radians(deg)
    return (v[0]*math.cos(a) - v[1]*math.sin(a), v[0]*math.sin(a) + v[1]*math.cos(a))


def falling(t, start):
    q = clamp((t - CRASH)/FALL_D)
    land = lying(t)
    hx = mix(start['hip'][0], land['hip'][0], smooth(q))
    hy = mix(start['hip'][1], land['hip'][1], q**1.3) - 80*math.sin(math.pi*min(1, q*1.25))
    tor = mix(-72, -365, smooth(q)**1.2)
    d = tor + 90
    f1 = rot((18, 128), d); f2 = rot((-14, 120), d)
    return base(hip=(hx, hy), torso=tor, head=-20, facing=1, hand=R(-18, -96), far=R(16, -98),
                foot=(hx + f1[0], hy + f1[1]), farfoot=(hx + f2[0], hy + f2[1]), fp=d, ffp=d,
                hb=1, fb=1, kb=-1)


def blend(a, b, q):
    if q <= 0:
        return a
    if q >= 1:
        return b
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if k in ('hand', 'far'):
            out[k] = (va, vb, q) if va != vb else va
        elif k in ('facing', 'hb', 'fb', 'kb'):
            out[k] = va if q < .5 else vb
        elif isinstance(va, tuple):
            out[k] = tuple(mix(x, y, q) for x, y in zip(va, vb))
        else:
            out[k] = mix(va, vb, q)
    return out


def relative_hands(p):
    s = skeleton(p, 0.)
    f = p['facing']
    p = dict(p)
    p['hand'] = R((s['hand'][0] - s['shoulder'][0])*f, s['hand'][1] - s['shoulder'][1])
    p['far'] = R((s['farhand'][0] - s['farshoulder'][0])*f, s['farhand'][1] - s['farshoulder'][1])
    return p


def hop(p, a, t0, d=.42, hgt=34.):
    q = clamp((a - t0)/d)
    if not 0 < q < 1:
        return p
    dy = -hgt*math.sin(math.pi*q)
    for k in ('hip', 'foot', 'farfoot'):
        p[k] = (p[k][0], p[k][1] + dy)
    return p


def to_run(st, rn, q):
    return blend(relative_hands(st), relative_hands(rn), q)


def mot_pose(a):
    x = pos('mot', a)
    if a < BOLT['mot']:
        p = stand_at(x, 1, a)
        if HYPE <= a < HYPE + 1.4:                      # hype: both fists up, little hops
            q = smooth((a - HYPE)/.2)*(1 - smooth((a - HYPE - 1.2)/.2))
            p['hand'] = (R(8, 100), R(26, -96), q); p['far'] = (R(-6, 100), R(-16, -98), q)
            p['head'] = 4 - 24*q
            hop(p, a, HYPE + .15, .35, 22); hop(p, a, HYPE + .6, .35, 22)
        return p
    if a < SIT_MOT - .2:
        rn = run(x, a, tired=smooth((a - 12.8)/.5)*.8)
        return to_run(stand_at(LINEUP['mot'], 1, a), rn, smooth((a - BOLT['mot'])/.25)) if a < BOLT['mot'] + .25 else rn
    sp = sit_step(x, a, phone=a > SIT_MOT + .8, look=smooth((a - LOOKUP['mot'])/.4), slump=1 - smooth((a - SIT_MOT - .8)/.4))
    if a < SIT_MOT + .3:
        return blend(relative_hands(run(x, SIT_MOT - .2, tired=.8)), relative_hands(sp), smooth((a - SIT_MOT + .2)/.5))
    return sp


def ego_pose(a):
    x = pos('ego', a)
    sel = H(34, 4)                                    # phone held out at arm's length, filming himself
    if a < BOLT['ego']:
        p = stand_at(x, -1 if MOCK - .3 < a < 5.7 else 1, a)
        p['hand'] = sel if a < MOCK - .3 or a > 5.7 else R(60, 10)
        if MOCK <= a < 5.6:
            b = abs(math.sin(a*9)); p['head'] = -14 + 6*b; p['torso'] = -96 + 4*b
            p['far'] = R(30, 60)
        return p
    if a < SIT_EGO - .3:
        tired = smooth((a - DEAD_PHONE)/.4)*.8
        rn = run(x, a, tired=tired)
        rn['hand'] = sel; rn['head'] = mix(-6, 24, tired)
        if a < BOLT['ego'] + .25:
            st = stand_at(LINEUP['ego'], 1, a); st['hand'] = sel
            return to_run(st, rn, smooth((a - BOLT['ego'])/.25))
        return rn
    sp = sit_step(x, a, phone=True, look=smooth((a - LOOKUP['ego'])/.4), slump=1.)
    if a < SIT_EGO + .2:
        rn = run(x, SIT_EGO - .3, tired=.8); rn['hand'] = sel
        return blend(relative_hands(rn), relative_hands(sp), smooth((a - SIT_EGO + .3)/.5))
    return sp


def obs_pose(a):
    x = pos('obs', a)
    if a < BOLT['obs']:
        p = stand_at(x, 1, a)
        j = math.sin(a*14)                            # bouncing on his toes, can't wait
        p['hip'] = (p['hip'][0], p['hip'][1] - 4 - 4*j)
        p['head'] = 10 + 4*j
        p['hand'] = R(20, 62); p['far'] = R(14, 66)
        return p
    if a < STALL:
        rn = run(x, a, frantic=1 - smooth((a - 17.6)/1.2)*.5, tired=smooth((a - 17.0)/.6)*.85)
        if a < BOLT['obs'] + .2:
            return to_run(stand_at(LINEUP['obs'], 1, a), rn, smooth((a - BOLT['obs'])/.2))
        return rn
    if a < CRASH:
        return run(x, a, tired=1., tremble=1.5)
    start = run(pos('obs', CRASH), CRASH, tired=1., tremble=1.5)
    if a < LAND:
        return falling(a, start)
    if a < HELP[1] - .3:
        p = lying(a, lift=smooth((a - HELP[0])/.5))
        g = smooth((a - HELP[0] - .25)/.4)
        p['hand'] = (p['hand'], A(*GRIP), g) if g > 0 else p['hand']
        return p
    sp = sit_step(LIE_X + 40, a, look=smooth((a - LOOKUP['obs'])/.45), slump=1 - smooth((a - 25.5)/.6))
    lp = lying(a, 1); lp['hand'] = A(*GRIP)
    return blend(relative_hands(lp), relative_hands(sp), smooth((a - HELP[1] + .3)/.6))


def dis_pose(a):
    x = pos('dis', a)
    n = seg_name(a)
    if a < BOLT['dis']:
        p = stand_at(x, 1, a)
        if a > 6.6:
            p['head'] = 4 - 10*smooth((a - 6.6)/.3)
        return p
    if n == 'c5' and a < RUN2:
        st = stand_at(HELP_X, -1, a)                  # turned back down the stairs to Obsession
        q = smooth((a - HELP[0])/.45)*(1 - smooth((a - HELP[1] + .3)/.3))
        st['torso'] = -90 + 45*q; st['head'] = 4 + 20*q
        full = dict(st); full['torso'] = -45; full['head'] = 24
        sh = skeleton(full, a)['shoulder']
        st['hand'] = (R(8, 100), R((GRIP[0] - sh[0])*-1, GRIP[1] - sh[1]), q)
        return st
    if n == 'c4' and a > 23.3:
        return to_run(run(x, a), stand_at(HELP_X, 1, a), smooth((a - 23.3)/.15))
    if n == 'c6' or a >= CREST[0]:
        if a < STANDUP[0]:
            return run(x, a, tired=1 - smooth((a - CREST[0])/.2))
        if a < STANDUP[1]:
            return blend(relative_hands(run(pos('dis', STANDUP[0] - 1e-3), STANDUP[0])),
                         stand_at(X_SUMMIT, 1, a), smooth((a - STANDUP[0])/.5))
        p = stand_at(X_SUMMIT, 1, a)
        if a >= CHEER:
            q = smooth((a - CHEER)/.25); w = math.sin(a*6)
            p['hand'] = (R(8, 100), R(22, -100 + 3*w), q); p['far'] = (R(-6, 100), R(-14, -100 - 3*w), q)
            p['head'] = -26*q; p['torso'] = -90 - 4*q
            hop(p, a, CHEER + .1)
        return p
    if n == 'c5' and a >= STALL2[0]:
        return run(x, a, tired=1., tremble=1.4)
    rn = run(x, a, tired=.15 + .1*(S_storm(a) > .5))
    if a < BOLT['dis'] + .3:
        return to_run(stand_at(LINEUP['dis'], 1, a), rn, smooth((a - BOLT['dis'])/.3))
    return rn


def S_storm(a):
    return storm(a)


POSES = {'mot': mot_pose, 'ego': ego_pose, 'obs': obs_pose, 'dis': dis_pose}


def pose(actor, a):
    return POSES[actor](a)


def body(actor, a):
    return skeleton(pose(actor, a), a)


def has_phone(actor, a):
    if actor == 'ego':
        return True
    if actor == 'mot':
        return a > SIT_MOT + .8
    return False


# --------------------------------------------------------- camera (edit time)
SHOTS = [
    (0.00, 1.80, 'hook_obs', 'CU'),
    (1.80, 3.40, 'start_wide', 'wide'),
    (3.40, 4.40, 'whip_up', 'whip-tilt'),
    (4.40, 5.50, 'ego_cu', 'MCU dutch'),
    (5.50, 6.50, 'bolt_whip', 'whip pan'),
    (6.50, 7.60, 'dis_cu', 'CU low'),
    (7.60, 9.40, 'race_track', 'fast side track'),
    (9.40, 10.80, 'ego_phone', 'MCU'),
    (10.80, 12.60, 'crane_wide', 'extreme wide'),
    (12.60, 14.20, 'storm_mot', 'medium low, dutch'),
    (14.20, 15.60, 'ego_dead', 'CU push'),
    (15.60, 17.60, 'dis_rain', 'low track, swaying'),
    (17.60, 19.20, 'crash_zoom', 'crash zoom'),
    (19.20, 20.00, 'obs_cu', 'ECU, rolling'),
    (20.00, 20.10, 'flash_foot', 'ECU flash'),
    (20.10, 20.20, 'flash_face', 'ECU flash'),
    (20.20, 21.00, 'fall', 'wide follow'),
    (21.00, 22.60, 'silence_cu', 'CU push (silence)'),
    (22.60, 23.60, 'dis_arrives', 'medium'),
    (23.60, 25.20, 'help_low', 'low two-shot'),
    (25.20, 26.50, 'run2_follow', 'medium track'),
    (26.50, 27.70, 'dawn_crane', 'extreme wide'),
    (27.70, 28.90, 'legs_cu2', 'CU push, rolling'),
    (28.90, 31.00, 'gate_wide', 'wide'),
    (31.00, 32.60, 'cheer_low', 'CU low'),
    (32.60, 33.45, 'others_up', 'MCU'),
    (33.45, 34.30, 'obs_up', 'MCU'),
    (34.30, DURATION, 'pull_out', 'pull-out'),
]


def shot(t):
    for i, s in enumerate(SHOTS):
        if s[0] <= t < s[1]:
            return i, s
    return len(SHOTS) - 1, SHOTS[-1]


def eo(q):
    q = clamp(q)
    return 1 - (1 - q)**2


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


WIDE_CAM = (3400.0, -1400.0, .085)


def head(actor, a):
    return body(actor, a)['head']


def at(actor, a, dy=-120):
    x = pos(actor, a)
    return x, gr(x) + dy


def camera(t):
    i, (t0, t1, name, _) = shot(t)
    q = (t - t0)/(t1 - t0)
    a = act(t)
    if name == 'hook_obs':
        hx, hy = head('obs', a)
        return (hx - 10, hy + 110, 1.5 + .5*eo(q), mix(-6, 4, smooth(q)))
    if name == 'start_wide':
        return (mix(-300, -250, q), -260, mix(.58, .64, eo(q)), 0.)
    if name == 'whip_up':
        w = smooth(clamp((t - t0)/.30))
        far = (X_TOP - 80, Y_TOP - 120 + 30*max(0, t - t0 - .3), .36 + .03*max(0, t - t0 - .3))
        z = 1/mix(1/.64, 1/far[2], w)
        return (mix(-250, far[0], w), mix(-260, far[1], w), z, 0.)
    if name == 'ego_cu':
        hx, hy = head('ego', a)
        return (hx + 20, hy + 90, mix(1.35, 1.55, eo(q)), mix(5, 2, q))
    if name == 'bolt_whip':
        w = smooth(clamp((t - t0 - .15)/.3))
        x0, y0 = at('mot', a); x1, y1 = at('obs', a)
        return (mix(-260, max(x0, x1) + 60, w), mix(-200, min(y0, y1) + 30, w), mix(.9, 1.05, w), mix(0, -4, w))
    if name == 'dis_cu':
        hx, hy = head('dis', a)
        return (hx + 10, hy + 75, mix(1.75, 2.0, eo(q)), -3.)
    if name == 'race_track':
        x, y = at('obs', a)
        return (x - 120, y + 40, mix(.70, .78, eo(q)), 3. + 1.5*math.sin(t*3))
    if name == 'ego_phone':
        hx, hy = head('ego', a)
        return (hx + 30, hy + 80, mix(1.30, 1.45, eo(q)), -2.5)
    if name == 'crane_wide':
        return (1400, -700 - 200*eo(q), mix(.17, .18, q), 0.)
    if name == 'storm_mot':
        x, y = at('mot', a)
        return (x + 40, y + 50, mix(.85, .98, eo(q)), -4.5)
    if name == 'ego_dead':
        hx, hy = head('ego', a)
        return (hx + 10, hy + 60, mix(1.4, 1.85, eo(q)), 2.)
    if name == 'dis_rain':
        x, y = at('dis', a)
        return (x + 60, y + 40, mix(.80, .90, eo(q)), 3.5*math.sin(t*1.6))
    if name == 'crash_zoom':
        x, y = at('obs', a)
        z = .45 if t - t0 < .25 else mix(.45, 1.35, smooth(clamp((t - t0 - .25)/.28))) + .1*eo(q)
        return (x + 30, y + 10, z, mix(0, 4, smooth(clamp((t - t0 - .25)/.3))))
    if name == 'obs_cu':
        hx, hy = head('obs', a)
        return (hx - 5, hy + 40, mix(2.0, 2.6, eo(q)), mix(4, -5, smooth(q)))
    if name == 'flash_foot':
        f = body('obs', a)['foot']
        return (f[0], f[1] - 10, 3.4, 4.)
    if name == 'flash_face':
        hx, hy = head('obs', a)
        return (hx, hy + 20, 3.0, -4.)
    if name == 'fall':
        lie = lying(a)['hip']
        st = (6590, gy(6650) - 120, .42)
        end = (lie[0] + 40, lie[1] - 90, .58)
        return (*lerp_cam(st, end, smooth(clamp((t - t0 + .05)/(t1 - t0 + .1)))), mix(-4, 0, q))
    if name == 'silence_cu':
        hx, hy = head('obs', a)
        return (hx - 30, hy + 30, mix(1.15, 1.75, eo(q)), 0.)
    if name == 'dis_arrives':
        return (mix(5420, 5480, q), gy(5450) - 150, mix(.62, .68, eo(q)), 0.)
    if name == 'help_low':
        return (mix(5560, 5580, q), gy(LIE_X) - 120, mix(1.00, 1.15, eo(q)), mix(4, 1, q))
    if name == 'run2_follow':
        x, y = at('dis', a)
        return (x + 80, y + 70, mix(.78, .86, eo(q)), -2.)
    if name == 'dawn_crane':
        x, y = at('dis', a)
        return (x + 260, y - 80 - 140*eo(q), mix(.30, .32, q), 0.)
    if name == 'legs_cu2':
        x, y = at('dis', a)
        return (x + 30, y + 30, mix(1.45, 2.1, eo(q)), mix(-5, 4, smooth(q)))
    hero = (X_SUMMIT + 40, Y_TOP - 150)
    if name == 'gate_wide':
        return (mix(X_SUMMIT - 20, X_SUMMIT + 20, q), Y_TOP - 150, mix(.56, .64, eo(q)), 0.)
    if name == 'cheer_low':
        hx, hy = head('dis', min(a, CHEER - .01))
        return (hx - 25, hy + 115, mix(1.20, 1.38, eo(q)), 3.)
    if name == 'others_up':
        hx, hy = head('mot', a)
        return (hx + 20, hy + 80, mix(1.25, 1.40, eo(q)), -2.)
    if name == 'obs_up':
        hx, hy = head('obs', a)
        return (hx + 20, hy + 80, mix(1.25, 1.40, eo(q)), 2.)
    qq = smooth((t - PULL[0])/(PULL[1] - PULL[0]))
    z = 1/mix(1/.62, 1/WIDE_CAM[2], qq)
    return (mix(hero[0], WIDE_CAM[0], qq), mix(hero[1], WIDE_CAM[1], qq), z, 0.)


def cam_velocity(t):
    dt = 1/60
    if shot(t)[0] != shot(t + dt)[0]:
        return 0., 0.
    a = camera(t); b = camera(t + dt)
    return (b[0] - a[0])*b[2], (b[1] - a[1])*b[2]


FAST = ('whip_up', 'bolt_whip', 'crash_zoom', 'pull_out', 'fall')


def whip_speed(t):
    name = shot(t)[1][2]
    if name not in FAST:
        return 0.
    vx, vy = cam_velocity(t)
    a = camera(t); b = camera(t + 1/60)
    zoom_v = abs(b[2] - a[2])*900 if name == 'crash_zoom' else 0
    return max(math.hypot(vx, vy), zoom_v)


# --------------------------------------------------------- moods and grade
def storm(a):
    n = seg_name(a)
    if n == 'c3':
        return smooth((a - 12.60)/1.0)
    if n == 'c4':
        return 1.
    if n == 'c5':
        return 1 - smooth((a - RUN2)/2.5)
    return 0.


def dawn(a):
    n = seg_name(a)
    if n == 'c5':
        return .45*smooth((a - 25.6)/2.4)
    if n == 'c6':
        return 1.
    return 0.


def tension(a):
    n = seg_name(a)
    if n == 'c4':
        return smooth((a - 17.8)/.5)*(1 - smooth((a - CRASH - .3)/.4))
    if n == 'c5':
        return smooth((a - STALL2[0] + .2)/.3)
    return 0.


def grade(t):
    if t < HOOK_END:
        return .80, .86
    if t < 12.60:
        return 1.12, 1.0
    if t < LAND:
        q = smooth((t - 12.60)/.8)
        return mix(1.12, .78, q), mix(1.0, .82, q)
    if t < 28.90:
        q = smooth((t - RUN2)/2.8)
        return mix(.42, .62, q), mix(.64, .76, q)
    b = 1 - smooth((t - FADE[0])/(FADE[1] - FADE[0]))
    return 1.12, b


# --------------------------------------------------------- text (edit time)
CAPTIONS = [
    (0.25, 1.55, 'Almost there!!'),
    (2.05, 3.25, "LET'S GOOO!"),
    (4.55, 5.40, 'You? Too slow|lol'),
    (5.55, 6.40, "I'll never|stop"),
    (6.75, 7.50, 'One step|at a time'),
    (7.85, 9.30, 'Fastest wins!'),
    (9.55, 10.70, 'Look at me!'),
    (12.85, 14.10, 'Not today...'),
    (14.45, 15.50, "Nobody's|watching?"),
    (15.85, 17.40, 'Keep going'),
    (17.90, 19.10, 'Almost there!!'),
    (19.30, 19.95, "I can't..."),
    (20.22, 20.95, 'NO!!'),
    (23.95, 25.05, 'Get up'),
    (27.85, 28.80, 'One more step'),
    (31.00, 32.50, 'Every single|day'),
    (32.70, 33.40, 'Wait...'),
    (33.55, 34.25, 'Discipline|won?!'),
]
LABELS = [
    (0.15, 1.65, '99%', 'red'),
    (1.84, 3.25, '2 HOURS EARLIER', 'yellow'),
    (3.55, 4.35, '1,000 STEPS', 'blue'),
    (14.30, 15.55, 'LIVE · 0 VIEWERS', 'blue'),
    (17.75, 19.15, '99%', 'red'),
    (27.75, 28.85, '99%', 'red'),
    (29.60, 30.85, 'SUNRISE', 'yellow'),
]
CARD_HITS = [s[0] for s in SEGMENTS]


def viewers(a):
    """Ego's live audience: big at the start, gone in the storm."""
    if a < 4.0:
        return 1240
    if a < 12.6:
        return int(1240 - (a - 4.0)*60)
    if a < DEAD_PHONE:
        return max(0, int(724*(1 - smooth((a - 12.6)/(DEAD_PHONE - 12.6 - .1)))))
    return 0


COMMENTS = [(4.6, 'lol W'), (5.0, 'GOAT'), (9.5, 'go go go'), (9.9, 'so fast'), (10.3, 'king'),
            (13.0, 'boring'), (13.4, 'bye'), (13.8, 'left')]
