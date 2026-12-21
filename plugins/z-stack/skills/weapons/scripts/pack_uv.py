"""True-shape UV packer: rasterise the islands, drop each at the lowest free spot, search for the largest scale.

    python3 pack_uv.py islands.npy packed.npy        (called by weapon_mesh.assemble; needs numpy, scipy, pillow)

in:  {material: [[Nx2 polygon, ...] per island]}
out: {material: [(quarter turns, scale, offset, position) per island]}, uv' = (turn(uv) - offset) * scale + position
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy import fft
from scipy import ndimage as nd

G = 1024
PAD = 2      # half gap in grid cells: 4 px on each side at 2048


def rot(p, k):
    x, y = p[:, 0], p[:, 1]
    return np.stack([(x, y), (-y, x), (-x, -y), (y, -x)][k], 1)


def mask(polys, s, k):
    q = [rot(p, k) * s * G for p in polys]
    lo = np.min([a.min(0) for a in q], 0)
    hi = np.max([a.max(0) for a in q], 0)
    w, h = (np.ceil(hi - lo).astype(int) + 2 * PAD + 2)
    im = Image.new('1', (int(w), int(h)))
    d = ImageDraw.Draw(im)
    for a in q:
        pts = [tuple(t) for t in (a - lo + PAD + .5)]
        d.polygon(pts, fill=1, outline=1)
    m = np.asarray(im)
    return nd.binary_dilation(m, iterations=PAD), lo


def attempt(isl, s):
    occ = np.zeros((G, G), bool)
    F = None
    n = 2 * G
    place = []
    skyline = 0
    for polys in isl:
        best = None
        if F is None:
            F = fft.rfft2(occ.astype(np.float32), (n, n), workers=4)
        for k in range(4):
            m, lo = mask(polys, s, k)
            h, w = m.shape
            if h >= G or w >= G:
                continue
            M = fft.rfft2(m[::-1, ::-1].astype(np.float32), (n, n), workers=4)
            c = fft.irfft2(F * M, (n, n), workers=4)[h - 1:G, w - 1:G]
            free = c < .5
            ys = np.flatnonzero(free.any(1))
            if len(ys) == 0:
                continue
            y = ys[0]
            x = int(np.argmax(free[y]))
            cost = (max(y + h, skyline), y + h * .5, x)
            if best is None or cost < best[0]:
                best = (cost, k, x, y, m, lo)
        if best is None:
            return None
        cost, k, x, y, m, lo = best
        occ[y:y + m.shape[0], x:x + m.shape[1]] |= m
        skyline = max(skyline, y + m.shape[0])
        F = None
        place.append((k, x, y, lo / (s * G)))
    return place


def solve(args):
    name, isl = args
    areas = []
    for polys in isl:
        areas.append(sum(abs(.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) for p in polys))
    ext = [np.ptp(np.concatenate(p), axis=0).max() for p in isl]
    hi = (1 / sum(areas)) ** .5
    best = None
    for wa, we in ((1, .6), (1, 0), (.3, 1), (1, .25)):
        order = np.argsort([-(wa * a ** .5 + we * e) for a, e in zip(areas, ext)])
        si = [isl[i] for i in order]
        s = best[0] * 1.012 if best else hi * .70
        while best is None:                     # few long islands need a smaller start
            r = attempt(si, s)
            if r:
                best = s, r, order
            s *= 1.012 if r else .9
        miss = 0
        while miss < 3:
            r = attempt(si, s)
            if r:
                best, miss = (s, r, order), 0
            else:
                miss += 1
            s *= 1.012
    s, r, order = best
    out = [None] * len(isl)
    for i, (k, x, y, off) in zip(order, r):
        out[i] = (k, s, off, ((x + PAD + .5) / G, (y + PAD + .5) / G))
    return name, out, s * s * sum(areas)


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    d = np.load(src, allow_pickle=True).item()
    res = {}
    with ProcessPoolExecutor(max(1, min(4, len(d)))) as ex:
        for name, out, cov in ex.map(solve, d.items()):
            res[name] = out
            print(name, len(out), 'islands, coverage %.3f' % cov)
    np.save(dst, res, allow_pickle=True)
