"""Authored timeline for "Everyone at 6 AM vs Me" (VERSUS comeback series, 9:16, 60 fps).

One cinematic world: a sleeping city before dawn.  A cut-away bedroom at street level (two
roommates in bunk beds), the street, a long hill road with a plateau and a bus stop under a
streetlight, a last steep stretch and the hilltop "SUNRISE POINT".

Two clocks.  Edit time t is the film.  Action time a = act(t) equals t except in the cold open,
which replays the 99% moment of the first run.

  hook            CU: legs shaking 10 m from the top, 99% ... the foot slips.  "4:30 AM"
  THEY LAUGHED.   bedroom wide; "I'm running to the top"; whip to the hill; roommates laugh; "Watch me."
  THE RUN.        side tracking; roommates laughing at their phones; extreme wide crane over the city
  99%...          rain; CU legs at the top; slip (two 6-frame flash shots); tumble; 1.6 s of total silence
  ROCK BOTTOM.    desaturated; phone lights "lol come home"; extreme wide in the rain; "...no."
  ONE MORE TRY.   gets up (low angle); runs; dawn crane; CU legs at the top again: "Please..."
  I WOKE UP.      colour back on the cut: sunrise, "6:00 AM", photo, arms up; roommates get his photo.
"""
import math

from drawing import clamp, mix
from rig import A, R, H, skeleton, smooth, DEFAULTS

FPS, DURATION = 60, 38.0
ACTORS = ('friend1', 'friend2', 'me')

HOOK_END = 1.80
HOOK_A0 = 14.30          # cold open: a = HOOK_A0 + t


def act(t):
    return HOOK_A0 + t if t < HOOK_END else t


SEGMENTS = [  # action time (start, end, name, header)
    (HOOK_END, 7.60, 'c1', 'THEY LAUGHED.'),
    (7.60, 12.60, 'c2', 'THE RUN.'),
    (12.60, 18.60, 'c3', '99%...'),
    (18.60, 23.60, 'c4', 'ROCK BOTTOM.'),
    (23.60, 28.90, 'c5', 'ONE MORE TRY.'),
    (28.90, DURATION, 'c6', 'I WOKE UP.'),
]


def segment(a):
    for s in SEGMENTS:
        if s[0] <= a < s[1]:
            return s
    return SEGMENTS[0] if a < HOOK_END else SEGMENTS[-1]


def seg_name(a):
    return segment(a)[2]


# --------------------------------------------------------- world (y up is negative)
X0 = 150.0               # the hill road starts
S1 = .30                 # first slope
XP0, XP1 = 3950.0, 4450.0  # plateau (bus stop, streetlight)
YP = -(XP0 - X0)*S1      # plateau height (-1140)
S2 = .40                 # last steep stretch
X_TOP = 5050.0
Y_TOP = YP - (X_TOP - XP1)*S2   # hilltop height (-1380)
X_START = -60.0          # the hero's front door step
X_STALL = 5010.0         # 99%: ten metres short of the top
LIE_X = 4230.0           # where the tumble ends (plateau)
STAND_H = 143.0          # hip height when standing
RUN_H = 136.0            # hip height when running
STRIDE = 210.0           # world units per full run cycle

ROOM = (-700.0, -150.0)  # cut-away two-storey house, street level
FLOOR2 = -330.0          # upper floor level
ROOF = -660.0
BED = (-645.0, -315.0)   # bed x range (both rooms)
BED_Y = {'friend2': -52.0, 'friend1': FLOOR2 - 52.0}   # mattress tops (ground floor, upper floor)
FRIEND_X = {'friend1': -560.0, 'friend2': -560.0}


def gy(x):
    """Road surface height at world x."""
    if x < X0:
        return 0.
    if x < XP0:
        return -(x - X0)*S1
    if x < XP1:
        return YP
    if x < X_TOP:
        return YP - (x - XP1)*S2
    return Y_TOP


