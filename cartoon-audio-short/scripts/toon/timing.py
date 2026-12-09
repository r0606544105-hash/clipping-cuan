"""Automatic timing: voiceover + script -> phrase and word times. No manual timing.

1. If faster-whisper (or openai-whisper) is installed: word timestamps, aligned to the script words.
2. Otherwise: silence detection on the voice + a DP that maps script phrase boundaries onto
   pauses (sentence ends strongly prefer a pause), words spread by syllables inside speech.
"""
import re, subprocess, json, os
import numpy as np

SR = 16000


def decode(path, sr=SR):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', path],
                         capture_output=True, check=True).stdout
    return float(json.loads(out)['format']['duration'])


# ------------------------------------------------------------------ text
def norm(w):
    return re.sub(r'[^0-9a-zà-ÿ]', '', w.lower())


def syl(w):
    w = w.lower()
    digits = len(re.findall(r'\d', w))
    n = len(re.findall(r'[aeiouyàáâäèéêëìíîïòóôöùúûü]+', w)) + int(digits * 1.6)
    return max(1, n)


def split_phrases(text):
    """-> list of (phrase_text, end_kind) where end_kind is 'sent' or 'comma' or 'end'."""
    text = re.sub(r'\s+', ' ', text.strip())
    parts = re.split(r'(?<=[.!?…])\s+|(?<=[,;:—–])\s+', text)
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        kind = 'sent' if re.search(r'[.!?…]["\')\]]*$', p) else 'comma' if re.search(r'[,;:—–]$', p) else 'none'
        out.append((p, kind))
    return out


# ------------------------------------------------------------------ VAD
def speech_segments(x, sr=SR, hop=0.01):
    n = int(sr * hop)
    m = len(x) // n
    if m == 0:
        return [], hop
    fr = x[:m * n].reshape(m, n)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    floor = np.percentile(db, 8)
    peak = np.percentile(db, 98)
    thr = max(floor + 10, peak - 32)
    on = db > thr
    # close short gaps (<120 ms), drop blips (<60 ms)
    segs, i = [], 0
    while i < m:
        if on[i]:
            j = i
            while j < m and on[j]:
                j += 1
            segs.append([i, j])
            i = j
        else:
            i += 1
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < 12:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    merged = [s for s in merged if s[1] - s[0] >= 6]
    return [(a * hop, b * hop) for a, b in merged], hop


def align_vad(phrases, x, dur):
    segs, _ = speech_segments(x)
    if not segs:
        segs = [(0.0, dur)]
    pauses = [(segs[i][1], segs[i + 1][0]) for i in range(len(segs) - 1) if segs[i + 1][0] - segs[i][1] >= 0.15]
    # speech-time axis
    def speech_before(t):
        s = 0.0
        for a, b in segs:
            if b <= t:
                s += b - a
            elif a < t:
                s += t - a
        return s

    def real_at(st):
        acc = 0.0
        for a, b in segs:
            if acc + (b - a) >= st:
                return a + (st - acc)
            acc += b - a
        return segs[-1][1]

    Ts = sum(b - a for a, b in segs)
    sy = [sum(syl(w) for w in p.split()) + .6 for p, _ in phrases]
    S = sum(sy)
    n, m = len(phrases), len(pauses)
    e = np.cumsum(sy)[:-1] / S * Ts                         # expected speech-time of each boundary
    q = [speech_before(a) for a, _ in pauses]
    plen = [b - a for a, b in pauses]
    sig = max(.35, .3 * Ts / max(1, n))
    INF = 1e18
    nb = n - 1
    dp = np.full((nb + 1, m + 1), INF)
    bk = np.zeros((nb + 1, m + 1), np.int8)
    dp[0, 0] = 0
    for k in range(nb + 1):
        for j in range(m + 1):
            if k == 0 and j == 0:
                continue
            best, how = INF, 0
            if k > 0 and j > 0:
                kind = phrases[k - 1][1]
                c = dp[k - 1, j - 1] + ((q[j - 1] - e[k - 1]) / sig) ** 2 - (0.8 if kind == 'sent' else .3) * min(1, plen[j - 1] / .3)
                if c < best:
                    best, how = c, 1
            if k > 0:
                kind = phrases[k - 1][1]
                c = dp[k - 1, j] + (6.0 if kind == 'sent' else 1.2 if kind == 'comma' else .3)
                if c < best:
                    best, how = c, 2
            if j > 0:
                c = dp[k, j - 1] + 1.4 * min(3, plen[j - 1] / .25)
                if c < best:
                    best, how = c, 3
            dp[k, j], bk[k, j] = best, how
    k, j, match = nb, m, {}
    while k > 0 or j > 0:
        h = bk[k, j]
        if h == 1:
            match[k - 1] = j - 1
            k, j = k - 1, j - 1
        elif h == 2:
            k -= 1
        else:
            j -= 1
    starts, ends = [segs[0][0]], []
    for b in range(nb):
        if b in match:
            pa, pb = pauses[match[b]]
            ends.append(pa)
            starts.append(pb)
        else:
            t = real_at(e[b])
            ends.append(t)
            starts.append(t)
    ends.append(segs[-1][1])
    out = []
    for i, (p, kind) in enumerate(phrases):
        a, b = starts[i], max(starts[i] + .05, ends[i])
        out.append(dict(text=p, kind=kind, start=a, end=b, words=_spread(p, a, b, segs)))
    return out


