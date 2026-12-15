"""Render the picture track: 1080x1920, 60 fps, high-quality H.264 (STRICT rig checks on)."""
import subprocess, sys, time
from pathlib import Path
import scene, story as S
out = Path(sys.argv[1])
W, H, FPS = 1080, 1920, 60
n = round(FPS*S.DURATION)
for i in range(n):              # validate every pose before encoding
    t = i/FPS
    S.budi(t)
    if S.mom_visible(t): S.mom(t)
    for k in range(3):
        if S.customer_visible(k, t): S.cust(k, t)
cmd = ['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24',
       '-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','medium',
       '-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
t0 = time.time()
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
    for i in range(n):
        p.stdin.write(scene.frame(i/FPS, W).tobytes())
        if i % 240 == 0: print(f'{i/FPS:5.1f}s  {time.time()-t0:6.1f}s', flush=True)
    p.stdin.close(); p.wait()
print('done', out, time.time()-t0)
