# usage: python scripts/words_fallback.py <voice.wav> <SCRIPT.md> <words.json>
# Fallback for words_from_voice.py when faster-whisper cannot be installed or its model cannot be downloaded
# (e.g. huggingface.co blocked). SCRIPT.md lines must be numbered ("1. ..."). Timings are approximate (+-0.2 s).
# Word timings without an ASR model. Voiced stretches come from ffmpeg silencedetect. The pauses are matched to the
# script's punctuation breaks by dynamic programming (monotonic, each chunk between matched anchors should keep the
# speaker's average syllable rate), then words are spread over each chunk's voiced time by syllable count.
import json, math, re, subprocess, sys
wav, script, out = sys.argv[1:4]
lines = [re.sub(r"^\d+\.\s*", "", l).strip() for l in open(script, encoding="utf-8") if re.match(r"^\d+\.", l)]
log = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "silencedetect=noise=-38dB:d=0.1", "-f", "null", "-"], capture_output=True, text=True).stderr
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True).stdout)
ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]; se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
sil = [(s, se[i] if i < len(se) else dur) for i, s in enumerate(ss)]
voiced, t = [], 0.0
for s, e in sil:
    if s - t > 0.05: voiced.append((t, s))
    t = max(t, e)
if dur - t > 0.05: voiced.append((t, dur))
syl = lambda w: max(1, len(re.findall(r"[aiueo]+", re.sub(r"ng", "n", w.lower()))))
words = [{"w": w, "beat": bi, "n": syl(w)} for bi, l in enumerate(lines, 1) for w in l.split()]
cum = [0]
for w in words: cum.append(cum[-1] + w["n"])
B = [i + 1 for i, w in enumerate(words[:-1]) if re.search(r"[,.?!]$", w["w"])]   # word index after a break
R = len(voiced)
vcum = [0.0]
for a, b in voiced: vcum.append(vcum[-1] + b - a)
rate = vcum[-1] / cum[-1]
# anchors: (pause k = after voiced region k, i.e. between voiced[k-1] and voiced[k]) <-> (word index)
A = [(0, 0)] + [(k, j) for k in range(1, R) for j in B] + [(R, len(words))]
def cost(a, b):
    (k0, j0), (k1, j1) = a, b
    if k1 <= k0 or j1 <= j0: return math.inf
    S = cum[j1] - cum[j0]; T = vcum[k1] - vcum[k0]
    c = S * math.log((T / S) / rate) ** 2 * 10
    c += 2.0 * (k1 - k0 - 1)                                       # pauses left inside the chunk (mid-phrase pauses)
    c += sum(2.0 if re.search(r"[.?!]$", words[j - 1]["w"]) else 0.8 for j in B if j0 < j < j1)                    # breaks without a pause
    return c
best = {A[0]: (0.0, None)}
for b in A[1:]:
    bb = (math.inf, None)
    for a, (ca, _) in best.items():
        c = ca + cost(a, b)
        if c < bb[0]: bb = (c, a)
    best[b] = bb
chain, n = [], A[-1]
while n is not None: chain.append(n); n = best[n][1]
chain.reverse()
def vt_to_t(x):
    for a, b in voiced:
        if x <= b - a + 1e-9: return a + x
        x -= b - a
    return voiced[-1][1]
for (k0, j0), (k1, j1) in zip(chain, chain[1:]):
    T0, T1, S = vcum[k0], vcum[k1], cum[j1] - cum[j0]
    for j in range(j0, j1):
        u0 = (cum[j] - cum[j0]) / S; u1 = (cum[j + 1] - cum[j0]) / S
        words[j]["s"] = vt_to_t(T0 + (T1 - T0) * u0 + 1e-6); words[j]["e"] = vt_to_t(T0 + (T1 - T0) * u1 - 1e-6)
json.dump([{"w": w["w"],  # the script spelling, punctuation kept (captions break on it)
            "s": round(w["s"], 3), "e": round(w["e"], 3), "beat": w["beat"]} for w in words], open(out, "w"), ensure_ascii=False, indent=0)
print(len(words), "words,", R, "voiced stretches,", round(rate, 3), "s/syl, anchors:", len(chain) - 2)
for bi in range(1, len(lines) + 1):
    ws = [w for w in words if w["beat"] == bi]; print(bi, round(ws[0]["s"], 2), round(ws[-1]["e"], 2), ws[0]["w"], "...", ws[-1]["w"])
