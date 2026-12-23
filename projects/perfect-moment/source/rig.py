"""Pose system (shared B10 rig; first written for "Tomorrow I'll Start"; H() head-relative hands added for "Call Them Later").

The approved B10 silhouette proportions are reused (common/actor.py).  Poses
are authored as complete bodies: hip, torso angle, head tilt, both hands and
both feet.  Hands may be absolute (prop/contact targets) or relative to the
shoulder (carried with the body while walking).  Reach is validated: an
unreachable hand or foot raises instead of being silently clamped.
"""
import math
from bisect import bisect_right

from drawing import clamp, ease, mix
from poses import ik, polar, point, fast
from actor import TORSO, UPPER, FORE, THIGH, SHIN

ARM = UPPER + FORE
LEG = THIGH + SHIN
SOLE = 827.0          # world floor contact line
ANKLE = SOLE - 9      # ankle y when the sole is flat on the floor
STRICT = True
VIOLATIONS = []


def smooth(q):
    q = clamp(q)
    return q*q*q*(10+q*(-15+6*q))


def _check(origin, target, length, what, t):
    d = math.dist(origin, target)
    if d > length + .6:
        msg = f'{t:.3f}s unreachable {what}: {d:.1f} > {length:.1f}'
        VIOLATIONS.append(msg)
        if STRICT:
            raise ValueError(msg)


def _resolve(spec, shoulder, facing, head=None):
    if not isinstance(spec[0], str):        # nested blend of two specs
        return point(_resolve(spec[0], shoulder, facing, head), _resolve(spec[1], shoulder, facing, head), spec[2])
    kind, (x, y) = spec
    if kind == 'abs':
        return (x, y)
    if kind == 'head':          # relative to the head centre (phone held at the ear)
        return (head[0] + x*facing, head[1] + y)
    return (shoulder[0] + x*facing, shoulder[1] + y)


def A(x, y):
    return ('abs', (x, y))


def R(x, y):
    return ('rel', (x, y))


def H(x, y):
    return ('head', (x, y))


DEFAULTS = dict(hip=(280, 684), torso=-90, head=0, hand=R(8, 100), far=R(-6, 100),
                foot=(292, ANKLE), farfoot=(268, ANKLE), fp=0, ffp=0, facing=1,
                hb=1, fb=1, kb=-1, neck=0, slump=0)


def keys(*items):
    """Fill missing fields from the previous key so holds are explicit."""
    out = []
    prev = dict(DEFAULTS)
    for t, d in items:
        cur = dict(prev)
        cur.update(d)
        out.append((t, cur))
        prev = cur
    return out


def lerp_pose(a, b, q):
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if k in ('hand', 'far'):
            out[k] = (va, vb, q)
        elif k == 'facing':
            out[k] = va if q < .5 else vb
        elif isinstance(va, tuple):
            out[k] = point(va, vb, q)
        else:
            out[k] = mix(va, vb, q)
    return out


def sample_keys(t, ks, curve=fast):
    times = [k[0] for k in ks]
    if t <= times[0]:
        a = b = ks[0][1]; q = 0
    elif t >= times[-1]:
        a = b = ks[-1][1]; q = 0
    else:
        i = bisect_right(times, t) - 1
        (t0, a), (t1, b) = ks[i], ks[i+1]
        q = curve((t-t0)/(t1-t0)) if t1 > t0 else 1
    return lerp_pose(a, b, q)


