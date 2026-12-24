"""Draft sheet drawn from source on every core: python3 par.py OUT t0 t1 step [cols] [thumb_w]"""
import sys
from multiprocessing import Pool
from PIL import Image, ImageDraw
import scene


def one(a):
    t, w = a
    return scene.frame(t, 540).resize((w, round(w*16/9)), Image.Resampling.LANCZOS)


if __name__ == '__main__':
    out, t0, t1, st = sys.argv[1], *map(float, sys.argv[2:5])
    cols = int(sys.argv[5]) if len(sys.argv) > 5 else 10; tw = int(sys.argv[6]) if len(sys.argv) > 6 else 180
    ts = [round(t0+i*st, 3) for i in range(round((t1-t0)/st))]; th = round(tw*16/9)
    b = Image.new('RGB', (cols*tw, (len(ts)+cols-1)//cols*(th+16)), '#222'); d = ImageDraw.Draw(b)
    with Pool() as pool:
        for i, im in enumerate(pool.imap(one, [(t, tw) for t in ts], 4)):
            x, y = i % cols*tw, i//cols*(th+16); b.paste(im, (x, y+16)); d.text((x+3, y+2), f'{t0+i*st:.2f}', fill='white')
    b.save(out, quality=90)
