"""Large stills from source: python3 sheetof.py OUT t,t,... [w]"""
import sys
from multiprocessing import Pool
from PIL import Image
import scene


def one(a):
    return scene.frame(a[0], a[1], 2)


if __name__ == '__main__':
    ts = [float(x) for x in sys.argv[2].split(',')]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 400
    with Pool() as p:
        f = p.map(one, [(t, w) for t in ts])
    n = min(5, len(f)); h = f[0].height; b = Image.new('RGB', (n*w, -(-len(f)//n)*h))
    for i, im in enumerate(f):
        b.paste(im, (i % n*w, i//n*h))
    b.save(sys.argv[1], quality=90)
