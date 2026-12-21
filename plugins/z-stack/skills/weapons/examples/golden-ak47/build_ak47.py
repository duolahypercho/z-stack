"""The golden AK-47: every outline traced from its reference picture, in that picture's pixels (1774 x 887, muzzle left).

    WEAPON_PY=weapon-venv/bin/python blender -b --factory-startup --python-exit-code 1 --python build_ak47.py -- work

writes work/mesh.blend, work/clay.png and work/maps/space.json. Then run weapon_blender.py clean and bake, and paint_ak47.py.
Outside shape only: the receiver is a closed block with dark slots.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'scripts'))
from weapon_mesh import Builder, Space, assemble, clay, curve2, empty_scene, offset, pchip, rp, rrect  # noqa: E402

RECEIVER, BARREL, WALNUT = 'ak47_gold_receiver', 'ak47_gold_barrel', 'ak47_walnut'
CY = 346.0                      # barrel axis
TRIGGER = (1103.0, 392.7)       # the weapon's origin


# ------------------------------------------------------------------------------------------ barrel
def muzzle(b):
    b.use(BARREL, 'muzzle', 'ak47')
    n = 40
    hw = 5.35
    slots = [0, 10, 20, 30]  # vertex columns at the slot centres (top, right, bottom, left)

    def off(j):
        for c in slots:
            d = (j - c + n // 2) % n - n // 2
            if abs(d) <= 2:
                s = min(abs(d) * 2 * math.pi / n * 17.4, hw)
                return hw - math.sqrt(max(hw * hw - s * s, 0))
        return hw

    def ring(u, r, sgn=0):
        return [b.V((u + sgn * off(j), CY - r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n)))
                for j in range(n)]

    def hole(j):
        return any((j - c + n // 2) % n - n // 2 in (-2, -1, 0, 1) for c in slots)

    def strip(a, c, skip=False, seam=True):
        for j in range(n):
            if skip and hole(j):
                continue
            k = (j + 1) % n
            b.F(a[j], a[k], c[k], c[j])
        if seam:
            b.E(a[n // 2 + 4], c[n // 2 + 4])

    outer = [ring(28.0, 14.6), ring(28.6, 16.9), ring(30.4, 18.1), ring(33.0, 17.5), ring(35.9, 17.3, 1), ring(76.1, 17.3, -1),
             ring(80, 17.3), ring(83, 17.9), ring(88.5, 18.0), ring(89.8, 17.2), ring(90.2, 15.6), ring(92.4, 15.6),
             ring(92.8, 17.4), ring(94.2, 18.3), ring(98.5, 18.3), ring(100, 17.6), ring(103.5, 17.6)]
    inner = [ring(28.0, 14.6), ring(28.4, 12.8), ring(30, 12.2), ring(35.9, 12.2, 1), ring(76.1, 12.2, -1), ring(82, 12.2)]
    for i in range(len(outer) - 1):
        strip(outer[i], outer[i + 1], skip=(i == 4))
    for i in (1, 9, 10, 11):
        b.loop_seam(outer[i], sharp=i in (9, 10, 11))
    b.use(BARREL, 'dark', 'ak47')
    for i in range(len(inner) - 1):
        strip(inner[i], inner[i + 1], skip=(i == 3))
    b.loop_seam(inner[1])
    bore = [ring(82, 7.4), ring(120, 7.2)]
    strip(inner[-1], bore[0])
    strip(bore[0], bore[1])
    b.F(*bore[1])
    b.loop_seam(inner[-1], True)
    b.loop_seam(bore[0], True)
    b.loop_seam(bore[1], True)
    b.use(BARREL, 'muzzle', 'ak47')
    for c in slots:
        lo, hi = c - 2, c + 2
        path = [(4, (j % n)) for j in range(lo, hi + 1)] + [(5, (j % n)) for j in range(hi, lo - 1, -1)]
        m = len(path)
        for q in range(m):
            (i0, j0), (i1, j1) = path[q], path[(q + 1) % m]
            b.F(outer[i0][j0], outer[i1][j1], inner[i1 - 1][j1], inner[i0 - 1][j0])
            b.E(outer[i0][j0], outer[i1][j1])
            b.E(inner[i0 - 1][j0], inner[i1 - 1][j1])
        b.E(outer[4][lo % n], inner[3][lo % n])


def barrel_group(b):
    muzzle(b)
    b.use(BARREL, 'barrel', 'ak47')
    b.lathe([(100, 13.0), (150, 13.0), (281, 13.0)], CY, n=28)
    b.lathe([(338, 12.2), (460, 12.2)], CY, n=28)
    b.use(BARREL, 'hidden', 'ak47')
    b.lathe([(470, 12.2), (775, 12.2)], CY, n=16)

    # front sight base
    b.use(BARREL, 'cast', 'ak47')
    b.lathe([(102.6, 15.5), (102.6, 17.2), (103.9, 18.4), (150.4, 18.4), (151.7, 17.2), (151.7, 13)], 345, n=28)
    tower = rp([(104.0, 345), (104.2, 322), (105.6, 264, 2), (137.2, 262.5, 2), (142, 279, 6), (149.5, 312, 8), (151.4, 330, 4),
                (151.4, 345)], 3)
    win = rp([(115.4, 292.6, 4), (138.0, 292.6, 4), (144.2, 317.6, 5), (110.4, 317.6, 5)], 3)
    b.prism(tower, -9.5, 9.5, 1.8, 2, hole=win, cut=0)
    b.prism(rp([(105.8, 350), (148.8, 350), (148.8, 361.5, 2), (141, 366.5, 3), (136.6, 372.5, 3), (135.2, 384.3, 1.5), (116, 384.3, 1.5),
                (114, 378.8, 1.5), (108.2, 378.8, 2.5), (105.8, 373, 2)], 3), -8.5, 8.5, 1.4)
    b.prism(rp([(105.8, 268), (105.8, 258, 2), (137, 258, 2), (137, 268)], 2), -10.6, 10.6, 1.5)
    # sight hood, post and rear collar
    b.lathe([(105.9, 9.4), (105.9, 11.4), (107.6, 12.7), (131.4, 12.7), (132.9, 11.4), (132.9, 10.1), (140.2, 10.1),
             (141.5, 9.2), (141.5, 7.8), (133, 7.6), (107, 7.6), (105.9, 9.4)], 251.4, n=22)
    b.use(BARREL, 'pin', 'ak47')
    ids = []
    for v, r in ((262, 2.4), (257, 2.4), (256.2, 1.5), (247.4, 1.35), (247.0, .9)):
        ids.append([b.V((120 + r * math.cos(2 * math.pi * j / 10), v, r * math.sin(2 * math.pi * j / 10))) for j in range(10)])
    b._ringfaces(ids, [(-v, r) for v, r in ((262, 2.4), (257, 2.4), (256.2, 1.5), (247.4, 1.35), (247.0, .9))], 10, 38, 0, False, True)
    b.pin(122.7, 275, 7.6, 9.5, 2.0, n=16)
    for u, v in ((112.9, 324.5), (144.2, 324.3)):
        b.rivet(u, v, 2.2, 9.5 + 0, 1.4, n=8)
    b.rivet(113.3, 371.5, 2.0, 8.5, 1.2, n=8)

    # gas block: collar, sloped neck, oblique-cut cylinder, rod lug
    b.use(BARREL, 'cast', 'ak47')
    b.lathe([(279, 13), (279, 17.0), (280.3, 18.2), (340.4, 18.2), (341.7, 17.0), (341.7, 12)], 344.9, n=28)
    b.prism(rp([(279.6, 352), (341.2, 352), (341.2, 366.8, 1.2), (317, 366.8, 1), (317, 362.9, .8), (297.8, 362.9, .8), (297.8, 366.8, 1),
                (279.6, 366.8, 1.2)], 2), -9.5, 9.5, 1.2)
    neck = rp([(290.5, 338), (292, 327, 1), (301, 322.5, 14), (312, 309, 16), (322, 297), (352, 297), (353, 311.5, 3), (346.5, 316, 9),
               (342.4, 325, 5), (341.6, 338)], 4)
    b.prism(neck, -13.2, 13.2, 4.0, 2)
    slope = lambda v: 336.6 - (v - 279.3) * 27.4 / 34.2
    cv, r = 296.4, 17.1
    n = 28
    rings = []
    for rr, du, f in ((r - 3.0, .0, 1), (r - .8, 1.4, 1), (r, 4.2, 1), (r, 0, 0), (r - .4, 0, -1)):
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            v, x = cv - rr * math.cos(a), rr * math.sin(a)
            ring.append((slope(v) + du if f == 1 else (379.2 if f == 0 else 380.0), v, x))
        rings.append(ring)
    b.loft(rings, True, True, seams=(n // 2,))
    # gas tube with a flared collar at the handguard
    b.use(BARREL, 'gastube', 'ak47')
    b.lathe([(379, 15.6), (381.8, 15.6), (382.2, 16.4), (383.2, 16.8), (463, 16.8), (468, 17.6), (471.6, 19.2), (478, 19.6)], 297.0, n=28)

    # cleaning rod and bracket
    b.use(BARREL, 'rod', 'ak47')
    b.lathe([(134, 4.6), (137.6, 4.9), (139, 4.9), (139.4, 4.2), (141.6, 4.2), (142, 4.9), (147.6, 4.9), (149.6, 3.7), (479, 3.7)], 375.4, n=10)
    b.use(BARREL, 'cast', 'ak47')
    b.prism(rp([(279.8, 364), (297.8, 364), (297.8, 382.4, 1.2), (279.8, 382.4, 1.2)], 2), -7.6, 7.6, 1.2)


# -------------------------------------------------------------------------------------- handguards
def arch_ring(u, vt, vb, hw, grow=0.0):
    return rrect(u, vt - grow, vb + grow, hw + grow, 24 + grow, 5, kt=6, kb=2, side=(), bulge=.6)


def lower_ring(u, vt, vb, hw, grow=0.0):
    return rrect(u, vt - grow, vb + grow, hw + grow, 9, 27, kt=2, kb=5, side=(.5,), bulge=1.2)


def handguards(b):
    # upper: arch section whose lower edge steps up over the two cooling vents
    vt = pchip([(490, 268.6), (515, 266.4), (560, 264.6), (620, 263.8), (660, 263.7), (682, 264.6)])
    vb = pchip([(490, 316.3), (513, 316.3), (521, 308.9), (562, 308.9), (570, 316.3), (604, 316.3), (612, 308.9), (654, 308.9), (662, 316.3),
                (682, 316.3)])
    b.use(WALNUT, 'hgu', 'ak47')
    us = [(490.6, 4.0), (491.0, 1.7), (492.4, .4), (494.4, 0), (513, 0), (515, 0), (519, 0), (521.4, 0), (541, 0), (561.6, 0), (564, 0),
          (568, 0), (570, 0), (587, 0), (604, 0), (606, 0), (610, 0), (612.4, 0), (633, 0), (653.6, 0), (656, 0), (660, 0), (662, 0),
          (676.6, 0), (679, .5), (680.6, 1.9), (681.2, 4.2)]
    b.loft([arch_ring(u, vt(u) + g, vb(u) - g, 34 - g) for u, g in us])
    # lower: rounded section with the palm swell toward the receiver
    vt = pchip([(489, 322.6), (513, 322.6), (521, 328.8), (564, 328.8), (572, 322.6), (604, 322.6), (612, 328.8), (654, 328.8), (662, 322.6), (752, 322.6),
                (760, 323.2), (769, 326)])
    vb = pchip([(489, 389), (500, 392.4), (520, 394), (620, 394.2), (660, 394.8), (682, 396.4), (700, 402.0), (720, 410.4), (738, 414.2), (752, 413.0),
                (762, 408.6), (769, 403.5)])
    hw = pchip([(489, 34.5), (520, 36), (640, 37), (700, 39.5), (738, 41), (769, 37)])
    b.use(WALNUT, 'hgl', 'ak47')
    us = [(489.4, 4.5), (489.9, 1.9), (491.4, .5), (493.6, 0), (513, 0), (515, 0), (519, 0), (521.4, 0), (543, 0), (563.6, 0), (566, 0),
          (570, 0), (572, 0), (588, 0), (604, 0), (606, 0), (610, 0), (612.4, 0), (633, 0), (653.6, 0), (656, 0), (660, 0), (662, 0),
          (674, 0), (684, 0), (693, 0), (702, 0), (711, 0), (720, 0), (729, 0), (738, 0), (747, 0), (755, 0), (761.5, 0), (765.5, .5), (767.8, 1.9), (768.6, 4.5)]
    b.loft([lower_ring(u, vt(u) + g, vb(u) - g, hw(u) - g) for u, g in us])

    # metal bands
    b.use(BARREL, 'cast', 'ak47')
    b.loft([arch_ring(u, 271.6 + g, 318.0 - g, 33.6 - g) for u, g in
            ((476.8, 5), (476.9, 1.4), (478.4, 0), (490.0, 0), (491.5, 1.6))])
    b.loft([arch_ring(u, 268.4 + g, 316.6 - g, 33.8 - g) for u, g in
            ((681.6, 1.6), (683.0, 0), (691.2, 0), (692.6, 1.4), (692.7, 7))])
    b.lathe([(691, 19.4), (700.5, 19.4)], 294.6, n=24)
    b.loft([lower_ring(u, 321.6 + g, 386.8 - g, 34.0 - g) for u, g in
            ((475.7, 7), (475.8, 1.4), (477.2, 0), (488.8, 0), (490.2, 1.6))])
    b.loft([rrect(u, 324 + g, 365 - g, 21 - g, 8, 9, 4, 4) for u, g in ((456.2, 1.5), (457.6, 0), (477, 0))], cap1=False)
    b.prism(rp([(478.6, 326.5, 2.6), (484.4, 326.5, 2.6), (485.4, 353, 2.8), (478.6, 353, 2.8)], 3), 32.6, 36.2, 1.1, 2, mirror=True, back='lo')
    b.use(RECEIVER, 'cast', 'ak47')
    b.loft([rrect(u, 326 + g, 405 - g, 34.5 - g, 5, 11, 3, 4) for u, g in
            ((768.9, 4), (769.0, 1.4), (770.4, 0), (779.1, 0), (780.4, 1.4), (780.5, 4))])


# ------------------------------------------------------------------------------- receiver and cover
def receiver(b):
    b.use(RECEIVER, 'receiver', 'ak47')
    vt = lambda u: 341.4 + (u - 780) / 500 * 2.6
    vb = pchip([(780, 399.4), (856, 402.2), (965, 405.4), (1115, 412.6), (1276, 422.2), (1282, 422.4)])
    us = [(779, 0), (858.5, 0), (977.5, 0), (1115, 0), (1277.6, 0), (1279.8, .5), (1280.9, 1.9), (1281.2, 5)]
    N = len(rrect(0, 0, 60, 31, 2, 5, 2, 3, bot=(24.6,)))
    well = lambda i, j: i == 1 and j in (0, N - 1)
    idx = b.loft([rrect(u, vt(u) + g, vb(u) - g, 31 - g, 2.2, 6, 2, 3, bot=(24.6,)) for u, g in us], seams=(0, N // 2), skip=well)
    # magazine well: walls running up inside the receiver
    b.use(RECEIVER, 'dark', 'ak47')
    lo = [idx[1][1], idx[1][0], idx[1][N - 1], idx[2][N - 1], idx[2][0], idx[2][1]]
    up = [b.V((b.v[i][0], 346, b.v[i][2])) for i in lo]
    for q in range(6):
        r = (q + 1) % 6
        b.F(lo[q], lo[r], up[r], up[q])
        b.E(lo[q], lo[r], True)
    b.F(*up)
    b.loop_seam(up, True)
    b.E(lo[0], up[0])

    # front trunnion: stepped rail on the left, short block on the right (ejection port behind it)
    b.use(RECEIVER, 'receiver', 'ak47')
    b.prism(rp([(779, 346), (779, 340), (781, 312.6), (823, 312.6), (823, 346)]), -29, 29, 1)
    b.prism(rp([(818, 346), (818, 327.4), (894.5, 327.4, 2.5), (898.6, 336, 2), (899.6, 346)], 3), -30.4, -6, 1.2)
    b.prism(rp([(818, 346), (818, 331), (853, 331, 2), (856, 346)], 3), 6, 30.4, 1.2)
    b.use(RECEIVER, 'plate', 'ak47')
    b.prism(rp([(780.9, 312.7, 1.5), (791.5, 310.4, 3), (818.6, 307.6, 1.5), (819.2, 326, 3), (810.4, 337.6, 4), (780.9, 338.8, 1.5)], 3), 30, 32.2, 1.1, 2,
            mirror=True, back='lo')

    # rivets and pins, both flats
    b.use(RECEIVER, 'pin', 'ak47')
    X = 31
    for u, v, r, h in ((797.4, 352.8, 7.2, 3.4), (832.3, 352.8, 7.2, 3.4), (880.7, 379.3, 7.0, 3.4), (1245, 353.4, 7.6, 3.6)):
        b.rivet(u, v, r, X, h, 14)
    b.rivet(859, 351.8, 4.6, X, 2.0, 10)
    b.pin(800.6, 326, 4.4, 32.2, 1.3, 12)
    for u, v, r, h in ((1182.6, 371.8, 5.8, 1.8), (989, 360, 3.8, 1.0), (1043.4, 391, 6.4, 1.5), (1252.6, 402, 3.2, .9)):
        b.pin(u, v, r, X, h, 12)
    for u, v, r in ((1027.6, 389.4, 8.2), (1103, 392.7, 9.0), (998.4, 393.8, 7.4)):
        b.boss([(-(X - .4), r), (-(X + 1.5), r), (-(X + 2.4), r - 1.1), (-(X + 2.6), 0)], u, v, 14, long_seam=False, crease=180,
               mirror=True)

    # trigger guard, magazine catch block
    b.use(RECEIVER, 'trigger', 'ak47')
    b.prism(rp([(983, 400), (1018.8, 400), (1018.8, 407.8, .8), (983, 407.8, .8)], 2), -15, 15, .9, 1)
    b.prism(rp([(984.4, 406), (1015.6, 406), (1015.6, 414.6, .8), (984.4, 414.6, .8)], 2), -13.4, 13.4, .9, 1)
    b.prism(rp([(982.6, 413), (1018.7, 413), (1018.7, 459.4, 1), (992.6, 459.4, 3), (982.6, 448.6, 3)], 3), -11.8, 11.8, 1.3, 1)
    b.prism(rp([(989, 455), (1006.6, 455), (1006.6, 462, 2.4), (1003, 464.6, 2), (992, 464.6, 2), (989, 461.6, 2.4)], 3), -8, 8, 1.1, 1)
    out = rp([(1016.4, 440), (1016.6, 458, 6), (1027, 474.4, 13), (1114, 475.0, 15), (1126.8, 460, 14), (1126.8, 414)], 5)
    inn = [tuple(q) for q in offset(rp([(1016.4, 400), (1016.6, 458, 6), (1027, 474.4, 13), (1114, 475.0, 15), (1126.8, 460, 14), (1126.8, 400)], 5), 3.2)]
    inn = [(max(u, 1017.5) if v < 455 and u < 1050 else u, v) for u, v in inn]
    b.prism(out + [(inn[-1][0], 414)] + inn[-2:0:-1] + [(inn[0][0], 440)], -12.6, 12.6, .8, 1)
    b.use(RECEIVER, 'pin', 'ak47')
    b.pin(998.8, 444.6, 5.2, 11.8, 1.6, 14)
    # grip ferrule
    b.use(RECEIVER, 'plate', 'ak47')
    b.prism(rp([(1126.6, 409.6, 2), (1249.6, 415.6, 2), (1250.6, 426.6, 2), (1127, 421.8, 2)], 2), -24, 24, 1.8, 2)


def cover(b):
    b.use(RECEIVER, 'cover', 'ak47')
    fs = [0, .09, .18, .28, .40, .52, .63, .73, 1.0]
    arch = [math.radians(a) for a in (11, 22, 34, 46, 58, 70, 80)]
    top = pchip([(823, 279.8), (900, 278.3), (1000, 277.6), (1170, 277.6), (1222, 279.0)])
    su = [(277, 1219.6), (279.3, 1221.7), (290, 1231.4), (300, 1240), (311.7, 1250), (326, 1259.4), (341.4, 1268)]
    slope = pchip(su)
    e = 2 / 2.3
    ridge = lambda q, c, w: max(0.0, 1 - ((q - c) / w)**2)

    def section(u, side, g=0.0):
        """Half section from the lower edge to the crown; `side` -1 left, +1 right; g insets."""
        vlow = 341.4
        if side < 0:
            vlow = 327.0 if u <= 897.5 else (341.4 if u >= 900.5 else 334)
        pts = []
        for f in fs:
            pts.append((29.6, vlow + (313 - vlow) * f))
        pts += [(29.3, 310.6), (28.0, 307.6), (26.4, 305.6), (25.5, 303.9)]
        vt = top(u)
        for a in arch:
            pts.append((25.3 * math.cos(a)**e, 303.6 - (303.6 - vt) * math.sin(a)**e))
        pts.append((0, vt))
        return pts

    def shape(u, x, v, side):
        """Stamped relief: three cross ribs on the crown and the long rib on the left flank."""
        if v < 304.5:
            k = max(ridge(u, 867.4, 5.8), ridge(u, 991.6, 5.8), ridge(u, 1122.4, 5.8)) * min(1, (304.5 - v) / 5)
            c = Vector((x, v - 303.6)) if x else Vector((0, -1))
            c.normalize()
            return x + c.x * 2.3 * k, v + c.y * 1.5 * k
        if side < 0 and 322.5 < v < 338.5:
            kv = min(1, max(0, 1.18 * (1 - abs((v - 329.9) / 7.4)**2.4)))
            ku = min(1, max(0, (u - 953) / 5)) * min(1, max(0, (1241 - u) / 5))
            return x + 2.3 * kv * math.sqrt(ku) if ku > 0 else x, v
        return x, v

    lines = [823, 824.2, 858, 861.6, 864.2, 867.4, 870.6, 873.2, 897.5, 900.5, 950, 953, 954.4, 958, 985.8, 988.4, 991.6, 994.8, 997.4, 1055,
             1116.6, 1119.2, 1122.4, 1125.6, 1128.2, 1135, 1185]
    lerps = [.2, .42, .66, .70, .74, .88, .96]
    rings = []
    for u in lines:
        half = {}
        for s in (-1, 1):
            half[s] = [(u, shape(u, x, v, s)[1], s * shape(u, x, v, s)[0]) for x, v in section(u, s)]
        rings.append(half[-1] + half[1][-2::-1])
    for t in lerps + [1.0, 'a', 'b']:
        half = {}
        for s in (-1, 1):
            row = []
            for x, v in section(1222, s):
                q = 1.0 if isinstance(t, str) else t
                u = 1185 + (slope(v) - 1185) * q
                x1, v1 = shape(u, x, v, s)
                if isinstance(t, str):
                    g, d = {'a': (1.6, .9), 'b': (4.6, 1.5)}[t]
                    k = max(0.0, 1 - g / 27)
                    v1 = 341.4 + (v1 - 341.4) * max(0.0, 1 - g / 60)
                    x1 *= k
                    u = 1185 + (slope(v1 if v1 > 277 else 277) - 1185) + d
                row.append((u, v1, s * x1))
            half[s] = row
        rings.append(half[-1] + half[1][-2::-1])
    n = len(rings[0])
    m = len(fs)
    ul = lines + [9e9] * 20

    def skip(i, j):
        q = n - 2 - j  # segment index counted from the right lower edge
        u0, u1 = ul[i], ul[i + 1]
        if q < m - 1 and u0 >= 858 and u1 <= 950.1:
            return True
        return q < 3 and u0 >= 950 and u1 <= 1135.1
    idx = b.loft(rings, cap0=False, cap1=True, seams=(), closed=False, skip=skip)
    # split the shell for unwrapping along the crown-hidden shoulder lines
    for i in range(len(idx) - 1):
        for j in (m + 3, n - 1 - (m + 3)):
            b.E(idx[i][j], idx[i + 1][j])
    # turned-in lip round the port and handle slot
    q3, q8 = n - 1 - 3, n - 1 - (m - 1)
    il = {u: i for i, u in enumerate(lines)}
    path = [(il[858], j) for j in range(n - 1, q8 - 1, -1)] + [(i, q8) for i in range(il[858] + 1, il[950] + 1)] \
        + [(il[950], j) for j in range(q8 + 1, q3 + 1)] + [(i, q3) for i in range(il[950] + 1, il[1135] + 1)] \
        + [(il[1135], j) for j in range(q3 + 1, n)]
    ids = [idx[i][j] for i, j in path]
    lip = [b.V((b.v[i][0], b.v[i][1], b.v[i][2] - 3.4)) for i in ids]
    for q in range(len(ids) - 1):
        b.F(ids[q], ids[q + 1], lip[q + 1], lip[q])
        b.E(ids[q], ids[q + 1], True)
    # dark liner seen through the port and slot
    b.use(RECEIVER, 'dark', 'ak47')
    b.prism([(826, 344), (826, 300), (1225, 300), (1246, 330), (1246, 344)], -20, -15, .5, 1)
    # recoil-spring latch at the back of the cover
    b.use(RECEIVER, 'plate', 'ak47')
    c = Vector((1257, 312.4))
    ax, ay = Vector((.60, .80)), Vector((-.80, .60))
    btn = [tuple(c + ax * p + ay * q) for p, q in ((-8.6, -4.6), (8.6, -4.6), (8.6, 7), (-8.6, 7))]
    b.prism(rp([(*q, 1.6) for q in btn], 3), -9.5, 9.5, 1.6, 2)


# ------------------------------------------------------------------------------------- rear sight
def rear_sight(b):
    b.use(RECEIVER, 'rsb', 'ak47')
    b.prism(rp([(699, 277.5, 1.5), (706, 271.6), (776, 271.8, 3), (787, 280.4, 3), (821.4, 280.4, 1), (821.6, 311, 2), (814, 320.4, 1.5), (699.6, 320.4, 1.5)], 2),
            -24.2, 24.2, 1.5, 2)
    pts = [(698.6, 279.6)]
    for q in range(9):
        a = math.radians(188 + q * 14.6)
        pts.append((709.0 + 10.2 * math.cos(a), 267.0 + 10.2 * math.sin(a)))
    pts.append((721.0, 259.0))
    for q in range(8):
        a = math.radians(196 + q * 17.5)
        pts.append((732.0 + 9.7 * math.cos(a), 258.6 + 9.7 * math.sin(a)))
    pts += rp([(749, 251.4, 3), (757.6, 262.6, 6), (783, 263.4, 4), (789.5, 266.8, 4), (826.4, 267.2, 1), (826.4, 279.4, 1), (787, 279.4, 2.5), (776.4, 271.6, 2.5), (724, 270.6, 3),
               (714.6, 279.6, 3)], 2)
    b.prism(pts, 14.4, 26.4, 1.2, 2, mirror=True, cut=0)
    b.use(RECEIVER, 'pin', 'ak47')
    b.pin(709.0, 267.2, 5.5, 26.4, 1.7, 14)
    b.pin(732.0, 258.5, 5.5, 26.4, 1.7, 14)
    b.rivet(817.4, 274.0, 2.0, 26.4, 1.0, 8)
    # sight leaf: hinge barrel, ramped bar, notch and slider
    b.use(RECEIVER, 'leaf', 'ak47')
    b.boss([(-13.6, 0), (-13.6, 5.2), (-12.8, 6), (12.8, 6), (13.6, 5.2), (13.6, 0)], 738, 256, 12)
    b.prism(rp([(738, 251.4), (742, 250.4), (831, 250.4, .6), (831, 259.8, .6), (742, 260.2), (738, 259.6)], 2), -11.8, 11.8, .9, 2)
    b.prism([(-13.4, 261), (-13.4, 246), (-12.4, 244.2), (-10.6, 243.6), (-3.6, 243.6), (-2.5, 244.8), (-2.3, 248.4), (-1.2, 249.8), (1.2, 249.8), (2.3, 248.4),
             (2.5, 244.8), (3.6, 243.6), (10.6, 243.6), (12.4, 244.2), (13.4, 246), (13.4, 261)], 829.4, 834.6, .7, 1, axis='u')
    b.prism(rp([(787, 248.6, 1.5), (804, 248.6, 1.5), (804, 262.6, 1.5), (787, 262.6, 1.5)], 2), -14.4, 14.4, 1.1, 2)
    b.use(RECEIVER, 'knob', 'ak47')
    b.boss([(-13.8, 8.6), (-14.8, 9.6), (-20.6, 9.6), (-21.6, 8.6), (-21.6, 5.4), (-20.8, 4.8), (-20.8, 0)], 795.8, 252.8, 20, mirror=True)


# ------------------------------------------------------------------------------------ moving parts
def selector(b):
    b.use(RECEIVER, 'selector', 'safety_selector')
    o = []
    for q in range(11):  # pivot disc, rear end
        a = math.radians(-78 + q * 16.4)
        o.append((1155.2 + 14.2 * math.cos(a), 360.8 + 14.2 * math.sin(a)))
    o += rp([(1138, 377.0, 4), (1094.4, 377.0, 4), (1092.0, 389, 4), (1085.4, 393.2, 4), (1062, 393.2, 4), (1053.6, 388.6, 4), (1052.2, 376.6, 4),
             (1020, 385.4, 20), (988, 394.0)], 3)
    for q in range(7):  # front tip
        a = math.radians(80 + q * 25)
        o.append((978.6 + 10.2 * math.cos(a), 384 + 10.2 * math.sin(a)))
    o += rp([(1050, 357.4, 60), (1110, 343.6, 14), (1122, 343.2, 6), (1138, 347.6, 14)], 3)
    b.prism(o, 31.2, 35.4, 1.1, 2, mirror=True, back='lo')
    b.boss([(-34.6, 9.4), (-36.8, 9.4), (-37.8, 8.4), (-37.8, 5.4), (-36.6, 4.8), (-36.6, 0)], 1155.2, 360.8, 20, mirror=True, long_seam=False, crease=180)
    b.boss([(-34.8, 4.2), (-36.2, 4.0), (-36.8, 2.8), (-36.9, 0)], 1072.6, 381.8, 12, mirror=True, long_seam=False, crease=180)
    b.boss([(-34.8, 5.0), (-35.9, 4.8), (-36.3, 3.6), (-36.0, 2.4), (-36.0, 0)], 978.6, 384.4, 14, mirror=True, long_seam=False, crease=180)


def trigger(b):
    b.use(RECEIVER, 'trigger', 'trigger')
    o = [(1078, 398), (1077.6, 409), (1081.6, 413.2), (1087.6, 418.6), (1091.4, 425), (1092.5, 432), (1091.4, 438.6), (1088.2, 445), (1082.6, 451), (1076, 455),
         (1071.6, 456.6), (1071.2, 458), (1072.4, 458.9), (1078.6, 457.6), (1086, 453.8), (1092.6, 448), (1097.4, 441), (1100.2, 433.6), (1102.2, 426), (1105.6, 419.6),
         (1111.4, 414.4), (1116.4, 411.4), (1117, 398)]
    b.prism(o, -6, 6, 1.7, 2)


def charging_handle(b):
    b.use(RECEIVER, 'steel', 'charging_handle')
    b.loft([rrect(u, 307 + g, 339.6 - g, 23.4 - g, 13, 4, 6, 3) for u, g in ((836, 2.4), (838.4, 0), (962, 0), (964.4, 2.4))])
    b.use(RECEIVER, 'handle', 'charging_handle')
    # curved finger hook leaving the carrier through the slot
    path = [((889, 331.4, 22.0), 9.0, 5.0), ((889, 331.4, 28), 8.2, 5.0), ((888.6, 331.2, 33), 6.2, 4.9), ((887.2, 330.6, 39), 5.4, 5.0),
            ((884.4, 329.6, 45), 5.6, 5.6), ((880.8, 328.2, 51), 6.4, 6.4), ((877.6, 327.0, 56), 7.2, 7.1), ((875.6, 326.2, 60), 7.2, 7.1),
            ((874.4, 325.8, 63), 5.8, 5.8), ((873.9, 325.6, 64.6), 3.0, 3.0)]
    n = 14
    rings = []
    for (u, v, x), ru, rv in path:
        rings.append([(u + ru * math.cos(2 * math.pi * j / n), v + rv * math.sin(2 * math.pi * j / n), x - .5 * ru * math.cos(2 * math.pi * j / n)
                       * min(1, max(0, (x - 28) / 14))) for j in range(n)])
    b.loft(rings, seams=(3,))


def magazine(b):
    b.use(BARREL, 'mag', 'magazine')
    Fp = [(860.5, 384), (859.6, 398), (858.4, 411), (856.4, 424), (850, 450), (835, 490), (813, 526.7), (786.7, 560), (756.7, 588), (726.7, 608), (703, 623)]
    Rp = [(978.5, 384), (978, 400), (976.6, 418), (973.4, 438), (961.4, 486), (939, 541), (909, 593), (873.7, 640), (830.5, 680), (791.8, 707.4), (765.6, 723.4)]
    Fc, Rc = curve2(Fp), curve2(Rp)
    # stations by arc length of the mid-line
    ts = np.linspace(0, 1, 801)
    mid = np.array([(Fc(t) + Rc(t)) / 2 for t in ts])
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
    L = arc[-1]
    at = lambda s: float(np.interp(s, arc, ts))
    ribs = (45.5, 64.0, 82.5)
    d_h = [(0, 13), (1.6, 17.4), (5.2, 19.6), (13, 19.6), (22.4, 19.6), (24.4, 22.2), (26.6, 25.0), (29.2, 25.5), (32.2, 24.8)]
    for c in ribs:
        d_h += [(c - 4.6, 24.85), (c - 2.3, 27.2), (c, 27.9), (c + 2.3, 27.2), (c + 4.6, 24.85)]
    d_h += [(97.4, 24.8), (99.4, 23.2), (101.4, 20.4), (114.0, 19.8), (117.2, 16.4), (118, 12)]
    s_top, s_bot = 32.0, L - 64.0
    A0, A1, B0, B1 = L - 41, L - 35, L - 19.5, L - 14.5
    stations = [(0, 'n'), (12, 'n'), (s_top, 0), (s_top + 2.0, .62), (s_top + 6, 1)]
    body = np.linspace(s_top + 6, s_bot - 6, 18)[1:]
    stations += [(s, 1) for s in body] + [(s_bot - 2.0, .62), (s_bot, 0)]
    stations += [(A0 - 2.2, 0), (A0 + .6, 'r2'), (A1 - .6, 'r2'), (A1 + 2, 'r0'), (B0 - 1.4, 'r0'), (B0 + .6, 'r2'), (B1 - .6, 'r2'),
                 (B1 + 1, 'r1'), (L - 2.6, 'r1'), (L - .9, 'e1'), (L, 'e2')]
    rings = []
    for s, k in stations:
        f, r = Fc(at(s)), Rc(at(s))
        half = []
        for d, h in d_h:
            q = d / 118.0
            if h > 24.8 and 39 < d < 90:  # rib swell scales in and out
                w = k if not isinstance(k, str) else 0
                h = 24.8 + (h - 24.8) * w
            if isinstance(k, str) and k[0] in 're':
                base = max(h, 23.6 if 24 < d < 101 else 0)
                g = {'r0': .6, 'r1': 1.6, 'r2': 3.0, 'e1': 1.0, 'e2': -2.2}[k]
                h = base + g
                q = .5 + (q - .5) * (1 + (g * 2) / 118.0)
            p = f + (r - f) * q
            half.append((p[0], p[1], -h))
        rings.append(half + [(u, v, -x) for u, v, x in reversed(half)])
    m = len(d_h)
    b.loft(rings, True, True, seams=(m - 1, 2 * m - 1), seam_rings=())
    # collars at the well and the rear locking lug
    b.prism(rp([(854.6, 398, 1), (884.2, 399, 1), (884.2, 414.6, 1), (853.4, 414.6, 1)], 2), -22.4, 22.4, 1.1, 2)
    b.prism(rp([(884.8, 400, 1), (967, 402, 1), (966.6, 417.0, 1), (884.8, 416.4, 1)], 2), -27.6, 27.6, 1.3, 2)
    b.prism(rp([(965, 402, 1), (981.4, 402, 1), (980.4, 424, 8), (976.4, 450.6, 2), (963, 449.6, 2)], 3), -10, 10, 1.4, 2)
    b.use(BARREL, 'pin', 'magazine')
    b.rivet(869, 407.4, 2.4, 22.4, 1.2, 10)
    # follower lips and the top round, seen when the magazine is out
    b.use(BARREL, 'cast', 'magazine')
    b.prism([(866, 386), (866, 374.5), (880, 371.5), (955, 371.5), (972, 376), (972, 386)], 12.5, 17.5, 1, 1, mirror=True)
    b.lathe([(971, 0), (971, 10.6), (969, 11.2), (967, 11.2), (966, 9.6), (964, 9.6), (963, 11.0), (903, 10.0), (897, 7.6), (884, 7.4), (874, 5.4), (866, 2.4), (864, 0)],
            378, n=14)


# ------------------------------------------------------------------------------------------- walnut
def stock(b):
    vt = pchip([(1282, 344.2), (1300, 348.6), (1326.7, 355.4), (1360, 363.2), (1393, 367.8), (1412, 365.6), (1433, 355.6), (1453, 347.8), (1473, 345.4), (1520, 345.2),
                (1593, 345.7), (1707, 346.2)])
    vb = pchip([(1282, 421.4), (1326.7, 440.6), (1393, 469.4), (1493, 504.6), (1593, 536.4), (1660, 556), (1707, 567.2)])
    hw = pchip([(1282, 26), (1320, 27), (1393, 28.5), (1450, 31), (1520, 33.5), (1600, 35.5), (1707, 36.5)])
    rt = pchip([(1282, 13), (1330, 20), (1393, 24), (1450, 24), (1520, 22), (1707, 20)])
    rb = pchip([(1282, 13), (1330, 20), (1400, 23), (1520, 24), (1707, 22)])
    b.use(WALNUT, 'stock', 'ak47')
    us = [(1281.6, 4.5), (1281.9, 2.0), (1283.2, .6), (1285.4, 0), (1296, 0), (1312, 0), (1332, 0), (1354, 0), (1374, 0), (1390, 0), (1402, 0), (1413, 0), (1424, 0),
          (1435, 0), (1446, 0), (1458, 0), (1474, 0), (1505, 0), (1550, 0), (1600, 0), (1655, 0), (1703, 0), (1705.4, .4), (1706.6, 1.6)]
    b.loft([rrect(u, vt(u) + g, vb(u) - g, hw(u) - g, rt(u), rb(u), 5, 4, side=(.33, .67), bulge=2.4) for u, g in us])

    # butt plate: dark steel body and gold rear rim, with the reference's shallow S along the back
    dent = lambda v: -3.0 * math.sin(math.pi * min(1, max(0, (v - 385) / 182)))**2

    def ring(u, g, k):
        return [(uu + dent(v) * k, v, x) for uu, v, x in rrect(u, 345.4 + g, 567.8 - g, 37.0 - g, 20, 22, 5, 4, side=(.2, .4, .6, .8), bulge=2.4)]
    b.use(BARREL, 'butt', 'ak47')
    b.loft([ring(1706.4, 3, 0), ring(1706.8, .8, 0), ring(1708.2, 0, 0), ring(1718.6, 0, 1), ring(1719.4, .8, 1)], cap0=True, cap1=False)
    b.use(BARREL, 'rim', 'ak47')
    b.loft([ring(1719.2, 1.6, 1), ring(1719.4, .3, 1), ring(1720.4, -.3, 1), ring(1722.4, -.3, 1), ring(1723.6, .7, 1), ring(1724.0, 2.2, 1)], cap0=False, cap1=False)
    b.use(BARREL, 'butt', 'ak47')
    b.loft([ring(1724.0, 2.2, 1), ring(1723.4, 3.0, 1), ring(1723.4, 5.0, 1)], cap0=False)
    b.use(BARREL, 'pin', 'ak47')
    for v in (373, 539):
        d = dent(v)
        b.lathe([(1722.9 + d, 6.2), (1724.0 + d, 6.0), (1724.5 + d, 4.6), (1724.5 + d, 0)], v, n=16, crease=180)


def grip(b):
    Fp = [(1126.4, 422.0), (1125.2, 440), (1126, 455), (1131, 464.4), (1143.6, 471), (1153.7, 483), (1162, 506), (1170, 530), (1178.6, 553), (1186.2, 573), (1190, 588),
          (1189.6, 602), (1187, 613), (1186.6, 623), (1189.2, 630), (1195.6, 635), (1207, 636.4), (1218, 632)]
    Rp = [(1250.4, 426.6), (1249.6, 440), (1243.4, 451), (1241.2, 462), (1241.8, 472), (1245, 487), (1254.4, 511), (1264.2, 533), (1273, 552), (1280, 568), (1285.6, 580),
          (1288, 590), (1288, 598), (1286, 604.6), (1281.6, 610), (1273.6, 614.6), (1262, 618.8), (1252, 621)]
    hw = [22.5, 23.5, 23.5, 23.2, 23.2, 24, 25, 25.6, 26, 26.4, 26.8, 27, 26.6, 25.2, 22.6, 18.6, 12.4, 6]
    b.use(WALNUT, 'grip', 'ak47')
    Fc, Rc, Hc = curve2(Fp), curve2(Rp), curve2([(h, 0) for h in hw])
    m = len(Fp) - 1
    ks = [0, 1, 1.6, 2.2, 2.8, 3.4, 4, 4.6, 5.3, 6.2, 7.2, 8.2, 9.2, 10.2, 11.2, 12, 12.8, 13.6, 14.4, 15.2, 16, 17]
    rings = []
    for k in ks:
        f, r, h = Fc(k / m), Rc(k / m), float(Hc(k / m)[0])
        L = float(np.linalg.norm(r - f))
        rad = min(h - .6, 21)
        rings.append([(*(r + (f - r) * v / L), x) for _, v, x in rrect(0, 0, L, h, rad, rad, 4, 4, side=(.33, .67), bulge=.7)])
    b.loft(rings)


# ------------------------------------------------------------------------------------------ assembly
def model():
    b = Builder()
    for part in (barrel_group, handguards, receiver, cover, rear_sight, stock, grip, selector, trigger, charging_handle, magazine):
        part(b)
    return b


SPACE = dict(length_m=.88, front=28, back=1723, origin=TRIGGER, picture=(1774, 887))
ORIGINS = {'trigger': (*TRIGGER, 0), 'magazine': (858, 402, 0), 'charging_handle': (888, 331, 23.4), 'safety_selector': (1155.2, 360.8, 0)}
EMPTIES = {'muzzle_point': (28, CY, 0), 'eject_point': (904, 326, 30)}

if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]
    os.makedirs(out, exist_ok=True)
    empty_scene()
    sp = Space(**SPACE)
    assemble(model(), sp, 'ak47', ORIGINS, EMPTIES, out + '/maps')
    clay(out + '/clay.png', sp)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out + '/mesh.blend'))
