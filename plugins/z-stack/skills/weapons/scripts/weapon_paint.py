"""Paints a weapon's PBR maps from its baked source maps (outside Blender: numpy, scipy, numba, pillow).

    import weapon_paint as wp
    sh = wp.Sheet('maps', 'gold')
    wp.metal(sh, 'textures', 'gold', seed=7, dark=('dark', 'hidden'))
    sh = wp.Sheet('maps', 'walnut')
    wp.wood(sh, 'textures', seed=41)

Texels are addressed in the same reference pixels as the model, so a feature is drawn once and has no seams:
press or engrave with `sh.h -= sh.is_('receiver') * .15e-3 * wp.stamp(wp.seg(sh.u, sh.v, points) - .4, .8)` before the recipe.
Writes <material>_basecolor.png, _normal.png (OpenGL, +Y up) and _orm.png (occlusion, roughness, metal).
"""
import json
import os

import numpy as np
from numba import njit, prange
from PIL import Image
from scipy import ndimage as nd


# --------------------------------------------------------------------------------------- noise
@njit(fastmath=True)
def _h(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 974634777) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
    h = ((h ^ (h >> 16)) * 2654435761) & 0xffffffff
    return h ^ (h >> 15)


@njit(fastmath=True)
def _g(h, x, y, z):
    h &= 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if h in (12, 14) else z)
    return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)


@njit(parallel=True, fastmath=True)
def noise(x, y, z, s):
    """Perlin noise, roughly -1..1."""
    out = np.empty(x.shape[0], np.float32)
    for n in prange(x.shape[0]):
        i, j, k = int(np.floor(x[n])), int(np.floor(y[n])), int(np.floor(z[n]))
        a, b, c = x[n] - i, y[n] - j, z[n] - k
        u, v, w = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10), c * c * c * (c * (c * 6 - 15) + 10)
        r = 0.0
        for di in (0, 1):
            for dj in (0, 1):
                for dk in (0, 1):
                    r += (u if di else 1 - u) * (v if dj else 1 - v) * (w if dk else 1 - w) * _g(_h(i + di, j + dj, k + dk, s), a - di, b - dj, c - dk)
        out[n] = r * 1.15
    return out


def fbm(x, y, z, s, o=4, g=.5):
    r, a, t = 0, 1, 0
    for i in range(o):
        f = 2.03 ** i
        r = r + a * noise(x * f, y * f, z * f, s + i * 17)
        t += a
        a *= g
    return r / t


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = t[:, None] if np.ndim(t) else t
    return a * (1 - t) + np.asarray(b, np.float32) * t


# ------------------------------------------------------------------------------------- 2D shapes
def rrect(u, v, cu, cv, hu, hv, r):
    a, b = np.abs(u - cu) - hu + r, np.abs(v - cv) - hv + r
    return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r


def seg(u, v, pts):
    d = np.full(u.shape, 1e9, np.float32)
    for (a, b), (c, e) in zip(pts[:-1], pts[1:]):
        t = np.clip(((u - a) * (c - a) + (v - b) * (e - b)) / ((c - a) ** 2 + (e - b) ** 2), 0, 1)
        d = np.minimum(d, np.hypot(u - a - t * (c - a), v - b - t * (e - b)))
    return d


def stamp(d, w):
    """1 inside a shape, 0 outside, with a rounded shoulder w wide."""
    return ss(0, w, -d)


@njit(fastmath=True)
def strokes(h, m, lab, pts, start, width, depth, tone):
    """Grooves with raised lips; every stroke stays on the UV island it starts on."""
    H, W = h.shape
    for s in range(len(start) - 1):
        a, b = start[s], start[s + 1]
        w = width[s]
        l0 = lab[int(pts[a, 1]), int(pts[a, 0])]
        n = b - a - 1
        for i in range(a, b - 1):
            x0, y0, x1, y1 = pts[i, 0], pts[i, 1], pts[i + 1, 0], pts[i + 1, 1]
            R = 3.2 * w + 1
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy + 1e-6
            f0 = 1 - abs(2 * (i - a) / n - 1) ** 3
            for y in range(max(0, int(min(y0, y1) - R)), min(H, int(max(y0, y1) + R) + 1)):
                for x in range(max(0, int(min(x0, x1) - R)), min(W, int(max(x0, x1) + R) + 1)):
                    if lab[y, x] != l0:
                        continue
                    t = ((x - x0) * dx + (y - y0) * dy) / L2
                    if t < 0 or t > 1.0001:
                        continue
                    d = abs((x - x0) * dy - (y - y0) * dx) / L2 ** .5 / w
                    g = np.exp(-d * d) - .32 * np.exp(-(d - 1.9) ** 2 * 1.6)
                    h[y, x] -= depth[s] * g * (.25 + .75 * f0)
                    q = tone[s] * np.exp(-d * d) * (.25 + .75 * f0)
                    if q > m[y, x]:
                        m[y, x] = q


