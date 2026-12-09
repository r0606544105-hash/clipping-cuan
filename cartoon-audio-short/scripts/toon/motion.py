"""Easing, idle life, blinks, walks and camera curves. All pure functions of the frame."""
import math


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp(t)
    return t * t * t * (t * (6 * t - 15) + 10)


def ease_out(t, p=3):
    t = clamp(t)
    return 1 - (1 - t) ** p


def ease_in(t, p=2):
    return clamp(t) ** p


def back(t, s=1.9):
    """Overshoot then settle (anticipation-free pop)."""
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def spring(t, freq=3.2, damp=5.0):
    t = clamp(t)
    return 1 - math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def prog(f, f0, n):
    return clamp((f - f0) / max(1, n))


def hrand(i, seed=0):
    """Deterministic 0..1."""
    x = math.sin(i * 12.9898 + seed * 78.233) * 43758.5453
    return x - math.floor(x)


def idle(f, seed):
    """Breathing + sway so no character ever freezes. -> (dy_px, scale_y, angle_deg)"""
    ph = seed * 1.7
    breath = math.sin(f / 30 * 2 * math.pi * 0.42 + ph)
    sway = math.sin(f / 30 * 2 * math.pi * 0.23 + ph * 2.3)
    return breath * 2.2, 1 + breath * 0.012, sway * 1.1


def blink_at(f, seed):
    """True during a 3-frame blink every ~2.3-4.3 s."""
    t, k = 0, 0
    first = int(20 + hrand(seed, 3) * 50)
    t = first
    while t <= f:
        if f < t + 3:
            return True
        k += 1
        t += int(70 + hrand(k, seed) * 60)
    return False


def walk(f, f0, f1, x0, x1):
    """-> (x, bob_px, step_phase) planted steps with 3-7% bob."""
    p = smooth(prog(f, f0, f1 - f0))
    x = lerp(x0, x1, p)
    moving = f0 <= f <= f1
    steps = abs(x1 - x0) / 70.0
    ph = p * steps * math.pi
    bob = abs(math.sin(ph)) * 16 if moving else 0
    return x, bob, ph


def cam_lerp(a, b, t):
    return {k: lerp(a[k], b[k], t) for k in a}


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return .5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def shake(f, f0, n=7, amp=14):
    """Flip-shake on impacts: alternating offset that decays over n frames."""
    if f < f0 or f >= f0 + n:
        return 0.0, 0.0
    k = f - f0
    d = (1 - k / n)
    sgn = 1 if k % 2 == 0 else -1
    return sgn * amp * d, -sgn * amp * .6 * d * (1 if k % 3 else -1)
