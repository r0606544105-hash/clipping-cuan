"""STILLRISE brand kit: avatar, banner, watermark, logo sting (9:16) and channel text."""
import math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import make_concepts as C
from make_concepts import font, grad, glow, figure, cheer, circle, ANTON, POP, INTER
from rig import smooth

OUT = Path(__file__).resolve().parent/'stillrise'; OUT.mkdir(exist_ok=True)
CYAN = (127, 220, 255)
BG0, BG1 = (8, 12, 22), (16, 32, 54)


def stairs(d, x0, y0, step_w, step_h, n, width, col=CYAN, upto=None):
    pts = [(x0 - step_w, y0)]
    x, y = x0, y0
    for i in range(n):
        pts += [(x, y), (x, y - step_h)]
        y -= step_h
        pts.append((x + step_w, y)); x += step_w
    if upto is not None:
        k = max(2, int(len(pts)*upto)); pts = pts[:k]
    d.line(pts, col, width, joint='curve')
    return x, y


def avatar(size=1024):
    im = C.avatar_stillrise()
    return im.resize((size, size), Image.LANCZOS)


def banner():
    b = grad((2560, 1440), BG0, BG1)
    d = ImageDraw.Draw(b)
    # faint full-width stairs for TV / desktop edges
    for i, a in ((0, .10), (1, .06)):
        lay = Image.new('RGBA', b.size); dl = ImageDraw.Draw(lay)
        stairs(dl, 80 + i*300, 1360 - i*120, 260, 120, 9, 10, (*CYAN, round(255*a)))
        b.paste(lay, (0, 0), lay)
    # safe area 1546 x 423 centred at (1280, 720)
    av = circle(avatar(), 330)
    f = font(ANTON, 230)
    name = 'STILLRISE'
    tw = d.textlength(name, font=f)
    total = 330 + 50 + tw
    x0 = 1280 - total/2
    glow(b, x0 + 165, 720, 230, CYAN, .18)
    b.paste(av, (round(x0), 555), av)
    d.text((x0 + 380, 548), name, font=f, fill=(255, 255, 255))
    d.text((x0 + 386, 820), 'THEY LAUGHED.  I KEPT GOING.', font=font(POP, 50), fill=CYAN)
    d.text((1280, 1010), 'NEW COMEBACK STORY EVERY DAY', font=font(POP, 34), fill=(150, 165, 185), anchor='mm')
    return b


def watermark():
    im = Image.new('RGBA', (150, 150))
    big = Image.new('RGBA', (600, 600))
    d = ImageDraw.Draw(big)
    d.ellipse((0, 0, 599, 599), (8, 12, 22, 210))
    stairs(d, 150, 450, 90, 80, 3, 26)
    lay = Image.new('RGB', (1024, 1024), (0, 0, 0))
    figure(lay, cheer(), 765, 200, .45, '#7fdcff', '#7fdcff')
    m = lay.convert('L').point(lambda v: 255 if v > 60 else 0).crop((620, 20, 900, 360)).resize((150, 182))
    big.paste((255, 255, 255, 255), (330, 70), m)
    return big.resize((150, 150), Image.LANCZOS)