# ---------------------------------------------------------------- walking
class Walk:
    """Continuous root travel with alternating planted feet and foot roll.

    The root accelerates once, travels at constant speed and brakes once; it
    never eases to zero at individual foot contacts.
    """

    def __init__(self, t0, t1, x0, x1, n, hip_y=684, bob=2.6, lift=11,
                 ramp=.22, near_first=True, stance=9, facing=None, start=None):
        self.t0, self.t1, self.x0, self.x1, self.n = t0, t1, x0, x1, n
        self.dir = 1 if x1 > x0 else -1
        self.facing = facing or self.dir
        self.hip_y, self.bob, self.lift, self.ramp = hip_y, bob, lift, ramp
        self.near_first = near_first
        self.stance = stance
        self.win = (t1-t0)/n
        # Planted positions; each step lands slightly ahead of the root.
        f = self.dir
        near = x0 + f*stance*.6
        far = x0 - f*stance*.6
        if start:
            near, far = start
        self.init = {'near': near, 'far': far}
        self.steps = []
        pos = {'near': near, 'far': far}
        for i in range(n):
            who = ('near' if i % 2 == 0 else 'far') if near_first else ('far' if i % 2 == 0 else 'near')
            a = t0 + i*self.win
            b = a + self.win
            if i == n-1 or (i == n-2 and n >= 3):   # the last two steps close into a standing stance
                land = x1 + f*(stance*.6 if who == 'near' else -stance*.6)
            else:
                land = self.root(b) + f*stance*1.1
            self.steps.append((who, a, b, pos[who], land))
            pos[who] = land
        self.final = pos
        self.contacts = [(b, land, who) for who, a, b, _, land in self.steps]

    def g(self, u):
        r = self.ramp
        u = clamp(u)
        vmax = 1/(1-r)        # area under trapezoid = 1
        if u < r:
            return .5*vmax*u*u/r
        if u > 1-r:
            v = 1-u
            return 1-.5*vmax*v*v/r
        return .5*vmax*r + vmax*(u-r)

    def root(self, t):
        return mix(self.x0, self.x1, self.g((t-self.t0)/(self.t1-self.t0)))

    def foot(self, t, who):
        f = self.facing
        x = self.init[who]
        for w, a, b, start, land in self.steps:
            if w != who:
                continue
            if t < a:
                return (x, ANKLE), 0.
            if t < b:
                q = (t-a)/(b-a)
                # toe-off roll, low airborne arc, heel strike, flatten.
                if q < .2:
                    pitch = 16*smooth(q/.2)
                    return roll(start, pitch, f, toe=True), pitch*f
                if q < .85:
                    u = (q-.2)/.65
                    sx, sy = roll(start, 16, f, toe=True)
                    ex, ey = roll(land, -10, f, toe=False)
                    us = smooth(u)
                    pitch = mix(16, -10, us)
                    return (mix(sx, ex, us), mix(sy, ey, us) - self.lift*math.sin(math.pi*u)), pitch*f
                pitch = -10*(1-smooth((q-.85)/.15))
                return roll(land, pitch, f, toe=False), pitch*f
            x = land
        return (x, ANKLE), 0.

    def swing(self, t):
        if not self.t0 <= t <= self.t1:
            return 0.
        env = smooth((t-self.t0)/.18)*smooth((self.t1-t)/.18)
        return env*math.sin(math.pi*(t-self.t0)/self.win)*(1 if self.near_first else -1)

    def state(self, t):
        q = (t-self.t0)/self.win
        dip = (1-math.cos(2*math.pi*q))*.5   # lowest at each contact
        env = smooth((t-self.t0)/.12)*smooth((self.t1-t)/.12)
        hip = (self.root(t), self.hip_y + self.bob*env*((1-dip)-.5))
        foot, fp = self.foot(t, 'near')
        far, ffp = self.foot(t, 'far')
        return dict(hip=hip, foot=foot, farfoot=far, fp=fp, ffp=ffp, facing=self.facing,
                    swing=self.swing(t))


def roll(x, pitch, facing, toe=True):
    """Ankle position when the foot rolls about its real toe or heel point."""
    px, py = (15*facing, 9) if toe else (-7*facing, 9)
    a = math.radians(pitch*facing)
    rx = px*math.cos(a) - py*math.sin(a)
    ry = px*math.sin(a) + py*math.cos(a)
    return (x + px - rx, SOLE - ry)


# ---------------------------------------------------------------- skeleton
def skeleton(p, t=0.):
    f = p['facing']
    hip = p['hip']
    torso = -90 + (p['torso'] + 90)*f
    shoulder = polar(hip, TORSO, torso)
    farshoulder = (shoulder[0] - 3*f, shoulder[1] + 2)
    hang = torso + p['head']*f
    head = polar(shoulder, 46.2, hang)
    if p.get('neck'):
        # Elderly forward head carriage: the head drifts forward and down.
        head = (head[0] + p['neck']*f*.8, head[1] + p['neck'])
    hands = []
    for key in ('hand', 'far'):
        spec = p[key]
        sh = shoulder if key == 'hand' else farshoulder
        if isinstance(spec[0], str):
            hxy = _resolve(spec, sh, f, head)
        else:
            sa, sb, q = spec
            hxy = point(_resolve(sa, sh, f, head), _resolve(sb, sh, f, head), q)
        hands.append(hxy)
    hand, far = hands
    _check(shoulder, hand, ARM, 'near hand', t)
    _check(farshoulder, far, ARM, 'far hand', t)
    _check(hip, p['foot'], LEG, 'near foot', t)
    _check(hip, p['farfoot'], LEG, 'far foot', t)
    elbow = ik(shoulder, hand, UPPER, FORE, p['hb']*f)
    farelbow = ik(farshoulder, far, UPPER, FORE, p['fb']*f)
    knee = ik(hip, p['foot'], THIGH, SHIN, p['kb']*f)
    farknee = ik(hip, p['farfoot'], THIGH, SHIN, p['kb']*f)
    return dict(hip=hip, shoulder=shoulder, farshoulder=farshoulder, head=head,
                neck=point(head, shoulder, .73), hand=hand, farhand=far,
                elbow=elbow, farelbow=farelbow, foot=p['foot'], farfoot=p['farfoot'],
                knee=knee, farknee=farknee, foot_pitch=p['fp'], farfoot_pitch=p['ffp'],
                facing=f)