@njit(fastmath=True)
def dents(h, m, lab, cx, cy, r, depth, seed):
    H, W = h.shape
    for s in range(len(cx)):
        l0 = lab[cy[s], cx[s]]
        R = r[s]
        e = .55 + .45 * ((seed[s] * 7919) % 97) / 97
        an = ((seed[s] * 104729) % 628) / 100
        ca, sa = np.cos(an), np.sin(an)
        Q = int(2 * R + 2)
        for y in range(max(0, cy[s] - Q), min(H, cy[s] + Q + 1)):
            for x in range(max(0, cx[s] - Q), min(W, cx[s] + Q + 1)):
                if lab[y, x] != l0:
                    continue
                a, b = (x - cx[s]) * ca + (y - cy[s]) * sa, (-(x - cx[s]) * sa + (y - cy[s]) * ca) / e
                d = (a * a + b * b) ** .5 / R
                d *= 1 + .18 * np.sin(3 * np.arctan2(b, a) + an)
                h[y, x] -= depth[s] * (np.exp(-d * d * 1.6) - .22 * np.exp(-(d - 1.35) ** 2 * 9))
                q = np.exp(-d * d * 1.2)
                if q > m[y, x]:
                    m[y, x] = q


class Sheet:
    """The baked texels of one material: position (u, v, x in reference pixels), normal (nx, ny, nz), region, occlusion, edges.

    `h` is the painted height in metres; everything per texel is a flat array over the covered texels."""
    def __init__(self, maps, mat):
        ld = lambda k: np.load(f'{maps}/{k}_{mat}.npy')
        sp = json.load(open(f'{maps}/space.json'))
        self.name, self.S, side = mat, sp['S'], sp['side']
        self.regions = sp['regions']
        pos = ld('pos')
        self.cov = pos[..., 2] > 5
        self.R = pos.shape[0]
        c = self.cov
        p = pos[c] - 10
        S = self.S
        self.x, self.u, self.v = side * p[:, 0] / S, sp['u0'] - side * p[:, 1] / S, sp['v0'] - p[:, 2] / S
        self.region = np.rint(ld('region')[c]).astype(int)
        n = ld('nrm')[c] - 2
        self.nx, self.ny, self.nz = n[:, 0], n[:, 1], n[:, 2]

        def soft(k):
            a = ld(k)
            if k != 'tan' and a.max() > 1.5:
                ok, a = a > .5, np.clip(a - 1, 0, 1)
            else:
                ok = (a.sum(-1) > .1) if a.ndim == 3 else nd.zoom(c, a.shape[0] / self.R, order=0)
            i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True)
            a = a[i[0], i[1]]
            f = self.R // a.shape[0]
            if f > 1:
                a = nd.zoom(a, (f, f, 1) if a.ndim == 3 else f, order=1, grid_mode=True, mode='nearest')
            return a
        self.tan = soft('tan') * 2 - 1
        g = lambda k, s: nd.gaussian_filter(soft(k), s)[c]
        self.ao, self.aos, self.edge = g('ao', 1.5), g('aos', 1.3), 1 - g('cvx', 1.0)
        # texel size in metres, from the position map
        d = np.linalg.norm(pos[:, 1:] - pos[:, :-1], axis=2)
        d = d[c[:, 1:] & c[:, :-1]]
        self.ts = float(np.median(d))
        self.lab = nd.label(c)[0].astype(np.int32)
        self.h = np.zeros(c.sum(), np.float32)   # metres
        self.iy, self.ix = np.nonzero(c)
        print(mat, 'texels', c.sum(), 'texel %.4f mm' % (self.ts * 1e3), flush=True)

    def is_(self, *names):
        """Mask of the texels in these regions; names the weapon does not have are ignored."""
        return np.isin(self.region, [self.regions.index(n) for n in names if n in self.regions])

    def slope_noise(self, sx, su, sv, slope, seed, where=None, o=1):
        """Add noise with feature sizes in ref px and a given typical surface slope."""
        n = fbm(self.u / su, self.v / sv, self.x / sx, seed, o)
        a = slope * min(sx, su, sv) * self.S / 3
        self.h += n * a if where is None else n * a * where

    def scratch_layers(self, rng, specs, dent_n, dent_r, dent_d):
        """Scratches per spec (count, length mm, width mm, depth mm, strength) and dents, most of them on edges. Returns both masks."""
        hh = np.zeros((self.R, self.R), np.float32)
        mm = np.zeros_like(hh)
        dm = np.zeros_like(hh)
        k = 1e-3 / self.ts  # texels per mm
        N = len(self.ix)
        for count, (l0, l1), (w0, w1), (d0, d1), (t0, t1) in specs:
            pts, start, W, D, T = [], [0], [], [], []
            idx = rng.integers(0, N, count)
            for i in idx:
                L = np.exp(rng.uniform(np.log(l0), np.log(l1))) * k
                m = max(3, int(L / 14))
                a = rng.uniform(0, 2 * np.pi)
                cur = rng.normal(0, .5) / m
                q = np.array([self.ix[i], self.iy[i]], float)
                for _ in range(m + 1):
                    pts.append(np.clip(q, 0, self.R - 1))
                    q = q + (L / m) * np.array([np.cos(a), np.sin(a)])
                    a += cur + rng.normal(0, .02)
                start.append(len(pts))
                W.append(rng.uniform(w0, w1) * k)
                D.append(rng.uniform(d0, d1) * 1e-3)
                T.append(rng.uniform(t0, t1))
            strokes(hh, mm, self.lab, np.array(pts, np.float32), np.array(start), np.array(W, np.float32), np.array(D, np.float32), np.array(T, np.float32))
        w = np.clip(self.edge * 3, 0, 1) ** 1.5 + .012
        i = rng.choice(N, dent_n, p=w / w.sum())
        r = np.exp(rng.uniform(np.log(dent_r[0]), np.log(dent_r[1]), dent_n)) * k
        dents(hh, dm, self.lab, self.ix[i], self.iy[i], r.astype(np.float32), (r / k * rng.uniform(*dent_d, dent_n) * 1e-3).astype(np.float32),
              rng.integers(1, 1 << 20, dent_n))
        self.h += hh[self.cov]
        return mm[self.cov], dm[self.cov]

    def finish(self, out, base, rough, metal, res=2048):
        """Write the maps: linear base colour (n x 3), roughness and metal per texel."""
        name, R, c = self.name, self.R, self.cov
        if R % res:
            raise ValueError('bake size %d is not a multiple of %d' % (R, res))
        os.makedirs(out, exist_ok=True)
        near = nd.distance_transform_edt(~c, return_distances=False, return_indices=True)

        def full(a):
            f = np.zeros((R, R) + a.shape[1:], np.float32)
            f[c] = a
            return f[near[0], near[1]]
        h = full(self.h)
        # slopes: baked rounded-edge normal plus the painted height
        t = self.tan[near[0], near[1]]
        z = np.maximum(t[..., 2], .15)
        gx = -t[..., 0] / z + np.gradient(h, axis=1) / self.ts
        gy = -t[..., 1] / z + np.gradient(h, axis=0) / self.ts
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        f = R // res
        dn = lambda a: a.reshape(res, f, res, f, *a.shape[2:]).mean((1, 3))
        n = dn(n)
        ln = np.linalg.norm(n, axis=-1)
        n /= ln[..., None]
        var = np.clip((1 - ln) / ln, 0, .12)          # detail lost in the smaller map becomes roughness
        ro = dn(full(rough))
        ro = np.clip(np.sqrt(ro ** 2 + .55 * var), .06, 1)
        b = np.clip(dn(full(base)), 0, 1)
        me = dn(full(metal))
        ao = dn(full(np.clip(self.ao, 0, 1)))
        srgb = np.where(b <= .0031308, b * 12.92, 1.055 * b ** (1 / 2.4) - .055)
        rng = np.random.default_rng(5)
        q8 = lambda a: np.clip(np.floor(a * 255 + rng.random(a.shape)), 0, 255).astype('uint8')[::-1]
        Image.fromarray(q8(srgb)).save(f'{out}/{name}_basecolor.png')
        Image.fromarray(q8(n * .5 + .5)).save(f'{out}/{name}_normal.png')
        Image.fromarray(q8(np.stack([ao, ro, me], -1))).save(f'{out}/{name}_orm.png')
        print(name, 'base', b.mean((0, 1)).round(3), 'rough %.3f' % ro.mean(), flush=True)