def slope(x):
    if X0 <= x < XP0:
        return S1
    if XP1 <= x < X_TOP:
        return S2
    return 0.


# --------------------------------------------------------- key moments (action time)
POINT = (2.05, 3.45)
LAUGH = {'friend1': 4.85, 'friend2': 5.55}
TURN = 7.00
RUN0 = 7.60
FRIENDS2 = (9.90, 11.10)
STALL = 14.40
CRASH = 16.00
FALL_D = 1.00
LAND = CRASH + FALL_D
SILENCE = (LAND, 18.60)
LIGHTNING = [13.30, 20.20, 22.70]
PINGS = [19.00, 19.90]
GETUP = (23.60, 24.70)
RUN2 = 25.20
JUMP2 = 26.50
STALL2 = (27.70, 28.90)
CREST = (28.90, 29.45)
STANDUP = (29.45, 29.95)
PHOTO = 30.40
CHEER = 31.10
PHOTO_PING = 32.70
LOOKUP = {'friend1': 32.85, 'friend2': 33.15}
PULL = (34.30, 36.40)
FADE = (36.00, 36.50)
ENDING = (36.45, 'What would YOU wake up for?')
X_SUMMIT = X_TOP + 110


def run_x(a):
    """Distance along the road (world x of the hip) while running."""
    n = seg_name(a)
    if n == 'c2':
        if a < FRIENDS2[0]:
            q = a - RUN0
            return X_START + 260*max(0., q)
        if a < FRIENDS2[1]:
            q = (a - FRIENDS2[0])/(FRIENDS2[1] - FRIENDS2[0])
            return 538 + (2300 - 538)*smooth(q)
        return 2300 + 250*(a - FRIENDS2[1])
    if n == 'c3':
        if a < STALL:
            q = (a - 12.60)/(STALL - 12.60)
            return 4560 + (X_STALL - 4560)*(1 - (1 - q)**1.8)
        if a < CRASH:
            return X_STALL + 6*math.sin((a - STALL)*1.3)
        return X_STALL
    if n == 'c5':
        if a < RUN2:
            return LIE_X + 30
        if a < JUMP2:
            return LIE_X + 30 + 230*(a - RUN2)
        if a < STALL2[0]:
            q = (a - JUMP2)/(STALL2[0] - JUMP2)
            return 4620 + (X_STALL - 4620)*(1 - (1 - q)**1.6)
        return X_STALL + 5*math.sin((a - STALL2[0])*1.6)
    if n == 'c6' and a < STANDUP[0]:
        return X_STALL + (X_SUMMIT - 40 - X_STALL)*smooth((a - CREST[0])/(CREST[1] - CREST[0]))
    return X_START


def percent(a):
    n = seg_name(a)
    if n == 'c1':
        return 0
    span = X_TOP - X_START
    lie = round((LIE_X - X_START)/span*100)
    if n == 'c3' and a >= CRASH:
        return round(mix(99, lie, smooth((a - CRASH)/FALL_D)))
    if n == 'c4' or (n == 'c5' and a < RUN2):
        return lie
    if n == 'c6':
        return 100
    return int(clamp((run_x(a) - X_START)/span, 0, .99)*100)


# --------------------------------------------------------- poses
def base(**kw):
    p = dict(DEFAULTS)
    p.update(kw)
    return p


def stand_at(x, ys, f=1, t=0.):
    b = 1.2*math.sin(t*2.1)
    return base(hip=(x, ys - STAND_H + b*.3), torso=-90, head=4, hand=R(8, 100), far=R(-6, 100),
                foot=(x + 12*f, ys - 9), farfoot=(x - 12*f, ys - 9), fp=0, ffp=0, facing=f,
                hb=1, fb=1, kb=-1)


def _reach(hip, pt, L=145.5):
    d = math.dist(hip, pt)
    if d > L:
        return (hip[0] + (pt[0] - hip[0])*L/d, hip[1] + (pt[1] - hip[1])*L/d)
    return pt


