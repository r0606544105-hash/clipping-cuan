"""Authored timeline for "My Friends vs Me: They Laughed First" (VERSUS comeback series, 9:16, 60 fps).

One cinematic world: a campfire at the foot of a tall cliff, the summit far above.
The camera travels: whip-tilts from the summit to the camp, climbs with the hero,
falls with him, and finally pulls back from the summit to the tiny campfire.

  THEY LAUGHED.   the hero points at the summit; his two friends at the fire laugh.
  THE CLIMB.      he climbs hand over hand into the night; cut to the friends on their phones laughing.
  99%...          storm; the edge is one reach away (99%) ... the hold breaks; he falls onto a ledge.
  ROCK BOTTOM.    lightning; he lies on the ledge; his phone: "lol come back down".
  ONE MORE TRY.   he gets up, climbs again through the clearing storm; a last trembling reach ... pulls up.
  I LAUGHED LAST. sunrise on the summit; he plants a flag; the camera pulls back to the friends looking up.
"""
import math

from drawing import clamp, mix
from rig import A, R, skeleton, smooth, ANKLE, SOLE, DEFAULTS

FPS, DURATION = 60, 36.0
ACTORS = ('friend1', 'friend2', 'me')

SEGMENTS = [  # (start, end, name, header)
    (0.00, 6.00, 'c1', 'THEY LAUGHED.'),
    (6.35, 11.60, 'c2', 'THE CLIMB.'),
    (11.95, 17.60, 'c3', '99%...'),
    (17.95, 23.00, 'c4', 'ROCK BOTTOM.'),
    (23.35, 28.80, 'c5', 'ONE MORE TRY.'),
    (29.15, DURATION, 'c6', 'I LAUGHED LAST.'),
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


def ct(t):
    """Clamp t into its segment (time freezes under a cut)."""
    s0, s1, _, _ = segment(t)
    return clamp(t, s0, s1 - 1e-4)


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


# --------------------------------------------------------- key moments
WHIP = (1.00, 1.60)
POINT = (1.90, 4.60)
CUT_FRIENDS = (9.40, 10.90)
STALL = 15.00
CRASH = 16.00
FALL_D = .90
LAND = CRASH + FALL_D
LIGHTNING = [13.10, CRASH + .05, 19.00, 21.40]
PINGS = [19.50, 20.50]
GETUP = (23.35, 24.60)
STALL2 = (27.55, 28.20)
JUMP2 = 26.25
MANTLE = (28.20, 28.80)
FLAG = 29.70
CHEER = 30.40
PULL = (31.40, 34.00)

H_STALL = round(.992*H_TOP, 1)


def climb_h(t):
    n = seg_name(t); t = ct(t)
    if n == 'c2':
        if t < CUT_FRIENDS[0]:
            return 160*(t - 6.35)
        return 1250 + 150*(t - CUT_FRIENDS[1])
    if n == 'c3':
        if t < STALL:
            q = (t - 11.95)/(STALL - 11.95)
            return 3150 + (H_STALL - 3150)*(1 - (1 - q)**2)
        return H_STALL
    if n == 'c5':
        h0 = -(LEDGE_Y - STAND) - STAND
        if t < 24.9:
            return h0
        if t < JUMP2:
            return h0 + 210*(t - 24.9)
        if t < STALL2[0]:
            q = (t - JUMP2)/(STALL2[0] - JUMP2)
            return 3130 + (H_STALL - 3130)*(1 - (1 - q)**1.6)
        if t < MANTLE[0]:
            return H_STALL
        return H_STALL + 140*smooth((t - MANTLE[0])/.45)
    return 0.


def percent(t):
    n = seg_name(t)
    if n == 'c1':
        return 0
    if n == 'c3' and t >= CRASH:
        q = smooth((t - CRASH)/FALL_D)
        return round(mix(99, 74, q))
    if n == 'c4':
        return 74
    if n == 'c5' and t < 24.9:
        return 74
    if n == 'c6':
        return 100
    if n == 'c5' and t >= MANTLE[0] + .25:
        return 100
    return min(99, round(climb_h(t)/H_TOP*100))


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


def me_pose(t):
    n = seg_name(t); t = ct(t)
    if n == 'c1':
        f = -1 if t < 5.2 else 1
        p = stand_at(ME_BASE_X, 0, f, t)
        if POINT[0] <= t < POINT[1] + .3:
            q = smooth((t - POINT[0])/.25)*(1 - smooth((t - POINT[1])/.3))
            p['hand'] = (R(8, 100), R(30, -100), q)
            p['head'] = 4 - 34*q
        if t >= 5.2:
            p['head'] = -28
        return p
    if n == 'c2':
        return climb(climb_h(t), t)
    if n == 'c3':
        if t < STALL:
            return climb(climb_h(t), t)
        if t < CRASH:
            return climb(H_STALL, t, tremble=1., reach_top=True)
        start = climb(H_STALL, CRASH, reach_top=True)
        if t < LAND:
            return falling(t, start)
        return lying(t)
    if n == 'c4':
        return lying(t, lift=smooth((t - 21.5)/.5)*(1 - smooth((t - 22.6)/.4)))
    if n == 'c5':
        if t < 23.9:
            return blend(kneel(t), kneel(t), 0) if t < 23.6 else kneel(t)
        if t < 24.5:
            st = stand_at(climb_x(LEDGE_Y - STAND), LEDGE_Y, 1, t); st['head'] = -10
            return blend(kneel(t), st, smooth((t - 23.9)/.6))
        if t < 24.9:
            st = stand_at(climb_x(LEDGE_Y - STAND), LEDGE_Y, 1, t); st['head'] = -10
            return blend(st, climb(climb_h(t), t), smooth((t - 24.5)/.4))
        if t < STALL2[0]:
            return climb(climb_h(t), t)
        if t < MANTLE[0]:
            return climb(H_STALL, t, tremble=1.3, reach_top=True)
        return climb(climb_h(t), t)
    # c6
    p = summit_stand(t)
    if t < FLAG + .4:
        q = smooth((t - (FLAG - .5))/.35)
        p['hand'] = (R(8, 100), R(50, 20), q)
        p['head'] = 4 + 14*q
    elif t < CHEER:
        p['hand'] = R(50, 20)
    else:
        q = smooth((t - CHEER)/.25)
        w = math.sin(t*6)
        p['hand'] = (R(50, 20), R(22, -100 + 3*w), q)
        p['far'] = (R(-6, 100), R(-14, -100 - 3*w), q)
        p['head'] = -26*q
        p['torso'] = -90 - 4*q
    return p


def friend_pose(actor, t):
    n = seg_name(t); t = ct(t)
    x = FRIEND_X[actor]
    if n == 'c1':
        if actor == 'friend1':
            return seated(x, t, laugh=t > 2.75, point=t > 2.75)
        return seated(x, t, laugh=t > 3.65)
    if n == 'c2':
        ph = (actor == 'friend1' and t > 9.45) or (actor == 'friend2' and t < 9.85)
        return seated(x, t, phone=ph, laugh=not ph)
    if n == 'c6':
        look = smooth((t - 32.6 - (actor == 'friend2')*.5)/.5)
        return seated(x, t, phone=look < .5, look_up=look)
    return seated(x, t, phone=True)


def pose(actor, t):
    return me_pose(t) if actor == 'me' else friend_pose(actor, t)


def body(actor, t):
    return skeleton(pose(actor, t), t)


# --------------------------------------------------------- camera: world point shown at stage (270, 520), zoom
def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


BASE_CAM = (20.0, -190.0, .58)
SUMMIT_CAM = (wall_x(TOP_Y) + 40, TOP_Y - 120, .52)
WIDE_CAM = (150.0, -1778.0, .135)


def follow(h, t, zoom=.62, dy=-30):
    Y = -STAND - h
    return (climb_x(Y) - 30, Y + dy, zoom)


def camera(t):
    n = seg_name(t); t = ct(t)
    if n == 'c1':
        if t < WHIP[0]:
            c = SUMMIT_CAM
            return (c[0], c[1] + 30*t, c[2])
        if t < WHIP[1]:
            q = (t - WHIP[0])/(WHIP[1] - WHIP[0])
            q = q*q*(3 - 2*q)
            return lerp_cam((SUMMIT_CAM[0], SUMMIT_CAM[1] + 30, SUMMIT_CAM[2]), BASE_CAM, q)
        q = smooth((t - WHIP[1])/4.4)
        return lerp_cam(BASE_CAM, (60.0, -200.0, .64), q)
    if n == 'c2':
        if CUT_FRIENDS[0] <= t < CUT_FRIENDS[1]:
            q = (t - CUT_FRIENDS[0])/1.5
            return (-110 + 20*q, -150, .95 + .06*q)
        return follow(climb_h(t), t, .60 + .02*math.sin(t*.7))
    if n == 'c3':
        if t < CRASH:
            q = smooth((t - 11.95)/3.0)
            return follow(climb_h(t), t, mix(.6, .74, q), -60)
        # fall: lagging follow
        lie = lying(t)['hip']
        st = follow(H_STALL, t, .74, -60)
        q = smooth(clamp((t - CRASH - .08)/(FALL_D + .15)))
        end = (lie[0] + 40, lie[1] - 90, .66)
        return lerp_cam(st, end, q)
    if n == 'c4':
        lie = lying(t)['hip']
        q = smooth((t - 17.95)/5.0)
        return (lie[0] + 40, lie[1] - 90 + 20*q, .66 + .1*q)
    if n == 'c5':
        lie = lying(t)['hip']
        led = (lie[0] + 60, lie[1] - 120, .70)
        if t < 24.5:
            return led
        f = follow(climb_h(t), t, .62, -40)
        if t < 25.2:
            return lerp_cam(led, f, smooth((t - 24.5)/.7))
        if t >= STALL2[0]:
            q = smooth((t - STALL2[0])/.6)
            return (f[0] + 20*q, f[1] - 30*q, mix(.62, .80, q))
        return f
    # c6
    hero = (wall_x(TOP_Y) + 110, TOP_Y - 150, .66)
    if t < PULL[0]:
        q = smooth((t - 29.15)/2.2)
        return (hero[0], hero[1] + 10*q, hero[2] - .06*q)
    q = smooth((t - PULL[0])/(PULL[1] - PULL[0]))
    z = 1/mix(1/.60, 1/WIDE_CAM[2], q)
    return (mix(hero[0], WIDE_CAM[0], q), mix(hero[1], WIDE_CAM[1], q), z)


def whip_speed(t):
    """Camera speed in stage px per frame, for speed lines."""
    a = camera(t); b = camera(t + 1/60)
    return math.hypot((b[0] - a[0])*b[2], (b[1] - a[1])*b[2])


# --------------------------------------------------------- moods
def storm(t):
    n = seg_name(t)
    if n == 'c3':
        return smooth((ct(t) - 11.95)/2.0)
    if n == 'c4':
        return 1.
    if n == 'c5':
        return 1 - smooth((ct(t) - 24.6)/3.2)
    return 0.


def dawn(t):
    n = seg_name(t)
    if n == 'c5':
        return .55*smooth((ct(t) - 25.0)/3.5)
    if n == 'c6':
        return .55 + .45*smooth((ct(t) - 29.15)/1.5)
    return 0.


def tension(t):
    n = seg_name(t); t = ct(t)
    if n == 'c3':
        return smooth((t - 13.8)/1.0)*(1 - smooth((t - CRASH - .3)/.4))
    if n == 'c5':
        return smooth((t - STALL2[0] + .3)/.3)*(1 - smooth((t - MANTLE[0])/.2))
    return 0.


SPEECH = [  # (start, end, speaker, text, colour key)
    (1.90, 5.85, 'me', "I'm climbing that.", 'me'),
    (2.80, 5.85, 'friend1', 'You? HAHA!', 'friend1'),
    (3.70, 5.85, 'friend2', "You'll quit in 5 minutes.", 'friend2'),
    (7.00, 9.30, 'me', 'Step by step.', 'me'),
    (9.55, 10.85, 'friend1', "He's still going? lol", 'friend1'),
    (9.95, 10.85, 'friend2', 'HAHAHA!', 'friend2'),
    (12.40, STALL, 'me', 'Almost there...', 'me'),
    (STALL + .1, CRASH, 'me', 'Come on...', 'me'),
    (CRASH + .05, 17.50, 'me', 'NO!!', 'red'),
    (21.60, 22.90, 'me', "Maybe they're right...", 'grey'),
    (23.60, 24.55, 'me', '...no.', 'me'),
    (24.70, 27.40, 'me', 'One more try.', 'me'),
    (STALL2[0] + .05, MANTLE[0], 'me', 'Please...', 'me'),
    (30.50, 33.30, 'me', 'I made it.', 'me'),
    (33.00, DURATION, 'friend1', '...wait.', 'friend1'),
    (33.60, DURATION, 'friend2', 'He did it?!', 'friend2'),
]
CHATS = [(19.50, 'lol come back down'), (20.50, 'told you. HAHA')]
HOOK = (0.30, 3.20, 'My Friends vs Me')
ENDING = (34.30, 'Who laughed at YOUR dream?')
