"""Paints the golden AK-47: polished plating with engraving, pins and wear, and lacquered walnut.

    weapon-venv/bin/python paint_ak47.py work/maps work/textures

All positions are pixels of the reference picture, the same ones build_ak47.py uses.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'scripts'))
from weapon_paint import Sheet, fbm, mix, noise, rrect, seg, ss, stamp  # noqa: E402

GOLD = np.array([.985, .540, .135], np.float32)
PINS = [(797.4, 352.8, 7.2), (832.3, 352.8, 7.2), (880.7, 379.3, 7), (1245, 353.4, 7.6), (859, 351.8, 4.6), (800.6, 326, 4.4), (1182.6, 371.8, 5.8), (989, 360, 3.8),
        (1043.4, 391, 6.4), (1252.6, 402, 3.2), (1027.6, 389.4, 8.2), (1103, 392.7, 9), (998.4, 393.8, 7.4), (998.8, 444.6, 5.2), (709, 267.2, 5.5), (732, 258.5, 5.5),
        (122.7, 275, 7.6)]
SCREWS = [(859, 351.8), (800.6, 326), (1182.6, 371.8), (989, 360), (1043.4, 391), (998.8, 444.6), (709, 267.2), (732, 258.5), (122.7, 275), (1252.6, 402)]
DIGITS = {'1': [[(.3, .2), (.5, 0), (.5, 1)]], '2': [[(.1, .2), (.3, 0), (.7, 0), (.9, .25), (.1, 1), (.9, 1)]], '3': [[(.1, .05), (.9, .05), (.45, .42), (.85, .6), (.75, .95), (.1, .95)]],
          '4': [[(.7, 1), (.7, 0), (.1, .7), (.95, .7)]], '5': [[(.9, 0), (.2, 0), (.15, .45), (.7, .4), (.9, .7), (.65, 1), (.1, .95)]],
          '6': [[(.8, 0), (.25, .4), (.15, .8), (.5, 1), (.85, .75), (.5, .5), (.18, .7)]], '7': [[(.1, 0), (.9, 0), (.4, 1)]],
          '8': [[(.5, .45), (.15, .2), (.5, 0), (.85, .2), (.5, .45), (.1, .75), (.5, 1), (.9, .75), (.5, .45)]]}


def gold(sh, out, seed):
    rng = np.random.default_rng(seed)
    u, v, x, nx, nz = sh.u, sh.v, sh.x, sh.nx, sh.nz
    side = np.abs(nx) > .5
    L = nx < -.5
    mm = 1e-3
    h = sh.h
    eng = np.zeros_like(h)     # engraved / blackened lines
    dull = np.zeros_like(h)

    # ---- pressed and engraved features
    rc = sh.is_('receiver') & side & (np.abs(x) > 29)
    d = rrect(u, v, 929.8, 377.4, 24.4, 11.8, 9)
    h -= rc * 1.15 * mm * stamp(d, 4.6)
    h += rc * .55 * mm * stamp(rrect(u, v, 929.8, 377.8, 15.6, 5.6, 4), 2.4)
    for q in (921, 930, 939):
        h -= rc * .25 * mm * stamp(np.hypot(u - q, v - 378) - 1.3, 1.2)
    c = np.abs(np.hypot(u - 1021, v - 349))
    star = np.minimum(seg(u, v, [(1013, 349.4), (1029, 348.6)]), seg(u, v, [(1021, 343), (1021, 355.5)]))
    star = np.minimum(star, np.minimum(seg(u, v, [(1017.5, 346), (1024.5, 352)]), seg(u, v, [(1024.5, 346), (1017.5, 352)])))
    g = rc * L * stamp(star - .55, .8)
    h -= g * .12 * mm
    eng = np.maximum(eng, .5 * g)
    for poly in ([(780, 389.6), (856, 392.6), (965, 395.8), (1115, 403.0), (1277, 412.6)],):   # bending line above the lower edge
        g = rc * stamp(seg(u, v, poly) - .35, .9)
        h -= g * .10 * mm
    for (a, b, w) in (((812, 345.8), (1276, 347.4), .3),):
        h -= rc * stamp(seg(u, v, [a, b]) - w, .9) * .05 * mm

    # dust cover: pressed panels between the cross ribs, wrapping over the crown
    cv = sh.is_('cover') & (v < 303.4)
    s = np.arctan2(x, -(v - 303.6)) * 25.5
    for a, b in ((829, 859), (876.5, 982.5), (1000.5, 1113.5), (1131.5, 1214)):
        h -= cv * .72 * mm * stamp(rrect(u, s, (a + b) / 2, 0, (b - a) / 2, 35.5, 7), 4.6)

    # pin and screw faces: recessed ring, centre punch, slot
    pn = sh.is_('pin') & side
    for cu, cv, r in PINS:
        rr = np.hypot(u - cu, v - cv)
        near = pn & (rr < r * 1.05)
        if (cu, cv) in SCREWS:
            h -= near * .32 * mm * (stamp(rr - r * .62, 1.1) - .75 * stamp(rr - r * .40, .9))
            h -= near * .25 * mm * stamp(rr - r * .13, .7)
            eng = np.maximum(eng, near * .5 * np.exp(-((rr - r * .55) / .8) ** 2))
        # contact shadow in the plating around every head
        ring = side & ~pn & (rr > r * .9) & (rr < r + 4)
        dull = np.maximum(dull, ring * .55 * ss(r + 3.2, r, rr))

    # selector lever: pressed spine, crease lines, tip and pivot rings
    sl = sh.is_('selector') & side
    if sl.any():
        spine = seg(u, v, [(989, 377), (1050, 363), (1112, 349.4), (1121, 349)])
        h += sl * .42 * mm * stamp(spine - 6.0, 3.2)
        for ln in ([(1119, 345), (1127, 350), (1139, 371)], [(1056.5, 361), (1063, 368), (1067.8, 377.6)]):
            g = sl * stamp(seg(u, v, ln) - .5, 1.0)
            h -= g * .28 * mm
            eng = np.maximum(eng, .45 * g)
        for cu, cv, r in ((978.6, 384, 7.6), (1155.2, 360.8, 11.6)):
            g = sl * stamp(np.abs(np.hypot(u - cu, v - cv) - r) - .45, .9)
            h -= g * .2 * mm
            eng = np.maximum(eng, .4 * g)

    # trunnion plate and rear-sight block layout lines
    pl = sh.is_('plate') & side
    g = pl * stamp(seg(u, v, [(782, 316.4), (792, 314.2), (818, 311.6)]) - .4, .8)
    h -= g * .16 * mm
    eng = np.maximum(eng, .4 * g)

    # sight leaf: range numbers on top, serrations along the sides, knurled slider
    lf = sh.is_('leaf')
    if lf.any():
        top = lf & (nz > .7) & (u > 742) & (u < 829)
        for i, dg in enumerate('87654321'):
            cu = 748.5 + i * 10.0 + (3 if i >= 4 else 0)
            q = seg(u, x, [(cu + 4.6, -8.6), (cu + 4.6, 8.6)])
            g = top * stamp(q - .30, .7)
            ox = -6.4 if i % 2 else 1.6
            for st in DIGITS[dg]:
                pts = [(cu - 3.4 + b * 6.4, ox + a * 4.8) for a, b in st]
                g = np.maximum(g, top * stamp(seg(u, x, pts) - .36, .7))
            h -= g * .16 * mm
            eng = np.maximum(eng, .95 * g)
        ls = lf & side & (u > 744) & (u < 828) & (np.abs(x) > 11)
        t = np.abs(((u / 3.4) % 1) - .5) * 2
        h -= ls * (v < 256.4) * .34 * mm * ss(.35, .8, t)
        eng = np.maximum(eng, ls * (v < 256.4) * .5 * ss(.6, .95, t))
    kn = sh.is_('knob')
    if kn.any():
        a = np.arctan2(v - 252.8, u - 795.8)
        rr = np.hypot(u - 795.8, v - 252.8)
        rim = kn & (rr > 8.9)
        t = lambda q: np.abs((q % 1) - .5) * 2
        k = np.minimum(t(a * 26 / (2 * np.pi) + np.abs(x) / 2.1), t(a * 26 / (2 * np.pi) - np.abs(x) / 2.1))
        h -= rim * .30 * mm * (1 - k)
        eng = np.maximum(eng, rim * .5 * (1 - k) ** 2)
        g = kn * side * stamp(np.abs(rr - 7) - .4, .8)
        h -= g * .15 * mm
        dots = np.hypot((rr - 7), ((a * 12 / (2 * np.pi)) % 1 - .5) * 2 * np.pi * 7 / 12) - .7
        h -= kn * side * .25 * mm * stamp(dots, .8)

    # gas tube flutes and vents, read off in (u, arc length)
    gt = sh.is_('gastube')
    if gt.any():
        r = 16.8
        th = np.arctan2(x, -(v - 297)) + np.pi / 2
        w = 2 * np.pi / 8
        arc = ((th / w + .5) % 1 - .5) * w * r
        d = rrect(u, arc, 432.5, 0, 37, 5.0, 5)
        h -= gt * 1.0 * mm * stamp(d, 3.0)
        for q in (410, 422, 434.5, 446.5):
            g = gt * stamp(np.hypot(u - q, arc) - 1.5, .9)
            h -= g * .4 * mm
            eng = np.maximum(eng, g)

    # magazine: collar bar, weld dimples, floor-plate ribs, seam down the spine
    mg = sh.is_('mag')
    if mg.any():
        ms = mg & side
        bar = seg(u, v, [(900, 409.6), (950, 411.0)])
        h += (ms & (np.abs(x) > 26.4) & (v < 417)) * .55 * mm * stamp(bar - 1.8, 1.7)
        for ln in ([(765.6, 673.0), (783.0, 700.0)], [(750.4, 681), (761, 705.0)]):
            h += (ms & (v > 640)) * .75 * mm * stamp(seg(u, v, ln) - 2.6, 2.3)
        for cu, cv in ((846, 487), (826, 526), (799, 563), (768, 594), (848, 446)):
            q = np.hypot(u - cu - 5, v - cv - 4)
            h -= (ms & (np.abs(x) < 21)) * .10 * mm * stamp(q - 1.9, 1.6)
        sp = mg & ~side & (v > 418)
        h -= sp * .22 * mm * stamp(np.abs(x) - .5, .9)
        eng = np.maximum(eng, sp * .4 * stamp(np.abs(x) - .5, .9))

    # butt plate: trapdoor ring and serrations on the rear face
    bt = sh.is_('butt')
    if bt.any():
        rear = bt & (sh.ny < -.7)
        q = np.hypot(v - 452, x)
        g = rear * stamp(np.abs(q - 21) - .7, 1.2)
        h -= g * .35 * mm
        t = np.abs(((v / 4.4) % 1) - .5) * 2
        h -= rear * (q > 24) * (np.abs(x) < 27) * .30 * mm * ss(.45, .95, t)

    # reference scratches on the visible flank
    ref = np.zeros_like(h)
    for ids, ln in ((('rsb',), [(732.2, 288.6), (738.7, 289), (745.5, 284)]), (('rsb',), [(759, 284), (766.5, 291), (769.5, 297.5)]), (('rsb',), [(757.4, 288), (756.4, 293)]),
                    (('rsb',), [(805, 303), (812, 297.5)]), (('receiver',), [(1152, 384), (1151.4, 391), (1155.5, 399.5)]), (('receiver',), [(1187, 363.4), (1200, 355.6)]),
                    (('receiver',), [(1125, 397.4), (1130.5, 396.6), (1135.6, 403.6)]), (('receiver',), [(1221, 392), (1240, 384.4)]), (('receiver',), [(821, 384), (836, 377)])):
        q = seg(u, v, ln)
        w = .24 if ids != ('receiver',) else .28
        ref = np.maximum(ref, sh.is_(*ids) * L * np.exp(-(q / w) ** 2))
    h -= ref * .030 * mm

    # ---- surface texture
    lathe = sh.is_('barrel', 'muzzle', 'rod', 'gastube', 'rim')
    sh.slope_noise(6e3, 1.15, 6e3, .016, seed + 1, lathe, 2)
    flat = ~lathe & ~mg
    sh.slope_noise(1.3, 95, 1.3, .010, seed + 2, flat, 2)
    if mg.any():
        sh.slope_noise(2, 9, 9, .007, seed + 3, mg, 2)
    sh.slope_noise(24, 30, 24, .019, seed + 4, ~mg, 2)
    sh.slope_noise(30, 44, 44, .010, seed + 4, mg, 2)      # slow waviness of polished plate
    sh.slope_noise(4.2, 5.0, 4.2, .006, seed + 5, None, 2)   # orange-peel of the plating
    cast = sh.is_('cast', 'trigger')
    sh.slope_noise(2.0, 2.0, 2.0, .010, seed + 6, cast, 2)
    sc, dn = sh.scratch_layers(rng, [
        (3400, (3, 26), (.035, .07), (.0008, .003), (.10, .34)),
        (260, (4, 32), (.05, .09), (.003, .008), (.25, .55)),
        (34, (2, 12), (.08, .15), (.010, .022), (.6, .9)),
    ], 420, (.10, .75), (.05, .14))
    sc = np.maximum(sc, ref * .6)

    # ---- colour, roughness, metal
    n1 = fbm(u / 60, v / 40, x / 40, seed + 11, 4)
    n2 = fbm(u / 9, v / 9, x / 9, seed + 12, 4)
    n3 = noise(u / 1.6, v / 1.6, x / 1.6, seed + 13)
    cav = np.clip(1 - sh.aos, 0, 1)
    dirt = np.clip(ss(.16, .78, cav) * (.72 + .7 * n2) + .8 * eng + .30 * dull * (1 + n2), 0, 1)
    edge = ss(.10, .55, sh.edge) * np.clip(.75 + .8 * n2, 0, 1.2)
    base = np.repeat(GOLD[None], len(h), 0) * (1 + .035 * n1 + .025 * n2)[:, None]
    base = mix(base, (.945, .455, .082), np.clip(.30 + .55 * n1 + .25 * n2, 0, .7))
    base = mix(base, (1.0, .71, .29), np.clip(.55 * edge + .35 * sc, 0, .8))
    base = mix(base, (.23, .088, .019), .80 * dirt)
    speck = ss(.60, .74, n3) * ss(.05, .5, n2 + .15)
    base = mix(base, (.42, .18, .035), .55 * speck)
    chip = (dn > .55) & (n2 > .02)      # plating worn through at the hardest knocks
    base = mix(base, (.46, .36, .22), .55 * chip * ss(.5, .9, dn))
    rough = .070 + .022 * n1 + .032 * np.abs(n2) + .012 * n3 + .16 * sc + .30 * dirt + .10 * dn + .22 * speck - .025 * edge
    smear = ss(.12, .5, fbm(u / 24, v / 15, x / 15, seed + 21, 3))
    rough += .060 * smear
    rough[mg] += .010
    rough[cast] += .02
    metal = np.ones_like(h)
    # blackened and steel parts
    m = sh.is_('dark')
    base[m] = np.array([.030, .024, .019])[None] * (1 + .5 * n2[m])[:, None]
    rough[m] = .55 + .15 * n2[m]
    if bt.any():
        k = np.clip(.9 * edge + .7 * sc + .6 * chip, 0, 1)
        b = mix(np.repeat(np.array([[.028, .028, .030]], np.float32), len(h), 0) * (1 + .4 * n2)[:, None], (.34, .33, .31), k * .75)
        base[bt] = b[bt]
        rough[bt] = np.clip(.36 + .10 * n2 + .06 * n1 - .08 * k + .1 * sc, .2, .7)[bt]
    st = sh.is_('steel')
    if st.any():
        b = np.repeat(np.array([[.50, .485, .46]], np.float32), len(h), 0) * (1 + .08 * n2)[:, None]
        base[st] = mix(b, (.10, .085, .07), .7 * dirt)[st]
        rough[st] = (.24 + .08 * np.abs(n2) + .12 * sc + .2 * dirt)[st]
    sh.finish(out, base.astype(np.float32), np.clip(rough, .07, .95).astype(np.float32), metal)


# --------------------------------------------------------------------------------------- walnut
def walnut(sh, out, seed):
    rng = np.random.default_rng(seed)
    u, v, x = sh.u, sh.v, sh.x
    h = sh.h
    st, hu, hl, gr = (sh.is_(k) for k in ('stock', 'hgu', 'hgl', 'grip'))
    # grain frame: `a` runs with the fibre, `t` across it on the flank
    a, t = u.copy(), v.copy()
    q = u - 1281
    t[st] = (v - 34 * np.tanh(q / 170) - .045 * q)[st]
    a[gr] = ((u - 1188) * .246 + (v - 425) * .969)[gr]
    t[gr] = ((u - 1188) * .969 - (v - 425) * .246)[gr]
    a[gr] += 2000
    a[hu] += 700
    a[hl] += 4100
    t[hl] = (v - 6 * np.sin((u - 480) / 70))[hl]
    xx = x * .62      # solid texture: figure carries across the comb and belly without a seam
    H = 25 * noise(a / 330, t / 72, xx / 70, seed) + 5.6 * noise(a / 140, t / 30, xx / 34, seed + 1) + 1.25 * noise(a / 52, t / 11, xx / 16, seed + 2) \
        + .34 * noise(a / 26, t / 4, xx / 7, seed + 3)
    left = ss(8, -16, x)
    for k, cu, cv, su, sv in ((25, 1555, 486, 30, 21), (-15, 1528, 418, 62, 17), (9, 1650, 430, 80, 16), (13, 1292, 407, 34, 13), (8, 575, 292, 60, 14), (9, 735, 352, 60, 20)):
        H += left * k * np.exp(-((u - cu) / su) ** 2 - ((v - cv) / sv) ** 2)
    for k, cu, cv, su, sv in ((22, 1590, 440, 32, 20), (11, 1440, 420, 70, 16), (9, 620, 355, 60, 16)):
        H += (1 - left) * k * np.exp(-((u - cu) / su) ** 2 - ((v - cv) / sv) ** 2)
    g = t + H + np.sqrt(x * x + 60) * .32
    z0 = np.zeros_like(g)
    slow = noise(a / 260, z0, z0, seed + 9)
    b1 = noise(g / 15, slow * .6, z0, seed + 4)
    b2 = noise(g / 5.2, slow, z0, seed + 5)
    b3 = noise(g / 1.9, a / 400, z0, seed + 6)
    # broken dark streaks and light fibre bundles that follow the figure; only a trace of closed growth lines
    streak = ss(.12, .50, noise(a / 110, g / 2.7, xx / 9, seed + 7))
    streak2 = ss(.10, .48, noise(a / 60, g / 1.05, xx / 4, seed + 8))
    silk = noise(a / 58, g / 1.7, xx / 5, seed + 18)
    vein = (1 - np.abs(noise(g / 12.5, a / 300, z0, seed + 19))) ** 18
    fib = noise(a / 30, g / .70, xx / .9, seed + 10)
    fib2 = noise(a / 14, g / .42, xx / .5, seed + 11)
    pore = ss(.30, .52, noise(a / 9.5, g / .88, xx / 1.1, seed + 12)) * ss(-.25, .35, b2 + .4)
    chat = fbm(a / 34, t / 26, xx / 30, seed + 13, 2)
    blot = fbm(a / 90, t / 34, xx / 40, seed + 14, 3)
    tone = .45 + .38 * b1 + .24 * b2 + .14 * b3 + .46 * blot + .15 * chat + .16 * silk
    tone = np.clip(tone, 0, 1)
    c = mix(np.repeat(np.array([[.019, .0056, .0040]], np.float32), len(g), 0), (.122, .0310, .0140), ss(.08, .60, tone))
    c = mix(c, (.335, .1030, .0410), ss(.52, 1.0, tone))
    c *= np.clip(1 + .58 * fib + .46 * fib2 + .16 * chat, .18, 2.2)[:, None]
    dark = np.clip(.85 * streak * (.45 + .8 * ss(.35, -.35, b1)) + .62 * streak2 * (.6 + .6 * ss(.4, -.3, blot)) + .40 * vein, 0, .93)
    c = mix(c, (.0085, .0032, .0026), dark)
    c = mix(c, (.011, .0042, .0033), .74 * pore)
    h -= pore * 6e-6
    sh.slope_noise(1.1, 14, 1.1, .010, seed + 15, None, 1)
    sh.slope_noise(30, 40, 30, .010, seed + 16, None, 2)       # hand-rubbed lacquer is never quite flat
    sh.slope_noise(5, 7, 5, .005, seed + 17, None, 2)

    # checkered grip panels, both sides
    side = gr & (np.abs(sh.nx) > .35)
    Q = np.array([(1172.5, 466.2), (1220.8, 469.4), (1268, 587.4), (1222.6, 607.2)])
    cen = Q.mean(0)
    d = np.full(u.shape, -1e9, np.float32)
    for i in range(4):
        p0, p1 = Q[i], Q[(i + 1) % 4]
        nrm = np.array([p1[1] - p0[1], p0[0] - p1[0]]) / np.linalg.norm(p1 - p0)
        if nrm @ (cen - p0) > 0:
            nrm = -nrm
        d = np.maximum(d, (u - p0[0]) * nrm[0] + (v - p0[1]) * nrm[1])
    # soften the panel corners
    inside = side * stamp(d + 1.2, .9)
    border = side * np.exp(-((d + .3) / .8) ** 2)
    ax = np.array([.33, .944])
    al, ac = (u - cen[0]) * ax[0] + (v - cen[1]) * ax[1], (u - cen[0]) * ax[1] - (v - cen[1]) * ax[0]
    tri = lambda q: 1 - np.abs((q % 1) - .5) * 2
    pitch = 4.9
    e1, e2 = (al * .57 + ac * .82) / pitch, (al * .57 - ac * .82) / pitch
    dia = np.minimum(1 - tri(e1), 1 - tri(e2))        # 0 in the cuts, 1 on the points
    h += inside * (-.55e-3 + .74e-3 * np.minimum(dia, .84))
    h -= border * .22e-3
    tip = inside * ss(.52, .86, dia)
    c = mix(c, (.022, .0070, .0045), np.clip(inside * .72 * (1 - ss(.05, .5, dia)) + .5 * border, 0, .9))
    c = mix(c, (.42, .165, .085), .62 * tip * np.clip(.8 + .6 * chat, 0, 1.2))

    # wear: rubbed edges, hairlines, a few dents, dirt in the joints
    sc, dn = sh.scratch_layers(rng, [
        (1500, (4, 34), (.04, .08), (.0006, .002), (.06, .25)),
        (110, (4, 26), (.07, .13), (.004, .012), (.3, .7)),
        (18, (4, 16), (.12, .2), (.015, .03), (.7, 1.0)),
    ], 90, (.2, 1.1), (.05, .12))
    n2 = fbm(u / 11, v / 11, x / 11, seed + 20, 4)
    edge = ss(.14, .6, sh.edge) * np.clip(.7 + .9 * n2, 0, 1)
    dirt = np.clip(ss(.2, .8, 1 - sh.aos) * (.8 + .6 * n2), 0, 1) * (1 - inside)
    c = mix(c, (.28, .085, .032), np.clip(.30 * edge + .30 * sc * (sc > .3), 0, .5))
    c = mix(c, (.014, .0065, .0045), .75 * dirt)
    smear = ss(.05, .5, fbm(u / 30, v / 20, x / 20, seed + 22, 3))
    rough = .205 + .05 * smear + .03 * np.abs(n2) + .02 * fib + .10 * pore + .22 * sc + .28 * dirt + .08 * dn + inside * (.10 + .10 * (1 - dia))
    sh.finish(out, c.astype(np.float32), np.clip(rough, .08, .9).astype(np.float32), np.zeros_like(h))


if __name__ == '__main__':
    maps, out = sys.argv[1:3]
    gold(Sheet(maps, 'ak47_gold_receiver'), out, 7)
    gold(Sheet(maps, 'ak47_gold_barrel'), out, 23)
    walnut(Sheet(maps, 'ak47_walnut'), out, 41)
