"""Authored timeline for "My Friends vs Me: They Laughed First" (VERSUS comeback series, 9:16, 60 fps).

v2, cinematic edit: a cold open on the 99% moment, then hard cuts every 1-2.5 s that change
shot size and angle (wide -> close-up reaction -> extreme angle), every shot moving.

Two clocks.  Edit time t is the film.  Action time a = act(t) is the story world: it equals t
except in the cold open, which replays the 99% moment of the first attempt.

  hook            CU: the hand on the summit edge, 99% ... the rock gives way.  "3 HOURS EARLIER"
  THEY LAUGHED.   camp wide; "I'm climbing that."; whip-tilt up the cliff; friends laugh; "Watch me."
  THE CLIMB.      low follow; cut to the friends laughing at their phones while his gauge rises; crane wide
  99%...          storm; CU hand at the edge; the hold breaks (two 6-frame flash shots); fall; impact;
                  1.6 s of total silence pushing in on him
  ROCK BOTTOM.    desaturated; phone lights up "lol come back down"; extreme wide in the rain; "...no."
  ONE MORE TRY.   gets up (low angle); climbs; dawn crane; CU hand at the edge again: "Please..."
  I LAUGHED LAST. colour returns on the cut: sunrise summit, flag, cheer; friends look up; pull-out; fade.
"""
import math

from drawing import clamp, mix
from rig import A, R, H, skeleton, smooth, ANKLE, SOLE, DEFAULTS

FPS, DURATION = 60, 38.0
ACTORS = ('friend1', 'friend2', 'me')

HOOK_END = 1.80
HOOK_A0 = 14.30          # cold open: a = HOOK_A0 + t


def act(t):
    return HOOK_A0 + t if t < HOOK_END else t


SEGMENTS = [  # action time (start, end, name, header)
    (HOOK_END, 7.60, 'c1', 'THEY LAUGHED.'),
    (7.60, 12.60, 'c2', 'THE CLIMB.'),
    (12.60, 18.60, 'c3', '99%...'),
    (18.60, 23.60, 'c4', 'ROCK BOTTOM.'),
    (23.60, 28.90, 'c5', 'ONE MORE TRY.'),
    (28.90, DURATION, 'c6', 'I LAUGHED LAST.'),
]
CARDS = []


def segment(a):
    for s in SEGMENTS:
        if s[0] <= a < s[1]:
            return s
    return SEGMENTS[0] if a < HOOK_END else SEGMENTS[-1]


def card(t):
    return None


def seg_name(a):
    return segment(a)[2]


def ct(a):
    return a

# --------------------------------------------------------- world
WALL = 300.0
TOP_Y = -3750.0          # summit surface
LEDGE_Y = -2550.0        # ledge surface
STAND = 143.0            # hip height above the surface when standing
H_TOP = -(TOP_Y + 150) - STAND      # climb height when the hands reach the top edge
S_HOLD = 50.0
FIRE = (50.0, 0.0)
FRIEND_X = {'friend1': -175.0, 'friend2': -70.0}
LOG_Y = -40.0
ME_BASE_X = 175.0


def wall_x(y):
    return WALL + 10*math.sin(y/70) + 5*math.sin(y/23 + 1)


def ledge_x0():
    return wall_x(LEDGE_Y) - 40


def ledge_x1():
    return wall_x(LEDGE_Y) + 330



# --------------------------------------------------------- key moments (action time)
POINT = (2.05, 3.45)
LAUGH = {'friend1': 4.85, 'friend2': 5.55}
TURN = 7.00
CLIMB0 = 7.60
FRIENDS2 = (9.90, 11.10)
STALL = 14.40
CRASH = 16.00
FALL_D = 1.00
LAND = CRASH + FALL_D
SILENCE = (LAND, 18.60)
LIGHTNING = [13.30, 20.20, 22.70]
PINGS = [19.00, 19.90]
GETUP = (23.60, 24.70)
CLIMB2 = 25.20
JUMP2 = 26.50
STALL2 = (27.70, 28.90)
MANTLE = (28.90, 29.40)
STANDUP = (29.40, 29.90)
FLAG = 30.40
CHEER = 31.10
LOOKUP = {'friend1': 32.75, 'friend2': 33.20}
STANDF = 33.50
PULL = (34.30, 36.40)
FADE = (36.00, 36.50)
ENDING = (36.45, 'Who laughed at YOUR dream?')

H_STALL = round(.992*H_TOP, 1)
H_LEDGE = -(LEDGE_Y - STAND) - STAND