def run(x, t, tired=0., tremble=0.):
    """Side-view run cycle up the road (facing right).  tired 1 = a staggering, shaking walk."""
    stride = mix(STRIDE, 80, tired)
    ph = x/stride
    lift = mix(34, 6, tired)
    hip_h = mix(RUN_H, 136, tired)
    bob = mix(5, 2, tired)*math.cos(4*math.pi*ph)
    lean = mix(-80, -72, tired) - 6*slope(x)
    hip = (x, gy(x) - hip_h + bob)
    p = base(hip=hip, torso=lean, head=mix(6, 26, tired), facing=1, hb=-1, fb=-1, kb=-1)
    reach_f, reach_b = mix(48, 22, tired), mix(-58, -26, tired)
    for key, pk, off in (('foot', 'fp', 0.), ('farfoot', 'ffp', .5)):
        u = (ph + off) % 1
        if u < .5:
            rx = mix(reach_f, reach_b, u/.5); up = 0.
        else:
            q = (u - .5)/.5
            rx = mix(reach_b, reach_f, smooth(q)); up = lift*math.sin(math.pi*q)
        fx = x + rx
        sl = math.degrees(math.atan(slope(fx)))
        fy = gy(fx) - 9 - up
        if tremble:
            fx += tremble*1.5*math.sin(t*39 + off*7)
        p[key] = _reach(hip, (fx, fy))
        p[pk] = -sl if up < 1 else -sl + (12 if u > .75 else -10)*min(1, up/10)
    sw = math.sin(2*math.pi*ph)
    amp = mix(36, 6, tired)
    p['hand'] = R(mix(-2, 6, tired) + amp*sw, mix(66, 96, tired) - mix(12, 0, tired)*sw)
    p['far'] = R(mix(-2, 4, tired) - amp*sw, mix(66, 96, tired) + mix(12, 0, tired)*sw)
    if tremble:
        p['head'] += tremble*2*math.sin(t*31)
    return p


def in_bed(actor, t, up=0., laugh=False, phone=False, look=0.):
    """Lying in bed, head on the pillow at the wall (up 0), or sitting up facing the room (up 1)."""
    y = BED_Y[actor]
    x = FRIEND_X[actor]
    br = .8*math.sin(t*1.4 + (actor == 'friend1'))
    lie = base(hip=(x + 90, y - 14), torso=-178 + br*.4, head=-6, facing=1,
               hand=R(50, 12), far=R(40, 6),
               foot=(x + 200, y - 9), farfoot=(x + 192, y - 9), fp=-80, ffp=-80, hb=1, fb=1, kb=1)
    sit = base(hip=(x + 40, y - 12), torso=-84, head=6, facing=1, foot=(x + 165, y - 9), farfoot=(x + 157, y - 9),
               fp=-70, ffp=-70, hb=1, fb=1, kb=1, hand=R(44, 50), far=R(36, 54))
    if phone:
        sit['hand'] = R(42, 42); sit['far'] = R(34, 46); sit['head'] = 30
    if laugh:
        b = abs(math.sin(t*9))
        sit['head'] = -14 + 6*b; sit['torso'] = -96 + 4*b
        sit['far'] = R(30, 60)
        if actor == 'friend1' and not phone:
            sit['hand'] = R(92, -12)          # points at the hero
    if look:
        sit['head'] = mix(sit['head'], 18, look)
    if up <= 0:
        return lie
    if up >= 1:
        return sit
    return blend(relative_hands(lie), relative_hands(sit), up)


def lying(t, lift=0.):
    hx = LIE_X
    br = .8*math.sin(t*1.4)
    sh = (hx + 106.6, YP - 23.3)
    return base(hip=(hx, YP - 14), torso=-5 + br*.4, head=-10 - 22*lift, facing=1,
                hand=A(sh[0] + 22, YP - 8), far=A(sh[0] - 30, YP - 8),
                foot=(hx - 140, YP - 9), farfoot=(hx - 130, YP - 9), fp=-80, ffp=-80,
                hb=1, fb=1, kb=-1)