def _spread(text, a, b, segs):
    words = text.split()
    inner = [(max(a, s), min(b, t)) for s, t in segs if t > a and s < b] or [(a, b)]
    tot = sum(t - s for s, t in inner)
    wts = [syl(w) + .5 for w in words]
    W = sum(wts)
    out, acc = [], 0.0

    def at(x):
        r = 0.0
        for s, t in inner:
            if r + (t - s) >= x:
                return s + (x - r)
            r += t - s
        return inner[-1][1]
    for w, wt in zip(words, wts):
        s = at(acc / W * tot)
        acc += wt
        out.append(dict(w=w, start=s, end=at(acc / W * tot)))
    return out


# ------------------------------------------------------------------ whisper
def _asr_words(path):
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(os.environ.get('WHISPER_MODEL', 'base'), device='cpu', compute_type='int8')
        segs, _ = model.transcribe(path, word_timestamps=True, vad_filter=False)
        return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
    except Exception:
        pass
    try:
        import whisper
        m = whisper.load_model(os.environ.get('WHISPER_MODEL', 'base'))
        r = m.transcribe(path, word_timestamps=True)
        return [(w['word'].strip(), w['start'], w['end']) for s in r['segments'] for w in s.get('words', [])]
    except Exception:
        return None


def align_asr(phrases, asr):
    sw = [(pi, w) for pi, (p, _) in enumerate(phrases) for w in p.split()]
    a = [norm(w) for _, w in sw]
    b = [norm(w) for w, _, _ in asr]
    n, m = len(a), len(b)
    dp = np.zeros((n + 1, m + 1))
    dp[:, 0] = np.arange(n + 1)
    dp[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sub = 0 if a[i - 1] == b[j - 1] else (.5 if a[i - 1][:3] == b[j - 1][:3] else 1)
            dp[i, j] = min(dp[i - 1, j - 1] + sub, dp[i - 1, j] + 1, dp[i, j - 1] + 1)
    i, j, t = n, m, [None] * n
    while i > 0 and j > 0:
        sub = 0 if a[i - 1] == b[j - 1] else (.5 if a[i - 1][:3] == b[j - 1][:3] else 1)
        if dp[i, j] == dp[i - 1, j - 1] + sub:
            t[i - 1] = (asr[j - 1][1], asr[j - 1][2])
            i, j = i - 1, j - 1
        elif dp[i, j] == dp[i - 1, j] + 1:
            i -= 1
        else:
            j -= 1
    # interpolate gaps
    known = [k for k in range(n) if t[k]]
    if not known:
        return None
    for k in range(n):
        if t[k] is None:
            lo = max([q for q in known if q < k], default=None)
            hi = min([q for q in known if q > k], default=None)
            s = t[lo][1] if lo is not None else 0.0
            e = t[hi][0] if hi is not None else s + .3
            span = (hi if hi is not None else n) - (lo if lo is not None else -1)
            pos = k - (lo if lo is not None else -1)
            ts = s + (e - s) * (pos - 1) / span
            t[k] = (ts, ts + (e - s) / span)
    out = []
    for pi, (p, kind) in enumerate(phrases):
        ws = [(w, t[k]) for k, (pj, w) in enumerate(sw) if pj == pi]
        out.append(dict(text=p, kind=kind, start=ws[0][1][0], end=ws[-1][1][1],
                        words=[dict(w=w, start=s, end=e) for w, (s, e) in ws]))
    return out


def align(voice, phrases_text):
    """phrases_text: list of (text, kind). -> (phrases, duration, method)"""
    dur = duration(voice)
    if os.environ.get('NO_ASR') != '1':
        asr = _asr_words(voice)
        if asr:
            r = align_asr(phrases_text, asr)
            if r:
                return r, dur, 'whisper'
    return align_vad(phrases_text, decode(voice), dur), dur, 'script+pauses'
