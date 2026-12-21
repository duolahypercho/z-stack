"""Weapon modelling in reference-picture space (runs inside Blender).

(u, v) are pixels of the straight side view, x is the half-width in the same unit, positive on the side away from the
camera. `Space` maps that to metres: barrel or blade on +Y, up +Z, the weapon's origin where you put it.

    sp = Space(length_m=.88, front=28, back=1723, origin=(1103, 392.7), picture=(1774, 887))
    b = Builder()
    b.use('gold', 'receiver', 'rifle')              # material, painted region, object
    b.prism(rp([(780, 340), (1280, 344, 4), (1280, 414, 4), (780, 398)]), -31, 31, 1.6)
    objs = assemble(b, sp, 'rifle', {'trigger': (1103, 392.7, 0)}, {'muzzle_point': (28, 346, 0)}, 'maps')
    clay('clay.png', sp)

`assemble` needs a Python with numpy, scipy and pillow for the UV packer: pass python=..., or set WEAPON_PY.
"""
import json
import math
import os
import subprocess
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry


class Space:
    """Reference pixels to metres. `front` and `back` are the u of the two ends that are length_m apart."""
    def __init__(self, length_m, front, back, origin, picture):
        self.S = length_m / abs(back - front)
        self.u0, self.v0 = origin
        self.picture = tuple(picture)
        self.side = 1 if front < back else -1       # 1: points left in the picture, camera on -X; -1: points right, camera on +X

    def __call__(self, p):
        return (self.side * p[2] * self.S, self.side * (self.u0 - p[0]) * self.S, (self.v0 - p[1]) * self.S)

    def data(self):
        return dict(S=self.S, u0=self.u0, v0=self.v0, side=self.side, picture=self.picture)

    def camera(self, name='cam_reference'):
        """Orthographic camera on the picture's exact framing."""
        cam = bpy.data.objects.get(name)
        if cam is None:
            cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
            bpy.context.scene.collection.objects.link(cam)
        w, h = self.picture
        cam.data.type, cam.data.ortho_scale = 'ORTHO', max(w, h) * self.S
        cam.location = Vector(self((w / 2, h / 2, -3 / self.S)))
        cam.rotation_euler = (math.pi / 2, 0, -self.side * math.pi / 2)
        return cam