# --------------------------------------------------------------------------------------- finishes
# linear colours: plating, its warm variation, bare worn edge, dirt in the joints; polish and how much wear bares the edge
METALS = {
    'gold': dict(base=(.985, .540, .135), warm=(.945, .455, .082), worn=(1.0, .71, .29), dirt=(.23, .088, .019), rough=.070, bare=.55),
    'steel': dict(base=(.560, .555, .540), warm=(.500, .480, .450), worn=(.70, .69, .67), dirt=(.080, .066, .052), rough=.200, bare=.55),
    'blued': dict(base=(.045, .050, .060), warm=(.060, .055, .055), worn=(.420, .405, .380), dirt=(.022, .018, .014), rough=.230, bare=.75),
}


def metal(sh, out, finish='gold', seed=7, engraved=None, brushed=(), dark=('dark', 'hidden'), scratches=1.0, res=2048):
    """Polished plate with hairlines, dents, worn edges and dirt in the joints.

    `finish` is a METALS name or a dict like one. `engraved` (0-1 per texel) is blackened. `brushed` regions get lathe
    lines round the barrel axis, `dark` regions a soot-black, non-polished look."""
    k = METALS[finish] if isinstance(finish, str) else finish
    rng = np.random.default_rng(seed)
    u, v, x = sh.u, sh.v, sh.x
    q = 5.19e-4 / sh.S                       # feature sizes below are for 0.52 mm reference pixels
    eng = 0 if engraved is None else engraved
    turned = sh.is_(*brushed)
    sh.slope_noise(6e3 * q, 1.15 * q, 6e3 * q, .016, seed + 1, turned, 2)
    sh.slope_noise(1.3 * q, 95 * q, 1.3 * q, .010, seed + 2, ~turned, 2)
    sh.slope_noise(24 * q, 30 * q, 24 * q, .015, seed + 4, None, 2)     # slow waviness of polished plate
    sh.slope_noise(4.2 * q, 5 * q, 4.2 * q, .006, seed + 5, None, 2)    # orange peel
    area = len(u) * sh.ts ** 2 / .055                                   # counts below are for 0.055 m2 of metal
    many = lambda n: max(1, int(n * area * scratches))
    sc, dn = sh.scratch_layers(rng, [
        (many(3400), (3, 26), (.035, .07), (.0008, .003), (.10, .34)),
        (many(260), (4, 32), (.05, .09), (.003, .008), (.25, .55)),
        (many(34), (2, 12), (.08, .15), (.010, .022), (.6, .9)),
    ], many(420), (.10, .75), (.05, .14))
    u, v, x = u / q, v / q, x / q
    n1 = fbm(u / 60, v / 40, x / 40, seed + 11, 4)
    n2 = fbm(u / 9, v / 9, x / 9, seed + 12, 4)
    dirt = np.clip(ss(.16, .78, np.clip(1 - sh.aos, 0, 1)) * (.72 + .7 * n2) + .8 * eng, 0, 1)
    edge = ss(.10, .55, sh.edge) * np.clip(.75 + .8 * n2, 0, 1.2)
    base = np.repeat(np.array([k['base']], np.float32), len(u), 0) * (1 + .035 * n1 + .025 * n2)[:, None]
    base = mix(base, k['warm'], np.clip(.30 + .55 * n1 + .25 * n2, 0, .7))
    base = mix(base, k['worn'], np.clip(k['bare'] * edge + .35 * sc, 0, .85))
    base = mix(base, k['dirt'], .80 * dirt)
    smear = ss(.12, .5, fbm(u / 24, v / 15, x / 15, seed + 21, 3))
    rough = k['rough'] + .022 * n1 + .032 * np.abs(n2) + .16 * sc + .30 * dirt + .10 * dn - .025 * edge + .060 * smear
    m = sh.is_(*dark)
    base[m] = np.array([[.030, .024, .019]]) * (1 + .5 * n2[m])[:, None]
    rough[m] = .55 + .15 * n2[m]
    sh.finish(out, base.astype(np.float32), np.clip(rough, .06, .95).astype(np.float32), np.ones_like(sh.h), res)