def kneel(t):
    hx = LIE_X + 40
    return base(hip=(hx, YP - 84), torso=-80, head=30, facing=1, hand=R(44, 64), far=R(20, 80),
                foot=(hx + 46, YP - 9), farfoot=(hx - 70, YP - 9), fp=0, ffp=-40,
                hb=1, fb=1, kb=-1)


def rot(v, deg):
    a = math.radians(deg)
    return (v[0]*math.cos(a) - v[1]*math.sin(a), v[0]*math.sin(a) + v[1]*math.cos(a))


def falling(t, start):
    """The foot slips: a backward tumble down the steep stretch onto the plateau."""
    q = clamp((t - CRASH)/FALL_D)
    land = lying(t)
    hx = mix(start['hip'][0], land['hip'][0], smooth(q))
    hy = mix(start['hip'][1], land['hip'][1], q**1.4) - 70*math.sin(math.pi*min(1, q*1.3))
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
        elif k == 'facing':
            out[k] = va if q < .5 else vb
        elif k in ('hb', 'fb', 'kb'):
            out[k] = va if q < .5 else vb
        elif isinstance(va, tuple):
            out[k] = tuple(mix(x, y, q) for x, y in zip(va, vb))
        else:
            out[k] = mix(va, vb, q)
    return out


def relative_hands(p):
    """Same pose with both hands re-expressed relative to their shoulders (reach-safe to blend)."""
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


def summit_stand(t):
    return stand_at(X_SUMMIT, Y_TOP, 1, t)


def me_pose(a):
    n = seg_name(a)
    if n == 'c1':
        f = -1 if a < TURN else 1
        p = stand_at(X_START, 0, f, a)
        if POINT[0] <= a < POINT[1] + .3:            # points up the hill (behind him, to the right)
            q = smooth((a - POINT[0])/.25)*(1 - smooth((a - POINT[1])/.3))
            p['far'] = (R(-6, 100), R(-96, -34), q)
            p['head'] = 4 - 30*q
        elif LAUGH['friend1'] <= a < TURN:
            p['head'] = 4 + 20*smooth((a - LAUGH['friend1'])/.5)
            q = smooth((a - 6.2)/.3)
            p['hand'] = (R(8, 100), R(14, 92), q)
        if a >= TURN:
            p['head'] = -12*smooth((a - TURN)/.3)
        return p
    if n == 'c2':
        x = run_x(a)
        p = run(x, a)
        if a < RUN0 + .35:                            # the first push-off out of the stance
            st = stand_at(X_START, 0, 1, a)
            p = blend(relative_hands(st), relative_hands(p), smooth((a - RUN0)/.35))
        return p
    if n == 'c3':
        if a < STALL:
            return run(run_x(a), a, tired=smooth((a - 13.4)/1.0)*.7)
        start = run(run_x(CRASH), CRASH, tired=1., tremble=1.)
        if a < CRASH:
            return run(run_x(a), a, tired=1., tremble=1.)
        if a < LAND:
            return falling(a, start)
        return lying(a)
    if n == 'c4':
        return lying(a, lift=smooth((a - 22.9)/.5))
    if n == 'c5':
        st = stand_at(LIE_X + 30, YP, 1, a)
        st['head'] = -16
        if a < 24.05:
            return blend(lying(a, lift=1), kneel(a), smooth((a - GETUP[0])/.4))
        if a < GETUP[1]:
            return blend(kneel(a), st, smooth((a - 24.05)/.6))
        if a < RUN2:
            return st
        if a < RUN2 + .3:
            return blend(relative_hands(st), relative_hands(run(run_x(a), a)), smooth((a - RUN2)/.3))
        if a < STALL2[0]:
            return run(run_x(a), a, tired=smooth((a - 27.0)/.6)*.6)
        return run(run_x(a), a, tired=1., tremble=1.4)
    # c6
    if a < STANDUP[0]:
        return run(run_x(a), a, tired=1 - smooth((a - CREST[0])/.2))
    if a < STANDUP[1]:
        return blend(relative_hands(run(run_x(STANDUP[0] - 1e-3), STANDUP[0])), summit_stand(a),
                     smooth((a - STANDUP[0])/.5))
    p = summit_stand(a)
    if a < CHEER:
        q = smooth((a - (PHOTO - .45))/.35)*(1 - smooth((a - (CHEER - .25))/.25))
        p['hand'] = (R(8, 100), R(46, -10), q)       # holds the phone up to the sunrise
        p['head'] = 4 - 10*q
    else:
        q = smooth((a - CHEER)/.25)
        w = math.sin(a*6)
        p['hand'] = (R(8, 100), R(22, -100 + 3*w), q)
        p['far'] = (R(-6, 100), R(-14, -100 - 3*w), q)
        p['head'] = -26*q
        p['torso'] = -90 - 4*q
        hop(p, a, CHEER + .1)
    return p


