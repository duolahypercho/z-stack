#!/usr/bin/env python3
"""Compares a weapon render with its reference picture. Needs numpy and pillow (silhouette also scipy).

    python3 match_reference.py silhouette ref.png clay.png --out overlay.png [--mask ref_mask.png | --threshold 0.08]
    python3 match_reference.py sheet      ref.png render.png --out sheet.png [--crop X0 Y0 X1 Y1]
    python3 match_reference.py tones      ref.png render.png --regions regions.json
    python3 match_reference.py directions ref.png render.png --mirror reflect.npz [--box X0 Y0 X1 Y1]

Boxes and regions are pixels of the reference picture; the render is resized to it. The two pictures must share the
same framing. `directions` needs the file written by `weapon_blender.py reflect` for the same camera.
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image

LUMA = (.2126, .7152, .0722)


def load(ref, render):
    a = Image.open(ref).convert('RGB')
    b = Image.open(render).convert('RGB')
    if abs(a.width / a.height - b.width / b.height) > .01:
        sys.exit('the pictures have different proportions: %s and %s' % (a.size, b.size))
    return a, b.resize(a.size, Image.LANCZOS)


def sheet(a):
    r, m = load(a.ref, a.render)
    box = tuple(a.crop) if a.crop else (0, 0) + r.size
    r, m = r.crop(box), m.crop(box)
    tall = r.width >= r.height
    o = Image.new('RGB', (r.width, 2 * r.height + 8) if tall else (2 * r.width + 8, r.height), (255, 0, 255))
    o.paste(r, (0, 0))
    o.paste(m, (0, r.height + 8) if tall else (r.width + 8, 0))
    o.save(a.out)
    print('wrote %s: reference %s, render %s' % (a.out, *(('above', 'below') if tall else ('left', 'right'))))


def silhouette(a):
    """Overlap and edge distance between the reference's outline and the clay render's alpha."""
    from scipy import ndimage as nd
    ref = Image.open(a.ref).convert('RGB')
    m = np.asarray(Image.open(a.render).convert('RGBA').resize(ref.size, Image.LANCZOS))[..., 3] > 127
    p = np.asarray(ref, float) / 255
    if a.mask:
        r = np.asarray(Image.open(a.mask).convert('L').resize(ref.size, Image.NEAREST)) > 127
    else:                                                   # weapon = whatever differs from the blurred backdrop
        far = ~nd.binary_dilation(m, iterations=25)
        w = nd.gaussian_filter(far.astype(float), 60)
        back = np.stack([nd.gaussian_filter(p[..., i] * far, 60) / np.maximum(w, 1e-4) for i in range(3)], -1)
        r = nd.binary_opening(nd.binary_closing(np.abs(p - back).max(-1) > a.threshold, iterations=2))
        lab, n = nd.label(r)
        r = np.isin(lab, 1 + np.flatnonzero(nd.sum(r, lab, range(1, n + 1)) > r.size * 3e-4))
    edge = lambda q: q ^ nd.binary_erosion(q)
    d = nd.distance_transform_edt(~edge(r))[edge(m)]
    o = p * .8
    o[edge(r)] = (1, 0, 1)
    o[edge(m)] = (0, 1, 1)
    Image.fromarray((o * 255).astype('uint8')).save(a.out)
    print('overlap (IoU) %.4f, model edge to reference edge: median %.2f px, 90%% within %.2f px' % ((m & r).sum() / (m | r).sum(), np.median(d), np.percentile(d, 90)))
    print('wrote %s: model cyan, reference magenta. Check the magenta outline first: a bad mask makes a good model look wrong' % a.out)


def tones(a):
    r, m = (np.asarray(q, float) for q in load(a.ref, a.render))
    print('%-14s %-32s %-32s %s' % ('region', 'reference p10/50/90 (rgb)', 'render', 'median change'))
    worst = []
    for name, (x0, y0, x1, y1) in json.load(open(a.regions)).items():
        row, mid = [], []
        for q in (r, m):
            p = q[y0:y1, x0:x1].reshape(-1, 3)
            t = np.percentile(p @ LUMA, (10, 50, 90))
            row.append('%3d %3d %3d (%3d %3d %3d)' % (*t, *np.median(p, 0)))
            mid.append(t[1])
        worst.append((abs(mid[1] - mid[0]), name))
        print('%-14s %-32s %-32s %+d' % (name, *row, mid[1] - mid[0]))
    print('furthest off:', ', '.join('%s (%d)' % (n, d) for d, n in sorted(worst, reverse=True)[:4]))


def directions(a):
    """Median brightness by where the surface mirrors. A dark cell in the render that is bright in the reference names a missing light."""
    r, m = (np.asarray(q, float).max(-1) for q in load(a.ref, a.render))
    z = np.load(a.mirror)
    d, ok = z['mirror'].astype(float), z['ok'].copy()
    if ok.shape != r.shape:
        sys.exit('run reflect with --size %dx%d' % (r.shape[1], r.shape[0]))
    if a.box:
        x0, y0, x1, y1 = a.box
        keep = np.zeros_like(ok)
        keep[y0:y1, x0:x1] = True
        ok &= keep
    off = np.degrees(np.arccos(np.clip(d[..., 2], -1, 1)))
    lean = (np.degrees(np.arctan2(d[..., 1], d[..., 0])) + 22.5) % 360
    names = ('right', 'up-right', 'up', 'up-left', 'left', 'down-left', 'down', 'down-right')
    print('cells: pixels / reference / render. Rows: angle between the mirrored direction and the line back to the camera')
    print('degrees  ' + ''.join('%16s' % n for n in names))
    gaps = []
    for lo, hi in ((0, 10), (10, 25), (25, 45), (45, 70), (70, 100), (100, 180)):
        t = '%3d-%-4d ' % (lo, hi)
        for k, n in enumerate(names):
            q = ok & (off >= lo) & (off < hi) & (lean >= 45 * k) & (lean < 45 * k + 45)
            c = int(q.sum())
            if c <= 25:
                t += '%16s' % '-'
                continue
            x, y = np.median(r[q]), np.median(m[q])
            gaps.append(((x - y) * c, n, lo, hi, x, y))
            t += '%16s' % ('%d/%d/%d' % (c, x, y))
        print(t)
    print('biggest missing light:')
    for g, n, lo, hi, x, y in sorted(gaps, reverse=True)[:4]:
        if g > 0:
            print('  %d-%d degrees off, towards %s: reference %d, render %d' % (lo, hi, n, x, y))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name, fn in (('silhouette', silhouette), ('sheet', sheet), ('tones', tones), ('directions', directions)):
        p = sub.add_parser(name)
        p.add_argument('ref')
        p.add_argument('render')
        p.set_defaults(fn=fn)
        if name == 'silhouette':
            p.add_argument('--out', required=True)
            p.add_argument('--mask', help='white weapon on black, when the backdrop is not plain')
            p.add_argument('--threshold', type=float, default=.08)
        elif name == 'sheet':
            p.add_argument('--out', required=True)
            p.add_argument('--crop', type=int, nargs=4)
        elif name == 'tones':
            p.add_argument('--regions', required=True)
        else:
            p.add_argument('--mirror', required=True)
            p.add_argument('--box', type=int, nargs=4)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