def climb_h(a):
    n = seg_name(a)
    if n == 'c2':
        if a < FRIENDS2[0]:
            return 160*(a - CLIMB0)
        if a < FRIENDS2[1]:
            q = (a - FRIENDS2[0])/(FRIENDS2[1] - FRIENDS2[0])
            return 368 + (1500 - 368)*smooth(q)
        return 1500 + 220*(a - FRIENDS2[1])
    if n == 'c3':
        if a < STALL:
            q = (a - 12.60)/(STALL - 12.60)
            return 3150 + (H_STALL - 3150)*(1 - (1 - q)**2)
        return H_STALL
    if n == 'c5':
        if a < CLIMB2:
            return H_LEDGE
        if a < JUMP2:
            return H_LEDGE + 230*(a - CLIMB2)
        if a < STALL2[0]:
            q = (a - JUMP2)/(STALL2[0] - JUMP2)
            return 3050 + (H_STALL - 3050)*(1 - (1 - q)**1.6)
        return H_STALL
    if n == 'c6' and a < STANDUP[0]:
        return H_STALL + 140*smooth((a - MANTLE[0])/.45)
    return 0.


def percent(a):
    n = seg_name(a)
    if n == 'c1':
        return 0
    if n == 'c3' and a >= CRASH:
        return round(mix(99, 74, smooth((a - CRASH)/FALL_D)))
    if n == 'c4' or (n == 'c5' and a < CLIMB2):
        return 74
    if n == 'c6':
        return 100
    return min(99, round(climb_h(a)/H_TOP*100))


# --------------------------------------------------------- poses
def base(**kw):
    p = dict(DEFAULTS)
    p.update(kw)
    return p


def stand_at(x, ys, f=1, t=0.):
    b = 1.2*math.sin(t*2.1)
    return base(hip=(x, ys - STAND + b*.3), torso=-90, head=4, hand=R(8, 100), far=R(-6, 100),
                foot=(x + 12*f, ys - 9), farfoot=(x - 12*f, ys - 9), fp=0, ffp=0, facing=f,
                hb=1, fb=1, kb=-1)


CLIMB_DX = 110.0       # the hero climbs on the face, this far right of the cliff edge


def climb_x(Y):
    return wall_x(Y) + CLIMB_DX


def climb(h, t, tremble=0., reach_top=False):
    """Seen from behind on the face: arms and legs spread, alternating holds."""
    Y = -STAND - h
    cx = climb_x(Y)
    p = base(facing=1, head=0, hb=1, fb=-1, kb=-1, fp=-90, ffp=-90)
    targets = {}
    moving = {}
    for key, ideal, ph, side in (('hand', -170., 0., 1), ('far', -170., .5, -1),
                                 ('foot', 105., .75, -1), ('farfoot', 105., .25, 1)):
        phase = ph*S_HOLD
        u = (Y + ideal - phase)/S_HOLD
        k = math.floor(u); frac = u - k
        m = smooth(clamp((frac - .5)/.5))
        ty = (k + m)*S_HOLD + phase
        moving[key] = math.sin(math.pi*m)
        wob = 6*math.sin(k*1.7 + ph*5)
        tx = cx + side*(46 if key in ('hand', 'far') else 50) + wob + side*10*moving[key]
        targets[key] = [tx, ty]
    # body sways toward the higher hand
    sway = (targets['far'][1] - targets['hand'][1])/50*7
    hip = (cx + sway, Y)
    tilt = -90 + sway*.8
    p.update(hip=hip, torso=tilt)
    sh = (hip[0] + 107.1*math.cos(math.radians(tilt)), hip[1] + 107.1*math.sin(math.radians(tilt)))
    for key in ('hand', 'far'):
        tx, ty = targets[key]
        if ty < TOP_Y:
            ty = TOP_Y - 4
        if tremble:
            tx += tremble*1.6*math.sin(t*41 + (key == 'far')*2)
            ty += tremble*1.6*math.sin(t*37 + 1)
        s0 = sh if key == 'hand' else (sh[0] - 3, sh[1] + 2)
        d = math.dist(s0, (tx, ty))
        if d > 114.5:
            tx = s0[0] + (tx - s0[0])*114.5/d; ty = s0[1] + (ty - s0[1])*114.5/d
        p[key] = A(tx, ty)
    for key in ('foot', 'farfoot'):
        tx, ty = targets[key]
        d = math.dist(hip, (tx, ty))
        if d > 146:
            tx = hip[0] + (tx - hip[0])*146/d; ty = hip[1] + (ty - hip[1])*146/d
        p[key] = (tx, ty)
    p['head'] = 0
    if reach_top:
        q = .5 + .5*math.sin(t*3)
        p['hand'] = A(cx + 30 + 2*math.sin(t*40), mix(TOP_Y + 22, TOP_Y + 8, q))
        p['far'] = A(cx - 44, TOP_Y + 60)
        p['head'] = -6
    return p