def friend_pose(actor, a):
    n = seg_name(a)
    if n == 'c1':
        up = smooth((a - (1.9 if actor == 'friend1' else 2.2))/.5)
        return in_bed(actor, a, up=up, laugh=a > LAUGH[actor], look=0.)
    if n == 'c2':
        return in_bed(actor, a, up=1., phone=True, laugh=a > FRIENDS2[0] + (.25 if actor == 'friend2' else 0))
    if n == 'c6':
        up = smooth((a - LOOKUP[actor])/.45)
        p = in_bed(actor, a, up=up, phone=True, look=smooth((a - LOOKUP[actor] - .3)/.4))
        return p
    if n in ('c3', 'c4') and a < 20.6:
        return in_bed(actor, a, up=1., phone=True, laugh=PINGS[0] - .1 < a < 21.2)
    if n == 'c4':
        return in_bed(actor, a, up=1 - smooth((a - 20.6)/.6), phone=True)
    return in_bed(actor, a, up=0.)


def has_phone(actor, a):
    n = seg_name(a)
    if actor == 'me':
        return n == 'c6' and PHOTO - .3 <= a < CHEER
    if n in ('c2', 'c3'):
        return True
    if n == 'c4':
        return a < 21.0
    if n == 'c6':
        return a >= PHOTO_PING - .05
    return False


def pose(actor, a):
    return me_pose(a) if actor == 'me' else friend_pose(actor, a)


def body(actor, a):
    return skeleton(pose(actor, a), a)