def pchip(pts):
    """Monotone cubic through (x, y) points."""
    p = np.array(sorted(pts), float)
    x, y = p[:, 0], p[:, 1]
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros(len(x))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(q):
        q = min(max(q, x[0]), x[-1])
        i = min(max(int(np.searchsorted(x, q)) - 1, 0), len(h) - 1)
        t = (q - x[i]) / h[i]
        return float((2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * h[i] * m[i]
                     + (-2 * t**3 + 3 * t**2) * y[i + 1] + (t**3 - t**2) * h[i] * m[i + 1])
    return f


def curve2(pts):
    """Catmull-Rom style 2D curve by chord length, parameter 0..1 at equal index steps."""
    p = np.array(pts, float)
    k = np.arange(len(p)) / (len(p) - 1)
    m = np.gradient(p, axis=0)

    def f(t):
        s = min(max(t, 0), 1) * (len(p) - 1)
        i = min(int(s), len(p) - 2)
        t = s - i
        return ((2 * t**3 - 3 * t**2 + 1) * p[i] + (t**3 - 2 * t**2 + t) * m[i]
                + (-2 * t**3 + 3 * t**2) * p[i + 1] + (t**3 - t**2) * m[i + 1])
    f.k = k
    return f


def rp(pts, k=4):
    """Closed polygon with filleted corners: points are (a, b) or (a, b, radius)."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = (np.array(pts[(i + j) % n][:2], float) for j in (-1, 0, 1))
        r = pts[i][2] if len(pts[i]) > 2 else 0
        if r <= 0:
            out.append(tuple(p1))
            continue
        a, b = p0 - p1, p2 - p1
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        th = math.acos(max(-1, min(1, float(a @ b))))
        if math.pi - th < 0.03:
            out.append(tuple(p1))
            continue
        d = min(r / math.tan(th / 2), 0.48 * la, 0.48 * lb)
        r = d * math.tan(th / 2)
        bis = (a + b) / np.linalg.norm(a + b)
        c = p1 + bis * (r / math.sin(th / 2))
        s0, s1 = p1 + a * d - c, p1 + b * d - c
        turn = math.pi - th
        m = max(1, int(round(k * turn / (math.pi / 2))))
        a0 = math.atan2(s0[1], s0[0])
        da = math.atan2(s1[1], s1[0]) - a0
        da = (da + math.pi) % (2 * math.pi) - math.pi
        for j in range(m + 1):
            q = a0 + da * j / m
            out.append((c[0] + r * math.cos(q), c[1] + r * math.sin(q)))
    return out


def offset(poly, d):
    """Inward miter offset of a closed polygon."""
    p = np.array(poly, float)
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    e = np.roll(p, -1, 0) - p
    e /= np.linalg.norm(e, axis=1)[:, None] + 1e-12
    nrm = np.stack([-e[:, 1], e[:, 0]], 1) * (1 if area > 0 else -1)
    n0 = np.roll(nrm, 1, 0)
    den = 1 + np.sum(n0 * nrm, 1)
    o = (n0 + nrm) / np.maximum(den, 0.35)[:, None]
    return p + o * d


def folds(poly, d):
    """True when the inward offset turns an edge round, which leaves flipped slivers."""
    p, q = np.array([c[:2] for c in poly], float), offset(poly, d)
    return bool((((np.roll(p, -1, 0) - p) * (np.roll(q, -1, 0) - q)).sum(1) < -1e-9).any())


def rim_cuts(poly, first=0):
    """Where to cut the rim strip of an extruded outline, so no piece is longer than the outline: one long strip sets the
    texture density of the whole material."""
    p = np.array([q[:2] for q in poly], float)
    step = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    cuts, run = [first], 0
    for s in range(len(p)):
        j = (first + s) % len(p)
        if run and run + step[j] > 1.05 * np.ptp(p, axis=0).max():
            cuts.append(j)
            run = 0
        run += step[j]
    return cuts


def rrect(u, vt, vb, hw, rt, rb, kt=5, kb=5, side=(), bot=(), top=(), bulge=0.0, hwt=None):
    """Rounded-rectangle ring at station u, from bottom centre round by -x to the top and back."""
    rt, rb = min(rt, hw - .5), min(rb, hw - .5)
    h = [(0, vb)] + [(-b, vb) for b in bot]
    for i in range(kb + 1):
        a = math.pi / 2 * i / kb
        h.append((-(hw - rb) - rb * math.sin(a), vb - rb + rb * math.cos(a)))
    for s in side:
        h.append((-hw - bulge * math.sin(math.pi * s), (vb - rb) + (vt + rt - vb + rb) * s))
    for i in range(kt + 1):
        a = math.pi / 2 * i / kt
        h.append((-(hw - rt) - rt * math.cos(a), vt + rt - rt * math.sin(a)))
    h += [(-t, vt) for t in reversed(top)] + [(0, vt)]
    if hwt is not None:
        h = [(x * (1 + (hwt / hw - 1) * (vb - v) / (vb - vt)), v) for x, v in h]
    full = h + [(-x, v) for x, v in reversed(h[1:-1])]
    return [(u, v, x) for x, v in full]


class Builder:
    def __init__(self):
        self.v, self.f, self.mat, self.region, self.obj = [], [], [], [], []
        self.mats, self.regions, self.objs = [], [], []
        self.seam, self.sharp = set(), set()
        self.cur = None

    def use(self, mat, region, obj):
        """What the next faces belong to: material, region the painter can address, separate object."""
        self.cur = tuple(k.index(n) if n in k else (k.append(n), len(k) - 1)[1]
                         for k, n in ((self.mats, mat), (self.regions, region), (self.objs, obj)))

    def V(self, p):
        self.v.append(tuple(float(c) for c in p))
        return len(self.v) - 1

    def F(self, *i):
        self.f.append(tuple(i))
        for k, c in zip((self.mat, self.region, self.obj), self.cur):
            k.append(c)

    def E(self, a, b, sharp=False):
        self.seam.add(frozenset((a, b)))
        if sharp:
            self.sharp.add(frozenset((a, b)))

    def loop_seam(self, ids, sharp=False, closed=True):
        n = len(ids)
        for j in range(n if closed else n - 1):
            self.E(ids[j], ids[(j + 1) % n], sharp)

    # ---- primitives -------------------------------------------------------------------------
    def loft(self, rings, cap0=True, cap1=True, seams=(0,), closed=True, seam_rings=(), skip=None):
        idx = [[self.V(p) for p in r] for r in rings]
        n = len(rings[0])
        for i in range(len(idx) - 1):
            for j in range(n if closed else n - 1):
                if skip and skip(i, j):
                    continue
                k = (j + 1) % n
                self.F(idx[i][j], idx[i][k], idx[i + 1][k], idx[i + 1][j])
            for s in seams:
                self.E(idx[i][s], idx[i + 1][s])
        if cap0:
            self.F(*idx[0])
            self.loop_seam(idx[0])
        if cap1:
            self.F(*reversed(idx[-1]))
            self.loop_seam(idx[-1])
        for i in seam_rings:
            self.loop_seam(idx[i], closed=closed)
        return idx

    def prism(self, outline, x0, x1, bev=1.5, seg=2, hole=None, axis='x', cut=0, mirror=False, caps=(1, 1), back=None):
        """Extrude a closed 2D outline along x (or u) with rounded cap edges and an optional hole.

        `back` ('lo' or 'hi') names an end buried in another part: it gets no bevel and no cap."""
        def place(q, w):
            return (q[0], q[1], w) if axis == 'x' else (w, q[1], q[0])
        prof = []
        for i in range(seg + 1):
            a = math.pi / 2 * i / seg
            prof.append((bev * (1 - math.sin(a)), bev * (1 - math.cos(a))))
        lo = [(0, x0)] if back == 'lo' else [(o, x0 + d) for o, d in prof]
        hi = [(0, x1)] if back == 'hi' else [(o, x1 - d) for o, d in reversed(prof)]
        steps = lo + hi
        ia = len(lo) - 1
        for poly, sgn in ((outline, 1), (hole, -1)):
            if poly is not None and len(prof) > 1 and folds(poly, sgn * bev):
                print('NOTE %s: a %g px bevel folds over at a tight corner of the outline; use a corner radius of at least the bevel' % (self.regions[self.cur[1]], bev))
        caps = (caps[0] and back != 'lo', caps[1] and back != 'hi')
        loops = []
        for poly, sgn in ((outline, 1), (hole, -1)):
            if poly is None:
                continue
            ids = [[self.V(place(q, w)) for q in offset(poly, sgn * o)] for o, w in steps]
            n = len(poly)
            for i in range(len(ids) - 1):
                for j in range(n):
                    k = (j + 1) % n
                    self.F(ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j])
            self.loop_seam(ids[ia])
            self.loop_seam(ids[ia + 1])
            for c in rim_cuts(poly, cut % n):
                self.E(ids[ia][c], ids[ia + 1][c])
            loops.append(ids)
        for end, on in ((0, caps[0]), (-1, caps[1])):
            if not on:
                continue
            if hole is None:
                self.F(*loops[0][end])
            else:
                flat = loops[0][end] + loops[1][end]
                ax = (0, 1) if axis == 'x' else (2, 1)
                tri = geometry.tessellate_polygon(
                    [[Vector((self.v[i][ax[0]], self.v[i][ax[1]], 0)) for i in l[end]] for l in loops])
                for t in tri:
                    self.F(*[flat[i] for i in t])
        if mirror:
            self.prism(outline, -x1, -x0, bev, seg, hole, axis, cut, False, (caps[1], caps[0]),
                       {'lo': 'hi', 'hi': 'lo', None: None}[back])

    def lathe(self, prof, cv, cx=0.0, n=24, cap0=False, cap1=False, crease=38, shift=None, seam_a=0.5):
        """Revolve (u, r) about an axis along the barrel. Creases over `crease` degrees get seams."""
        rings, ids = [], []
        for u, r in prof:
            if r <= 0:
                ids.append([self.V((u, cv, cx))])
                continue
            ring = []
            for j in range(n):
                a = 2 * math.pi * j / n
                v, x = cv - r * math.cos(a), cx + r * math.sin(a)
                ring.append(self.V((u + (shift(v, r) if shift else 0), v, x)))
            ids.append(ring)
        self._ringfaces(ids, prof, n, crease, int(n * seam_a), cap0, cap1)
        return ids

    def boss(self, prof, cu, cv, n=16, cap0=False, cap1=False, crease=38, long_seam=True, mirror=False):
        """Revolve (x, r) about an axis across the weapon: rivets, pins, knobs."""
        ids = []
        for x, r in prof:
            if r <= 0:
                ids.append([self.V((cu, cv, x))])
                continue
            ids.append([self.V((cu + r * math.cos(2 * math.pi * j / n + .2),
                                cv + r * math.sin(2 * math.pi * j / n + .2), x)) for j in range(n)])
        self._ringfaces(ids, prof, n, crease, 0 if long_seam else None, cap0, cap1)
        if mirror:
            self.boss([(-x, r) for x, r in prof], cu, cv, n, cap0, cap1, crease, long_seam)

    def _ringfaces(self, ids, prof, n, crease, seam_j, cap0, cap1):
        for i in range(len(ids) - 1):
            a, b = ids[i], ids[i + 1]
            for j in range(n):
                k = (j + 1) % n
                if len(a) == 1:
                    self.F(a[0], b[k], b[j])
                elif len(b) == 1:
                    self.F(a[j], a[k], b[0])
                else:
                    self.F(a[j], a[k], b[k], b[j])
            if seam_j is not None and len(a) > 1 and len(b) > 1:
                self.E(a[seam_j], b[seam_j])
        for i in range(1, len(ids) - 1):
            d0 = math.atan2(prof[i][1] - prof[i - 1][1], prof[i][0] - prof[i - 1][0])
            d1 = math.atan2(prof[i + 1][1] - prof[i][1], prof[i + 1][0] - prof[i][0])
            t = abs((d1 - d0 + math.pi) % (2 * math.pi) - math.pi)
            if math.degrees(t) > crease and len(ids[i]) > 1:
                self.loop_seam(ids[i], sharp=math.degrees(t) > 55)
        if cap0 and len(ids[0]) > 1:
            self.F(*ids[0])
            self.loop_seam(ids[0], True)
        if cap1 and len(ids[-1]) > 1:
            self.F(*reversed(ids[-1]))
            self.loop_seam(ids[-1], True)

    def rivet(self, u, v, r, xs, h=3.0, n=12, sides=(-1, 1)):
        """Domed head on both flanks at half-width xs."""
        for s in sides:
            self.boss([(s * (xs - .4), r * 1.02), (s * (xs + .46 * h), r * .93),
                       (s * (xs + .88 * h), r * .55), (s * (xs + h), 0)], u, v, n, long_seam=False, crease=180)

    def pin(self, u, v, r, xs, h=1.8, n=12, sides=(-1, 1)):
        """Flat pin head on both flanks at half-width xs."""
        for s in sides:
            self.boss([(s * (xs - .4), r), (s * (xs + h - .4), r), (s * (xs + h), r - .7), (s * (xs + h), 0)], u, v, n,
                      long_seam=False, crease=180)


# ------------------------------------------------------------------------------------------ assembly
def combined(b, sp):
    """One mesh with region and object ids, seams, sharp edges and tidy caps."""
    me = bpy.data.meshes.new('combined')
    me.from_pydata([sp(p) for p in b.v], [], b.f)
    for nm, vals in (('region', b.region), ('part', b.obj)):
        me.attributes.new(nm, 'INT', 'FACE').data.foreach_set('value', vals)
    me.polygons.foreach_set('material_index', b.mat)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for e in b.seam:
        if len(e) == 2:
            i, j = e
            ed = bm.edges.get((bm.verts[i], bm.verts[j]))
            if ed:
                ed.seam = True
                if e in b.sharp:
                    ed.smooth = False
    res = bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.join_triangles(bm, faces=res['faces'], angle_face_threshold=.02, angle_shape_threshold=1.2, cmp_seam=True, cmp_sharp=True, cmp_materials=True)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    me.update()
    return me


def weighted_normals(me):
    """Corner normals weighted by angle x area^2 inside each smooth fan: flats stay flat, bevels carry the turn."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    out = [None] * len(me.loops)
    area = [f.calc_area() for f in bm.faces]
    for v in bm.verts:
        loops = list(v.link_loops)
        left = set(loops)
        while left:
            grp, todo = [], [left.pop()]
            while todo:
                lp = todo.pop()
                grp.append(lp)
                for e in (lp.edge, lp.link_loop_prev.edge):
                    if not e.smooth:
                        continue
                    for o in loops:
                        if o in left and o is not lp and e in (o.edge, o.link_loop_prev.edge):
                            left.discard(o)
                            todo.append(o)
            n = Vector()
            for lp in grp:
                a = area[lp.face.index]
                n += lp.face.normal * (lp.calc_angle() * a * a)
            n = n.normalized() if n.length > 0 else grp[0].face.normal.copy()
            for lp in grp:
                out[lp.index] = n if n.dot(lp.face.normal) > -.2 else lp.face.normal.copy()
    # bmesh loop indices follow mesh order after from_mesh
    bm.free()
    me.normals_split_custom_set([tuple(n) for n in out])


def islands(me, mat):
    """Groups of polygons joined across non-seam edges."""
    par = list(range(len(me.polygons)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    seam = {e.key for e in me.edges if e.use_seam}
    first = {}
    for p in me.polygons:
        for k in p.edge_keys:
            if k in seam:
                continue
            key = (k, mat[p.index])
            if key in first:
                par[find(p.index)] = find(first[key])
            else:
                first[key] = p.index
    out = {}
    for p in me.polygons:
        out.setdefault((int(mat[p.index]), find(p.index)), []).append(p.index)
    return out


def unwrap(ob, mats, small, res, python):
    """One UV square per material: unwrap at even density, shrink the `small` (unseen) regions, pack by true shape."""
    me = ob.data
    me.uv_layers.new(name='UVMap')
    vl = bpy.context.view_layer
    vl.update()
    for o in vl.objects:
        o.select_set(o == ob)
    vl.objects.active = ob
    n = len(me.polygons)
    region, mat = np.empty(n, np.int32), np.empty(n, np.int32)
    me.attributes['region'].data.foreach_get('value', region)
    me.polygons.foreach_get('material_index', mat)
    bpy.context.scene.tool_settings.mesh_select_mode = (False, False, True)
    for m in range(len(mats)):
        bpy.ops.object.mode_set(mode='OBJECT')
        me.vertices.foreach_set('select', np.zeros(len(me.vertices), bool))
        me.edges.foreach_set('select', np.zeros(len(me.edges), bool))
        me.polygons.foreach_set('select', mat == m)
        me.update()
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=False, correct_aspect=True, margin=0)
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.align_rotation(method='AUTO')
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    unseen = np.isin(region, small)
    for p in me.polygons:
        if unseen[p.index]:
            uv[list(p.loop_indices)] *= .3
    isl = islands(me, mat)
    data, keys = {}, {}
    for (m, _), ps in isl.items():
        data.setdefault(mats[m], []).append([uv[list(me.polygons[p].loop_indices)].astype(float) for p in ps])
        keys.setdefault(mats[m], []).append(ps)
    with tempfile.TemporaryDirectory() as t:
        np.save(t + '/islands.npy', data, allow_pickle=True)
        r = subprocess.run([python, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pack_uv.py'), t + '/islands.npy', t + '/packed.npy'],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('UV packing failed (does %s have numpy, scipy and pillow?)\n%s' % (python, r.stderr[-1500:]))
        print(r.stdout.strip())
        res_ = np.load(t + '/packed.npy', allow_pickle=True).item()
    for name, places in res_.items():
        for ps, polys, (k, s, off, d) in zip(keys[name], data[name], places):
            for p, q in zip(ps, polys):
                x, y = q[:, 0], q[:, 1]
                x, y = [(x, y), (-y, x), (-x, -y), (y, -x)][k]
                uv[list(me.polygons[p].loop_indices)] = np.stack([(x - off[0]) * s + d[0], (y - off[1]) * s + d[1]], 1)
    me.uv_layers[0].data.foreach_set('uv', uv.ravel())
    me.update()
    for m, name in enumerate(mats):
        au = a3 = 0
        for p in me.polygons:
            if mat[p.index] == m and not unseen[p.index]:
                x, y = uv[list(p.loop_indices)].T
                au += abs(.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
                a3 += p.area
        print('%s: %.1f texels per mm at %d' % (name, math.sqrt(au / max(a3, 1e-12)) * res / 1000, res))


def assemble(b, sp, root, origins, empties, maps, small=('dark', 'hidden'), res=2048, python=None):
    """Separate, parented objects with UVs and flat-keeping normals. `origins` and `empties` are name: (u, v, x).

    Every object named in b.use needs an origin; the root's is the Space origin. Writes maps/space.json for the painter."""
    lost = [n for n in b.objs if n != root and n not in origins]
    if lost or root not in b.objs:
        raise ValueError('objects without an origin: %s' % (lost or root))
    ob = bpy.data.objects.new('combined', combined(b, sp))
    sc = bpy.context.scene.collection
    sc.objects.link(ob)
    mats = [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in b.mats]
    for m in mats:
        ob.data.materials.append(m)
    unwrap(ob, b.mats, [b.regions.index(n) for n in small if n in b.regions], res, python or os.environ.get('WEAPON_PY', 'python3'))
    out = {}
    for k, nm in enumerate(b.objs):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        part = bm.faces.layers.int['part']
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[part] != k], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        o = Vector((0, 0, 0)) if nm == root else Vector(sp(origins[nm]))
        bmesh.ops.translate(bm, verts=bm.verts, vec=-o)
        me = bpy.data.meshes.new(nm)
        bm.to_mesh(me)
        bm.free()
        me.attributes.remove(me.attributes['part'])
        idx = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('material_index', idx)
        used = np.unique(idx)
        me.materials.clear()
        for i in used:
            me.materials.append(mats[i])
        me.polygons.foreach_set('material_index', np.searchsorted(used, idx).astype(np.int32))
        weighted_normals(me)
        out[nm] = bpy.data.objects.new(nm, me)
        out[nm].location = o
        sc.objects.link(out[nm])
    for nm, p in empties.items():                       # same axes as the weapon: +Y towards the muzzle
        e = out[nm] = bpy.data.objects.new(nm, None)
        e.empty_display_type, e.empty_display_size, e.location = 'ARROWS', .03, sp(p)
        sc.objects.link(e)
    for nm, o in out.items():
        if nm != root:
            o.parent = out[root]
    bpy.data.objects.remove(ob)
    bpy.context.view_layer.update()
    os.makedirs(maps, exist_ok=True)
    json.dump(dict(sp.data(), regions=b.regions, materials=b.mats, root=root), open(os.path.join(maps, 'space.json'), 'w'), indent=1)
    n = {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in out.items() if o.type == 'MESH'}
    print('triangles', n, 'total', sum(n.values()))
    return out


def clay(path, sp):
    """Grey render on the reference framing with an alpha silhouette, for match_reference.py silhouette."""
    s = bpy.context.scene
    s.camera = sp.camera()
    s.render.engine = 'BLENDER_WORKBENCH'
    s.display.shading.light, s.display.shading.show_cavity = 'MATCAP', True
    s.render.resolution_x, s.render.resolution_y = sp.picture
    s.render.resolution_percentage, s.render.film_transparent = 100, True
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGBA'
    s.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    s.render.film_transparent = False


def empty_scene():
    """Fresh file for a build script."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