def seated(x, t, laugh=False, phone=False, point=False, look_up=0.):
    p = base(hip=(x, LOG_Y - 12), torso=-84, head=6, facing=1, foot=(x + 50, -9), farfoot=(x + 36, -9),
             hb=1, fb=1, kb=-1)
    p['hand'] = R(42, 50); p['far'] = R(34, 54)
    if phone:
        p['hand'] = R(40, 42); p['far'] = R(34, 46); p['head'] = 30
    if laugh:
        b = abs(math.sin(t*9))
        p['head'] = -14 + 6*b; p['torso'] = -96 + 4*b
        p['far'] = R(30, 60)
    if point:
        p['hand'] = R(92, -12)
    if look_up:
        p['head'] = mix(p['head'], -46, look_up)
        p['torso'] = mix(p['torso'], -98, look_up)
    return p


LIE_X = wall_x(LEDGE_Y) + 120


def lying(t, lift=0.):
    hx = LIE_X
    br = .8*math.sin(t*1.4)
    sh = (hx + 106.6, LEDGE_Y - 23.3)
    return base(hip=(hx, LEDGE_Y - 14), torso=-5 + br*.4, head=-10 - 22*lift, facing=1,
                hand=A(sh[0] + 22, LEDGE_Y - 8), far=A(sh[0] - 30, LEDGE_Y - 8),
                foot=(hx - 140, LEDGE_Y - 9), farfoot=(hx - 130, LEDGE_Y - 9), fp=-80, ffp=-80,
                hb=1, fb=1, kb=-1)


def kneel(t):
    hx = LIE_X + 40
    return base(hip=(hx, LEDGE_Y - 84), torso=-80, head=30, facing=1, hand=R(44, 64), far=R(20, 80),
                foot=(hx + 46, LEDGE_Y - 9), farfoot=(hx - 70, LEDGE_Y - 9), fp=0, ffp=-40,
                hb=1, fb=1, kb=-1)


def rot(v, deg):
    a = math.radians(deg)
    return (v[0]*math.cos(a) - v[1]*math.sin(a), v[0]*math.sin(a) + v[1]*math.cos(a))