def sting(path, secs=2.0, fps=60):
    """Logo sting, 9:16: the stairs draw up, the figure pops on top, the word lands."""
    tmp = OUT/'_frames'; tmp.mkdir(exist_ok=True)
    av = avatar()
    for i in range(int(secs*fps)):
        t = i/fps
        im = grad((1080, 1920), BG0, BG1)
        d = ImageDraw.Draw(im)
        q = smooth(t/.7)
        x, y = 260, 1040
        stairs(d, x, y, 150, 130, 4, 24, upto=q)
        if t > .55:
            k = smooth((t - .55)/.25)
            lay = Image.new('RGB', (1024, 1024), (0, 0, 0))
            figure(lay, cheer(), 765, 200, .45, '#7fdcff', '#7fdcff')
            fig = lay.crop((560, 0, 980, 400))
            mask = fig.convert('L').point(lambda v: min(255, v*2))
            sc = .6 + .4*k
            fig = fig.resize((round(420*sc), round(400*sc))); mask = mask.resize(fig.size)
            im.paste(fig, (round(785 - 205*sc), round(520 + 4 - 330*sc)), mask.point(lambda v: round(v*k)))
        if t > .8:
            k = smooth((t - .8)/.3)
            f = font(ANTON, round(190*(1.15 - .15*k)))
            lay = Image.new('RGBA', im.size); dl = ImageDraw.Draw(lay)
            dl.text((540, 1250), 'STILLRISE', font=f, fill=(255, 255, 255, round(255*k)), anchor='mm')
            dl.text((540, 1390), 'THEY LAUGHED. I KEPT GOING.', font=font(POP, 44), fill=(*CYAN, round(255*smooth((t - 1.05)/.3))), anchor='mm')
            im.paste(lay, (0, 0), lay)
        if t < 1/fps*2 or t > secs - .25:
            a = 1 if t < 1/fps*2 else (t - (secs - .25))/.25
            im = Image.blend(im, Image.new('RGB', im.size, BG0), min(1, a))
        im.save(tmp/f'{i:04d}.png')
    # tiny whoosh + hit, original procedural sound
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', str(tmp/'%04d.png'),
                    '-f', 'lavfi', '-i', f'anoisesrc=d={secs}:c=pink:a=0.4,bandpass=f=1800:width_type=o:w=2,afade=t=in:d=0.5,afade=t=out:st=0.55:d=0.3,volume=0.5',
                    '-f', 'lavfi', '-i', f'sine=f=55:d=1.2,afade=t=out:st=0:d=1.2,adelay=800|800,volume=1.8',
                    '-filter_complex', '[1][2]amix=inputs=2:normalize=0,loudnorm=I=-18:TP=-2[a]', '-map', '0:v', '-map', '[a]',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-c:a', 'aac', '-b:a', '192k', '-shortest', str(path)], check=True)
    for p in tmp.iterdir(): p.unlink()
    tmp.rmdir()


avatar(800).save(OUT/'stillrise_avatar_800.png')
avatar(1024).save(OUT/'stillrise_avatar_1024.png')
banner().save(OUT/'stillrise_banner_2560x1440.png')
watermark().save(OUT/'stillrise_watermark_150.png')
sting(OUT/'stillrise_logo_sting_9x16.mp4')
# preview sheet
pv = Image.new('RGB', (2000, 1300), (16, 17, 21))
pv.paste(banner().resize((1280, 720), Image.LANCZOS), (40, 40))
d = ImageDraw.Draw(pv)
d.rectangle((40 + 1280/2 - 1546/4, 40 + 360 - 423/4, 40 + 1280/2 + 1546/4, 40 + 360 + 423/4), outline=(255, 90, 90), width=2)
d.text((40, 772), 'banner 2560x1440 (merah = area aman di HP)', font=font(POP, 26), fill=(150, 156, 166))
for i, s in enumerate((300, 160, 88)):
    c = circle(avatar(), s); pv.paste(c, (1400 + [0, 330, 520][i], 60 + (300 - s)//2), c)
d.text((1400, 380), 'foto profil', font=font(POP, 26), fill=(150, 156, 166))
wm = watermark(); pv.paste(wm.resize((150, 150)), (1400, 460), wm.resize((150, 150)))
d.text((1400, 625), 'watermark 150x150', font=font(POP, 26), fill=(150, 156, 166))
d.text((40, 860), 'STILLRISE', font=font(ANTON, 150), fill=(255, 255, 255))
d.text((44, 1060), '@stillrise  ·  They laughed. I kept going.', font=font(POP, 44), fill=CYAN)
pv.save(OUT/'stillrise_preview.jpg', quality=92)
