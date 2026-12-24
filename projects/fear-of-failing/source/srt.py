"""captions.en.srt from the same caption table that draws the picture"""
import scene


def f(t):
    ms = min(19999, round(t*1000)); return '%02d:%02d:%02d,%03d' % (ms//3600000, ms//60000 % 60, ms//1000 % 60, ms % 1000)


open('../output/captions.en.srt', 'w').write('\n'.join('%d\n%s --> %s\n%s\n' % (i+1, f(c['start']), f(c['end']), '\n'.join(''.join(s for s, _ in l[2]) for l in c['lines'])) for i, c in enumerate(scene.CAPTIONS)))