# --------------------------------------------------------- camera (edit time)
# camera(t) -> (cx, cy, z, roll): world point (cx, cy) lands on stage (270, 520) at zoom z, frame rolled
SHOTS = [  # (start, end, name, size)
    (0.00, 1.80, 'hook_legs', 'CU'),
    (1.80, 3.55, 'room_wide', 'wide'),
    (3.55, 4.80, 'whip_hill', 'whip'),
    (4.80, 6.60, 'friends_laugh', 'MCU'),
    (6.60, 7.60, 'hero_cu', 'CU low'),
    (7.60, 9.90, 'run_follow', 'medium side'),
    (9.90, 11.10, 'friends_phone', 'CU'),
    (11.10, 12.60, 'crane_wide', 'extreme wide'),
    (12.60, 14.40, 'storm_low', 'medium low, dutch'),
    (14.40, 16.00, 'legs_cu', 'CU push'),
    (16.00, 16.10, 'flash_foot', 'ECU flash'),
    (16.10, 16.20, 'flash_face', 'ECU flash'),
    (16.20, 17.00, 'fall', 'wide follow'),
    (17.00, 18.60, 'silence_cu', 'CU push (silence)'),
    (18.60, 21.00, 'phone_side', 'medium'),
    (21.00, 23.60, 'plateau_wide', 'extreme wide'),
    (23.60, 25.20, 'getup_low', 'CU low'),
    (25.20, 26.50, 'run2_follow', 'medium'),
    (26.50, 27.70, 'dawn_crane', 'extreme wide'),
    (27.70, 28.90, 'legs_cu2', 'CU push'),
    (28.90, 31.00, 'summit_wide', 'wide'),
    (31.00, 32.60, 'cheer_low', 'CU low'),
    (32.60, 34.30, 'friends_up', 'MCU'),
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


WIDE_CAM = (2300.0, -900.0, .095)
ROOM_C = (-400.0, -150.0)
BUNK_C = (-470.0, -170.0)


def head(a):
    return body('me', a)['head']


def camera(t):
    i, (t0, t1, name, _) = shot(t)
    q = (t - t0)/(t1 - t0)
    a = act(t)
    if name == 'hook_legs':
        hx, hy = head(a)
        return (hx - 10, hy + 120, 1.55 + .45*eo(q), -3.)
    if name == 'room_wide':
        return (mix(-360, -330, q), -320, mix(.58, .63, eo(q)), 0.)
    if name == 'whip_hill':
        w = smooth(clamp((t - t0)/.32))
        far = (X_TOP - 40, Y_TOP - 140 + 30*max(0, t - t0 - .3), .40 + .03*max(0, t - t0 - .3))
        z = 1/mix(1/.63, 1/far[2], w)
        return (mix(-330, far[0], w), mix(-320, far[1], w), z, 0.)
    if name == 'friends_laugh':
        return (mix(-450, -430, q), -300, mix(.88, .98, eo(q)), 2.5)
    if name == 'hero_cu':
        hx, hy = head(a)
        return (hx + 10, hy + 75, mix(1.75, 1.95, eo(q)), -3.)
    if name == 'run_follow':
        x = run_x(a)
        return (x + 90, gy(x) - 30, mix(.92, 1.0, eo(q)), 1.5)
    if name == 'friends_phone':
        return (mix(-430, -450, q), -290, mix(1.02, 1.14, eo(q)), -2.5)
    if name == 'crane_wide':
        x = run_x(a)
        return (x + 300, gy(x) - 250 - 180*eo(q), mix(.24, .26, q), 0.)
    if name == 'storm_low':
        x = run_x(a)
        return (x + 40, gy(x) - 70, mix(.80, .92, eo(q)), -3.5)
    if name in ('legs_cu', 'legs_cu2'):
        x = run_x(a)
        return (x + 30, gy(x) - 90, mix(1.45, 2.1, eo(q)), 3. if name == 'legs_cu' else -3.)
    if name == 'flash_foot':
        f = body('me', a)['foot']
        return (f[0], f[1] - 10, 3.4, 4.)
    if name == 'flash_face':
        hx, hy = head(a)
        return (hx, hy + 20, 3.0, -4.)
    if name == 'fall':
        lie = lying(a)['hip']
        st = (X_STALL - 60, gy(X_STALL) - 120, .50)
        end = (lie[0] + 40, lie[1] - 90, .62)
        return (*lerp_cam(st, end, smooth(clamp((t - t0 + .05)/(t1 - t0 + .1)))), mix(-3, 0, q))
    if name == 'silence_cu':
        hx, hy = head(a)
        return (hx - 30, hy + 30, mix(1.15, 1.75, eo(q)), 0.)
    if name == 'phone_side':
        return (LIE_X + mix(20, 60, q), YP - 70, mix(.85, .92, eo(q)), 0.)
    if name == 'plateau_wide':
        return (mix(4150, 4190, q), mix(YP - 300, YP - 280, q), mix(.30, .36, eo(q)), 0.)
    if name == 'getup_low':
        return (LIE_X + 50, YP - 70, mix(1.10, 1.25, eo(q)), 3.)
    if name == 'run2_follow':
        x = run_x(a)
        return (x + 80, gy(x) - 30, mix(.78, .86, eo(q)), -2.)
    if name == 'dawn_crane':
        x = run_x(a)
        return (x + 260, gy(x) - 160 - 140*eo(q), mix(.30, .32, q), 0.)
    hero = (X_SUMMIT + 40, Y_TOP - 150)
    if name == 'summit_wide':
        return (mix(X_SUMMIT - 20, X_SUMMIT + 10, q), Y_TOP - 140, mix(.60, .68, eo(q)), 0.)
    if name == 'cheer_low':
        hx, hy = head(min(a, CHEER - .01))
        return (hx - 25, hy + 115, mix(1.20, 1.38, eo(q)), 3.)
    if name == 'friends_up':
        return (mix(-460, -440, q), -300, mix(.90, 1.00, eo(q)), -2.)
    # pull_out
    qq = smooth((t - PULL[0])/(PULL[1] - PULL[0]))
    z = 1/mix(1/.62, 1/WIDE_CAM[2], qq)
    return (mix(hero[0], WIDE_CAM[0], qq), mix(hero[1], WIDE_CAM[1], qq), z, 0.)


def cam_velocity(t):
    """Camera speed in stage px per frame inside one shot (0 across a cut), with direction."""
    dt = 1/60
    if shot(t)[0] != shot(t + dt)[0]:
        return 0., 0.
    a = camera(t); b = camera(t + dt)
    return (b[0] - a[0])*b[2], (b[1] - a[1])*b[2]


def whip_speed(t):
    vx, vy = cam_velocity(t)
    # tracking shots move with the runner; only count speed above a steady follow
    name = shot(t)[1][2]
    if name in ('run_follow', 'run2_follow', 'storm_low', 'legs_cu', 'legs_cu2', 'crane_wide', 'dawn_crane',
                'hook_legs'):
        return 0.
    return math.hypot(vx, vy)


# --------------------------------------------------------- moods (action time) and grade (edit time)
def storm(a):
    n = seg_name(a)
    if n == 'c3':
        return smooth((a - 12.60)/1.2)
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
    if n == 'c3':
        return smooth((a - 14.0)/.5)*(1 - smooth((a - CRASH - .3)/.4))
    if n == 'c5':
        return smooth((a - STALL2[0] + .2)/.3)
    return 0.


def grade(t):
    """(saturation, brightness) of the picture under the text."""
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
CAPTIONS = [  # (start, end, text): '|' forces a new 1-3 word group
    (0.25, 1.55, 'Come on'),
    (2.05, 3.30, "I'm running|to the top"),
    (4.85, 5.50, 'At 4 AM? HAHA!'),
    (5.55, 6.55, "You'll be back|in 10 minutes"),
    (6.85, 7.50, 'Watch me'),
    (7.85, 9.40, 'Step by step'),
    (10.00, 11.00, "He's still|running? lol"),
    (12.85, 14.10, 'Almost there'),
    (14.60, 15.90, 'Come on'),
    (16.22, 16.95, 'NO!!'),
    (21.20, 22.45, "Maybe|they're right"),
    (23.00, 23.55, 'No'),
    (24.30, 25.10, 'One more try'),
    (27.85, 28.80, 'Please'),
    (31.30, 32.50, 'I made it'),
    (33.05, 33.50, 'Wait'),
    (33.60, 34.25, 'He did it?!'),
]
LABELS = [  # (start, end, text, kind) one at a time; kind: yellow = time, blue = information, red = danger
    (0.15, 1.65, '99%', 'red'),
    (1.84, 3.30, '4:30 AM', 'yellow'),
    (3.90, 4.75, 'SUNRISE POINT  12 km', 'blue'),
    (14.50, 15.95, '99%', 'red'),
    (27.75, 28.85, '99%', 'red'),
    (29.70, 30.95, '6:00 AM', 'yellow'),
]
CARD_HITS = [s[0] for s in SEGMENTS]
CHATS = [(PINGS[0], 'lol come home'), (PINGS[1], 'told you. HAHA')]