def falling(t, start):
    """Backward tumble from the wall onto the ledge."""
    q = clamp((t - CRASH)/FALL_D)
    g = q*q
    land = lying(t)
    hx = mix(start['hip'][0], land['hip'][0], smooth(q))
    hy = mix(start['hip'][1], land['hip'][1], g)
    tor = mix(-72, -365, smooth(q)**1.2)
    hip = (hx, hy)
    d = tor + 90
    f1 = rot((18, 128), d); f2 = rot((-14, 120), d)
    return base(hip=hip, torso=tor, head=-20, facing=1, hand=R(-18, -96), far=R(16, -98),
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
            out[k] = va
        elif k in ('hb', 'fb', 'kb'):
            out[k] = va if q < .5 else vb
        elif isinstance(va, tuple):
            out[k] = tuple(mix(x, y, q) for x, y in zip(va, vb))
        else:
            out[k] = mix(va, vb, q)
    return out


def summit_stand(t, f=1):
    x = wall_x(TOP_Y) + CLIMB_DX
    p = stand_at(x, TOP_Y, f, t)
    return p




def hop(p, a, t0, d=.42, hgt=34.):
    q = clamp((a - t0)/d)
    if not 0 < q < 1:
        return p
    dy = -hgt*math.sin(math.pi*q)
    p['hip'] = (p['hip'][0], p['hip'][1] + dy)
    p['foot'] = (p['foot'][0], p['foot'][1] + dy)
    p['farfoot'] = (p['farfoot'][0], p['farfoot'][1] + dy)
    return p


def relative_hands(p):
    """Same pose with both hands re-expressed relative to their shoulders (reach-safe to blend)."""
    s = skeleton(p, 0.)
    f = p['facing']
    p = dict(p)
    p['hand'] = R((s['hand'][0] - s['shoulder'][0])*f, s['hand'][1] - s['shoulder'][1])
    p['far'] = R((s['farhand'][0] - s['farshoulder'][0])*f, s['farhand'][1] - s['farshoulder'][1])
    return p


def me_pose(a):
    n = seg_name(a)
    if n == 'c1':
        f = -1 if a < TURN else 1
        p = stand_at(ME_BASE_X, 0, f, a)
        if POINT[0] <= a < POINT[1] + .3:
            q = smooth((a - POINT[0])/.25)*(1 - smooth((a - POINT[1])/.3))
            p['hand'] = (R(8, 100), R(30, -100), q)
            p['head'] = 4 - 34*q
        elif LAUGH['friend1'] <= a < TURN:
            p['head'] = 4 + 20*smooth((a - LAUGH['friend1'])/.5)       # the laugh lands; head drops
            q = smooth((a - 6.2)/.3)
            p['hand'] = (R(8, 100), R(14, 92), q)                         # fist
        if a >= TURN:
            p['head'] = -30*smooth((a - TURN)/.3)
        return p
    if n == 'c2':
        return climb(climb_h(a), a)
    if n == 'c3':
        if a < STALL:
            return climb(climb_h(a), a)
        if a < CRASH:
            return climb(H_STALL, a, tremble=1., reach_top=True)
        start = climb(H_STALL, CRASH, reach_top=True)
        if a < LAND:
            return falling(a, start)
        return lying(a)
    if n == 'c4':
        return lying(a, lift=smooth((a - 22.9)/.5))
    if n == 'c5':
        st = stand_at(climb_x(LEDGE_Y - STAND), LEDGE_Y, 1, a)
        st['head'] = -30
        if a < 24.05:
            return blend(lying(a, lift=1), kneel(a), smooth((a - GETUP[0])/.4))
        if a < GETUP[1]:
            return blend(kneel(a), st, smooth((a - 24.05)/.6))
        if a < CLIMB2:
            return st
        if a < STALL2[0]:
            return climb(climb_h(a), a)
        return climb(H_STALL, a, tremble=1.4, reach_top=True)
    # c6
    if a < STANDUP[0]:
        return climb(climb_h(a), a, reach_top=a < MANTLE[0] + .1)
    if a < STANDUP[1]:
        return blend(relative_hands(climb(climb_h(STANDUP[0] - 1e-3), STANDUP[0])), summit_stand(a),
                     smooth((a - STANDUP[0])/.5))
    p = summit_stand(a)
    if a < FLAG + .4:
        q = smooth((a - (FLAG - .5))/.35)
        p['hand'] = (R(8, 100), R(50, 20), q)
        p['head'] = 4 + 14*q
    elif a < CHEER:
        p['hand'] = R(50, 20)
    else:
        q = smooth((a - CHEER)/.25)
        w = math.sin(a*6)
        p['hand'] = (R(50, 20), R(22, -100 + 3*w), q)
        p['far'] = (R(-6, 100), R(-14, -100 - 3*w), q)
        p['head'] = -26*q
        p['torso'] = -90 - 4*q
        hop(p, a, CHEER + .1)
    return p


def friend_pose(actor, a):
    n = seg_name(a)
    x = FRIEND_X[actor]
    if n == 'c1':
        look = .7*smooth((a - 2.3)/.3)*(1 - smooth((a - 3.6)/.3))
        if actor == 'friend1':
            return seated(x, a, laugh=a > LAUGH[actor], point=a > LAUGH[actor], look_up=look)
        return seated(x, a, laugh=a > LAUGH[actor], look_up=look)
    if n == 'c2':
        return seated(x, a, phone=True, laugh=a > FRIENDS2[0] + (.25 if actor == 'friend2' else 0))
    if n == 'c6':
        look = smooth((a - LOOKUP[actor])/.4)
        p = seated(x, a, phone=look < .5, look_up=look)
        if actor == 'friend2' and a > STANDF:
            st = stand_at(x + 20, 0, 1, a)
            st['head'] = -46
            st['hand'] = H(18, -30); st['far'] = H(-16, -30)
            p = blend(p, st, smooth((a - STANDF)/.45))
        return p
    return seated(x, a, phone=True)


def has_phone(actor, a):
    n = seg_name(a)
    if n in ('c2', 'c3', 'c4', 'c5'):
        return True
    if n == 'c6':
        return a < LOOKUP[actor] + .2
    return False


def pose(actor, a):
    return me_pose(a) if actor == 'me' else friend_pose(actor, a)


def body(actor, a):
    return skeleton(pose(actor, a), a)


# --------------------------------------------------------- camera (edit time)
# camera(t) -> (cx, cy, z, roll): world point (cx, cy) lands on stage (270, 520) at zoom z, frame rolled
SHOTS = [  # (start, end, name, size)
    (0.00, 1.80, 'hook_edge', 'CU'),
    (1.80, 3.55, 'camp_wide', 'wide'),
    (3.55, 4.80, 'whip_up', 'whip'),
    (4.80, 6.60, 'friends_laugh', 'MCU'),
    (6.60, 7.60, 'hero_cu', 'CU low'),
    (7.60, 9.90, 'climb_follow', 'medium low'),
    (9.90, 11.10, 'friends_phone', 'CU'),
    (11.10, 12.60, 'crane_wide', 'extreme wide'),
    (12.60, 14.40, 'storm_low', 'medium low, dutch'),
    (14.40, 16.00, 'edge_cu', 'CU push'),
    (16.00, 16.10, 'flash_hold', 'ECU flash'),
    (16.10, 16.20, 'flash_face', 'ECU flash'),
    (16.20, 17.00, 'fall', 'wide follow'),
    (17.00, 18.60, 'silence_cu', 'CU push (silence)'),
    (18.60, 21.00, 'phone_side', 'medium'),
    (21.00, 23.60, 'ledge_wide', 'extreme wide'),
    (23.60, 25.20, 'getup_low', 'CU low'),
    (25.20, 26.50, 'climb2_follow', 'medium'),
    (26.50, 27.70, 'dawn_crane', 'extreme wide'),
    (27.70, 28.90, 'edge_cu2', 'CU push'),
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


WIDE_CAM = (150.0, -1778.0, .135)
Y_STALL = -STAND - H_STALL
EDGE = (climb_x(Y_STALL) + 10, TOP_Y + 40)


def hero_y(a):
    return -STAND - climb_h(a)


def camera(t):
    i, (t0, t1, name, _) = shot(t)
    q = (t - t0)/(t1 - t0)
    a = act(t)
    if name == 'hook_edge':
        return (EDGE[0], EDGE[1], 2.0 + .45*eo(q), -3.)
    if name == 'camp_wide':
        return (mix(30, 60, q), -215, mix(.60, .67, eo(q)), 0.)
    if name == 'whip_up':
        w = smooth(clamp((t - t0)/.30))
        top = (wall_x(TOP_Y) + 70, TOP_Y - 60 - 40*max(0, t - t0 - .3), .44 + .03*max(0, t - t0 - .3))
        z = 1/mix(1/.67, 1/top[2], w)
        return (mix(60, top[0], w), mix(-215, top[1], w), z, 0.)
    if name == 'friends_laugh':
        return (mix(-140, -115, q), -150, mix(1.15, 1.30, eo(q)), 2.5)
    if name == 'hero_cu':
        hx, hy = body('me', a)['head']
        return (hx - 15, hy + 75, mix(1.75, 1.95, eo(q)), -3.)
    if name == 'climb_follow':
        Y = hero_y(a)
        return (climb_x(Y) - 10, Y + 40, mix(.95, 1.05, eo(q)), 1.5)
    if name == 'friends_phone':
        return (mix(-95, -110, q), -105, mix(1.60, 1.75, eo(q)), -2.5)
    if name == 'crane_wide':
        return (210, -1830 - 160*eo(q), mix(.24, .26, q), 0.)
    if name == 'storm_low':
        Y = hero_y(a)
        return (climb_x(Y) - 20, Y + 120, mix(.80, .92, eo(q)), -3.5)
    if name in ('edge_cu', 'edge_cu2'):
        return (EDGE[0], EDGE[1], mix(1.75, 2.6, eo(q)), 3. if name == 'edge_cu' else -3.)
    if name == 'flash_hold':
        return (EDGE[0] + 20, TOP_Y + 15, 3.4, 4.)
    if name == 'flash_face':
        hx, hy = body('me', a)['head']
        return (hx, hy + 20, 3.0, -4.)
    if name == 'fall':
        lie = lying(a)['hip']
        st = (climb_x(Y_STALL) - 30, Y_STALL + 20, .55)
        end = (lie[0] + 40, lie[1] - 90, .62)
        return (*lerp_cam(st, end, smooth(clamp((t - t0 + .05)/(t1 - t0 + .1)))), mix(-3, 0, q))
    if name == 'silence_cu':
        hx, hy = body('me', a)['head']
        return (hx - 30, hy + 30, mix(1.15, 1.75, eo(q)), 0.)
    if name == 'phone_side':
        return (LIE_X + mix(0, 40, q), LEDGE_Y - 70, mix(.85, .92, eo(q)), 0.)
    if name == 'ledge_wide':
        return (mix(330, 350, q), mix(-2700, -2680, q), mix(.30, .36, eo(q)), 0.)
    if name == 'getup_low':
        return (LIE_X + 50, LEDGE_Y - 70, mix(1.10, 1.25, eo(q)), 3.)
    if name == 'climb2_follow':
        Y = hero_y(a)
        return (climb_x(Y) - 10, Y + 30, mix(.78, .86, eo(q)), -2.)
    if name == 'dawn_crane':
        Y = hero_y(a)
        return (230, Y + 260 - 120*eo(q), mix(.32, .34, q), 0.)
    hero = (wall_x(TOP_Y) + 110, TOP_Y - 150)
    if name == 'summit_wide':
        return (hero[0], hero[1] + 10, mix(.60, .68, eo(q)), 0.)
    if name == 'cheer_low':
        hx, hy = body('me', min(a, CHEER - .01))['head']
        return (hx - 25, hy + 115, mix(1.20, 1.38, eo(q)), 3.)
    if name == 'friends_up':
        return (mix(-120, -105, q), -150, mix(1.00, 1.16, eo(q)), -2.)
    # pull_out
    qq = smooth((t - PULL[0])/(PULL[1] - PULL[0]))
    z = 1/mix(1/.62, 1/WIDE_CAM[2], qq)
    return (mix(hero[0], WIDE_CAM[0], qq), mix(hero[1], WIDE_CAM[1], qq), z, 0.)


def whip_speed(t):
    """Camera speed in stage px per frame inside one shot (0 across a cut), for speed lines and blur."""
    dt = 1/60
    if shot(t)[0] != shot(t + dt)[0]:
        return 0.
    a = camera(t); b = camera(t + dt)
    return math.hypot((b[0] - a[0])*b[2], (b[1] - a[1])*b[2])


# --------------------------------------------------------- moods (action time) and grade (edit time)
def storm(a):
    n = seg_name(a)
    if n == 'c3':
        return smooth((a - 12.60)/1.2)
    if n == 'c4':
        return 1.
    if n == 'c5':
        return 1 - smooth((a - CLIMB2)/2.5)
    return 0.


def dawn(a):
    n = seg_name(a)
    if n == 'c5':
        return .5*smooth((a - 25.6)/2.4)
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
        q = smooth((t - CLIMB2)/2.8)
        return mix(.42, .62, q), mix(.64, .76, q)
    b = 1 - smooth((t - FADE[0])/(FADE[1] - FADE[0]))
    return 1.12, b


# --------------------------------------------------------- text (edit time)
CAPTIONS = [  # (start, end, text): '|' forces a new 1-3 word group
    (0.25, 1.55, 'Come on'),
    (2.05, 3.30, "I'm climbing|that"),
    (4.85, 5.50, 'You? HAHA!'),
    (5.55, 6.55, "You'll quit|in 5 minutes"),
    (6.85, 7.50, 'Watch me'),
    (7.85, 9.40, 'Step by step'),
    (10.00, 11.00, "He's still|going? lol"),
    (12.85, 14.10, 'Almost there'),
    (14.60, 15.90, 'Come on'),
    (16.22, 16.95, 'NO!!'),
    (21.20, 22.45, "Maybe|they're right"),
    (23.00, 23.55, 'No'),
    (24.30, 25.10, 'One more try'),
    (27.85, 28.80, 'Please'),
    (31.30, 32.50, 'I made it'),
    (32.75, 33.35, 'Wait'),
    (33.45, 34.20, 'He did it?!'),
]
LABELS = [  # (start, end, text, kind) one at a time; kind: yellow = time, blue = information, red = danger
    (0.15, 1.65, '99%', 'red'),
    (1.84, 3.30, '3 HOURS EARLIER', 'yellow'),
    (3.90, 4.75, 'SUMMIT  3,600 m', 'blue'),
    (14.50, 15.95, '99%', 'red'),
    (27.75, 28.85, '99%', 'red'),
]
CARD_HITS = [s[0] for s in SEGMENTS]
CHATS = [(PINGS[0], 'lol come back down'), (PINGS[1], 'told you. HAHA')]