WALNUT = ((.019, .0056, .0040), (.122, .0310, .0140), (.335, .1030, .0410))       # dark, middle, light


def wood(sh, out, seed=41, colours=WALNUT, along=None, across=None, checker=None, res=2048):
    """Lacquered figured wood. The grain is solid, so it carries over edges without a seam.

    `along` and `across` (per texel, reference pixels) turn the fibre with the part; default: along the barrel.
    `checker` (0-1 per texel) cuts a diamond grip pattern."""
    rng = np.random.default_rng(seed)
    q = 5.19e-4 / sh.S
    a = (sh.u if along is None else along) / q
    t = (sh.v if across is None else across) / q
    x = sh.x / q
    xx = x * .62
    H = 25 * noise(a / 330, t / 72, xx / 70, seed) + 5.6 * noise(a / 140, t / 30, xx / 34, seed + 1) \
        + 1.25 * noise(a / 52, t / 11, xx / 16, seed + 2) + .34 * noise(a / 26, t / 4, xx / 7, seed + 3)
    g = t + H + np.sqrt(x * x + 60) * .32
    z0 = np.zeros_like(g)
    slow = noise(a / 260, z0, z0, seed + 9)
    b1, b2, b3 = noise(g / 15, slow * .6, z0, seed + 4), noise(g / 5.2, slow, z0, seed + 5), noise(g / 1.9, a / 400, z0, seed + 6)
    # broken dark streaks and light fibre bundles that follow the figure; rings alone look like zebra stripes
    streak = ss(.12, .50, noise(a / 110, g / 2.7, xx / 9, seed + 7))
    streak2 = ss(.10, .48, noise(a / 60, g / 1.05, xx / 4, seed + 8))
    silk = noise(a / 58, g / 1.7, xx / 5, seed + 18)
    vein = (1 - np.abs(noise(g / 12.5, a / 300, z0, seed + 19))) ** 18
    fib, fib2 = noise(a / 30, g / .70, xx / .9, seed + 10), noise(a / 14, g / .42, xx / .5, seed + 11)
    pore = ss(.30, .52, noise(a / 9.5, g / .88, xx / 1.1, seed + 12)) * ss(-.25, .35, b2 + .4)
    chat = fbm(a / 34, t / 26, xx / 30, seed + 13, 2)
    blot = fbm(a / 90, t / 34, xx / 40, seed + 14, 3)
    tone = np.clip(.45 + .38 * b1 + .24 * b2 + .14 * b3 + .46 * blot + .15 * chat + .16 * silk, 0, 1)
    c = mix(np.repeat(np.array([colours[0]], np.float32), len(g), 0), colours[1], ss(.08, .60, tone))
    c = mix(c, colours[2], ss(.52, 1.0, tone))
    c *= np.clip(1 + .58 * fib + .46 * fib2 + .16 * chat, .18, 2.2)[:, None]
    deep = np.array(colours[0]) * .55
    c = mix(c, deep, np.clip(.85 * streak * (.45 + .8 * ss(.35, -.35, b1)) + .62 * streak2 * (.6 + .6 * ss(.4, -.3, blot)) + .40 * vein, 0, .93))
    c = mix(c, deep, .74 * pore)
    sh.h -= pore * 6e-6
    sh.slope_noise(1.1 * q, 14 * q, 1.1 * q, .010, seed + 15, None, 1)
    sh.slope_noise(30 * q, 40 * q, 30 * q, .010, seed + 16, None, 2)     # hand-rubbed lacquer is never quite flat
    cut = 0
    if checker is not None:
        w = lambda s: np.abs((s % 1) - .5) * 2
        dia = np.minimum(w((a * .57 + t * .82) / 4.9), w((a * .57 - t * .82) / 4.9))      # 0 in the cuts, 1 on the points
        sh.h += checker * (-.55e-3 + .74e-3 * np.minimum(dia, .84))
        c = mix(c, deep, np.clip(checker * .72 * (1 - ss(.05, .5, dia)), 0, .9))
        c = mix(c, np.array(colours[2]) * 1.25, .55 * checker * ss(.52, .86, dia))
        cut = checker * (.10 + .10 * (1 - dia))
    many = lambda n: max(1, int(n * len(a) * sh.ts ** 2 / .055))
    sc, dn = sh.scratch_layers(rng, [
        (many(1500), (4, 34), (.04, .08), (.0006, .002), (.06, .25)),
        (many(110), (4, 26), (.07, .13), (.004, .012), (.3, .7)),
    ], many(90), (.2, 1.1), (.05, .12))
    n2 = fbm(a / 11, t / 11, x / 11, seed + 20, 4)
    dirt = np.clip(ss(.2, .8, 1 - sh.aos) * (.8 + .6 * n2), 0, 1) * (1 - (0 if checker is None else checker))
    c = mix(c, np.array(colours[2]) * .85, np.clip(.30 * ss(.14, .6, sh.edge) * np.clip(.7 + .9 * n2, 0, 1) + .30 * sc * (sc > .3), 0, .5))
    c = mix(c, deep, .75 * dirt)
    smear = ss(.05, .5, fbm(a / 30, t / 20, x / 20, seed + 22, 3))
    rough = .205 + .05 * smear + .03 * np.abs(n2) + .02 * fib + .10 * pore + .22 * sc + .28 * dirt + .08 * dn + cut
    sh.finish(out, c.astype(np.float32), np.clip(rough, .08, .9).astype(np.float32), np.zeros_like(sh.h), res)
