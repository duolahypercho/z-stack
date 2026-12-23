"""Find and repair bumps on car body panels while the body lines stay put.

Runs in Blender's Python, in metres. `check` measures, `fair` repairs a mesh,
`stripes` gives it a striped reflection material that shows every wobble.

Each vertex is compared with a smooth curved surface fitted to its neighbours.
A designed crown fits that surface. A bump stands off it, and a fine ripple
tilts away from it: paint shows a tilt of half a degree even where the height
error is far below a tenth of a millimetre. Body lines, panel edges and anything
in the "keep" vertex group split the mesh into panels: fits never reach across
them and `fair` never moves them.
"""

import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

KEEP = "keep"


class _Skin:
    """The mesh in world space, with vertices split only for UVs or normals joined."""

    def __init__(self, obj):
        mesh = obj.data
        n = len(mesh.vertices)
        co = np.empty(n * 3)
        mesh.vertices.foreach_get("co", co)
        world = np.array(obj.matrix_world)
        pts = np.einsum("ij,kj->ki", world[:3, :3], co.reshape(-1, 3)) + world[:3, 3]
        if not n or not np.isfinite(pts).all():
            raise ValueError(f"{obj.name}: expected finite vertices")
        _, first, self.of = np.unique(np.round(pts, 5), axis=0,
                                      return_index=True, return_inverse=True)
        self.of = self.of.ravel()
        self.pts = pts[first]
        self.count = len(first)

        corner = np.empty(len(mesh.loops), dtype=np.int64)
        mesh.loops.foreach_get("vertex_index", corner)
        begin = np.empty(len(mesh.polygons), dtype=np.int64)
        size = begin.copy()
        mesh.polygons.foreach_get("loop_start", begin)
        mesh.polygons.foreach_get("loop_total", size)
        self.corner = self.of[corner]
        self.face = np.repeat(np.arange(len(begin)), size)
        follow = np.arange(len(corner)) + 1
        follow[begin + size - 1] = begin
        self.follow = self.corner[follow]
        self.faces = len(begin)

        pair = np.sort(np.stack([self.corner, self.follow], axis=1), axis=1)
        pair = pair[pair[:, 0] != pair[:, 1]]
        self.edges, uses = np.unique(pair, axis=0, return_counts=True)
        self.edge = uses != 2
        sharp, seam = (np.empty(len(mesh.edges), bool) for _ in range(2))
        mesh.edges.foreach_get("use_edge_sharp", sharp)
        mesh.edges.foreach_get("use_seam", seam)
        if (sharp | seam).any():
            ends = np.empty(len(mesh.edges) * 2, dtype=np.int64)
            mesh.edges.foreach_get("vertices", ends)
            ends = np.sort(self.of[ends.reshape(-1, 2)[sharp | seam]], axis=1)
            code = self.edges @ (self.count, 1)
            self.edge |= np.isin(code, ends @ (self.count, 1))
        self.aim()

    def aim(self):
        """Recompute vertex normals, weighted by face area."""
        cross = np.cross(self.pts[self.corner], self.pts[self.follow])
        flat = np.stack([np.bincount(self.face, cross[:, k], self.faces)
                         for k in range(3)], axis=1)
        self.flat = flat / np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-20)
        self.nor = np.stack([np.bincount(self.corner, flat[self.face, k], self.count)
                             for k in range(3)], axis=1)
        self.nor /= np.maximum(np.linalg.norm(self.nor, axis=1, keepdims=True), 1e-20)

    def joined(self, mask, *, every=False):
        """A per-vertex mask of the mesh as a mask of the joined vertices."""
        hits = np.bincount(self.of, weights=mask, minlength=self.count)
        return hits == np.bincount(self.of, minlength=self.count) if every else hits > 0

    def bend(self):
        """Angle between the two faces at each edge, in degrees (0 at open edges)."""
        pair = np.sort(np.stack([self.corner, self.follow], axis=1), axis=1) @ (self.count, 1)
        order = np.argsort(pair, kind="stable")
        pair, face = pair[order], self.face[order]
        at = np.searchsorted(pair, self.edges @ (self.count, 1))
        two = np.flatnonzero(~self.edge)
        cos = np.einsum("ij,ij->i", self.flat[face[at[two]]], self.flat[face[at[two] + 1]])
        out = np.zeros(len(self.edges))
        out[two] = np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))
        return out

    def step(self, free):
        """Typical edge length between free vertices."""
        e = self.edges[free[self.edges].all(axis=1)]
        if not len(e):
            return math.inf
        return float(np.median(np.linalg.norm(self.pts[e[:, 0]] - self.pts[e[:, 1]], axis=1)))


def _on(obj, materials):
    """Vertices wholly on faces with these materials (names or their beginnings)."""
    mesh, keep = obj.data, np.ones(len(obj.data.vertices), bool)
    if not materials:
        return keep
    slots = [bool(s.material) and s.material.name.startswith(tuple(materials))
             for s in obj.material_slots]
    if not any(slots):
        raise ValueError(f"{obj.name}: none of {tuple(materials)} on it")
    used = np.zeros(len(keep), bool)
    for face in mesh.polygons:
        ids = list(face.vertices)
        used[ids] = True
        if not slots[min(face.material_index, len(slots) - 1)]:
            keep[ids] = False
    return keep & used


def _groups(count, edges):
    """The connected group of each vertex."""
    label = np.arange(count)
    while len(edges):
        a, b = label[edges[:, 0]], label[edges[:, 1]]
        apart = a != b
        if not apart.any():
            break
        low, high = np.minimum(a, b)[apart], np.maximum(a, b)[apart]
        np.minimum.at(label, high, low)
        while (label[label] != label).any():
            label = label[label]
    return label


def lines(obj, *, angle=25.0, reach=0.012):
    """Mask of vertices on body lines, open edges, marked edges or in "keep".

    A line is a turn of `angle` degrees within about `reach` metres, at least
    40 mm long, so a rounded crease counts as well as a hard one. Softer lines
    must be marked by hand.
    """
    skin = _Skin(obj)
    return _lines(obj, skin, angle, reach)[skin.of]


def _lines(obj, skin, angle, reach=0.012, shortest=0.04):
    edges, count = skin.edges, skin.count
    fixed = np.zeros(count, bool)
    fixed[edges[skin.edge].ravel()] = True
    group = obj.vertex_groups.get(KEEP)
    if group:
        for v in obj.data.vertices:
            if any(g.group == group.index and g.weight > 0.5 for g in v.groups):
                fixed[skin.of[v.index]] = True
    # Average the normals out to `reach`. Two sides of a line cancel in part,
    # which shortens the average; fine noise barely does.
    step = skin.step(np.ones(count, bool))
    mean = skin.nor.copy()
    a, b = edges[:, 0], edges[:, 1]
    links = 1.0 + np.bincount(a, minlength=count) + np.bincount(b, minlength=count)
    for _ in range(int(np.clip((reach / step) ** 2, 1, 40))):
        mean = np.stack([mean[:, k] + np.bincount(a, mean[b, k], count)
                         + np.bincount(b, mean[a, k], count) for k in range(3)], axis=1)
        mean /= links[:, None]
    found = np.linalg.norm(mean, axis=1) < math.cos(math.radians(angle / 2))
    found[edges[skin.bend() > angle].ravel()] = True
    # A short speck is a defect to repair and not a line to protect.
    label = _groups(count, edges[found[edges].all(axis=1)])
    low, high = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(low, label[found], skin.pts[found])
    np.maximum.at(high, label[found], skin.pts[found])
    longest = np.where(np.isfinite(low), high - low, 0.0).max(axis=1)
    return fixed | (found & (longest[label] >= shortest))


def _split(obj, materials, angle, radius):
    """The joined mesh, its fixed vertices, its panels, and whether it is dense enough."""
    skin = _Skin(obj)
    mask = _lines(obj, skin, angle) | ~skin.joined(_on(obj, materials), every=True)
    panel = _groups(skin.count, skin.edges[~mask[skin.edges].any(axis=1)])
    panel[mask] = -1
    step = skin.step(~mask)
    return skin, mask, panel, step, step <= radius / 3


def _fit(pts, nor, panel, todo, radius, step):
    """Height (m) and tilt (degrees) of each vertex against its fitted surface.

    NaN where too few neighbours lie on the same panel.
    """
    high, tilt = np.full(len(pts), np.nan), np.full(len(pts), np.nan)
    use = np.flatnonzero(panel >= 0)
    at, face, own = pts[use], nor[use], panel[use]
    if step < radius / 8:  # thin a dense scan to one averaged point per cell
        cell = np.floor(at / (radius / 7)).astype(np.int64)
        side = np.abs(face).argmax(axis=1) * 2 + (np.take_along_axis(
            face, np.abs(face).argmax(axis=1)[:, None], axis=1)[:, 0] > 0)
        _, inv, n = np.unique(np.column_stack([cell, own, side]), axis=0,
                              return_inverse=True, return_counts=True)
        inv = inv.ravel()
        mean = [np.stack([np.bincount(inv, q[:, k]) for k in range(3)], axis=1) / n[:, None]
                for q in (at, face)]
        one = np.zeros(len(n), dtype=np.int64)
        one[inv] = own
        at, face, own = mean[0], mean[1], one
    tree = KDTree(len(at))
    for k, q in enumerate(at):
        tree.insert(q, k)
    tree.balance()
    for begin in range(0, len(todo), 8000):
        ids = todo[begin:begin + 8000]
        near = [[h[1] for h in tree.find_range(Vector(pts[i]), radius)] for i in ids]
        wide = max(16, max(map(len, near)))
        idx = np.zeros((len(ids), wide), dtype=np.int64)
        has = np.zeros((len(ids), wide), bool)
        for row, hit in enumerate(near):
            idx[row, :len(hit)] = hit
            has[row, :len(hit)] = True
        has &= own[idx] == panel[ids][:, None]
        has &= np.einsum("ijk,ik->ij", face[idx], nor[ids]) > 0.5
        good = has.sum(axis=1) >= 16
        ids, idx, has = ids[good], idx[good], has[good]
        if not len(ids):
            continue
        d = at[idx] - pts[ids][:, None]
        n = np.einsum("ijk,ij->ik", face[idx], has)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        aid = np.where(np.abs(n[:, :1]) < 0.8, [[1.0, 0.0, 0.0]], [[0.0, 1.0, 0.0]])
        u = np.cross(n, aid)
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        v = np.cross(n, u)
        x = np.einsum("ijk,ik->ij", d, u) / radius
        y = np.einsum("ijk,ik->ij", d, v) / radius
        h = np.einsum("ijk,ik->ij", d, n)
        w = (np.maximum(0.0, 1.0 - x * x - y * y) + 0.05) ** 2 * has
        a = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], axis=2)
        left = np.einsum("ijk,ij,ijl->ikl", a, w, a) + np.eye(6) * 1e-9
        right = np.einsum("ijk,ij,ij->ik", a, w, h)
        c = np.linalg.solve(left, right[:, :, None])[:, :, 0]
        slope = n - (c[:, 1:2] * u + c[:, 2:3] * v) / radius
        slope /= np.linalg.norm(slope, axis=1, keepdims=True)
        # Height along the surface's own normal; c is measured from the vertex.
        high[ids] = -c[:, 0] * np.einsum("ij,ij->i", slope, n)
        tilt[ids] = np.degrees(np.arccos(np.clip(
            np.einsum("ij,ij->i", slope, nor[ids]), -1.0, 1.0)))
    return high, tilt


def check(obj, *, materials=(), radius=0.08, limit=0.0004, tilt=0.6, angle=25.0,
          sample=20000, spots=10):
    """Measure one body object. Returns a report; `report["pass"]` is the verdict.

    `limit` is the largest allowed bump in metres. `tilt` is the largest allowed
    ripple in degrees, met by 95 % of the surface. Both are starting values for
    glossy paint: set them from a panel you accept by eye. Run once more with a
    radius near 0.16 on broad panels to catch long, shallow waves. Pass
    `materials=("VehiclePaint",)` when one object also holds trim or a cabin.
    `too_coarse` means the triangles are too big to tell a bump from the curve:
    rebuild that shell from the high-detail master, then check it again.
    """
    skin, mask, panel, step, dense = _split(obj, materials, angle, radius)
    pts = skin.pts
    if not dense:
        return {"object": obj.name, "pass": False, "too_coarse": True,
                "edge_mm": round(step * 1000, 1) if math.isfinite(step) else None,
                "needed_mm": round(radius * 1000 / 3, 1)}
    todo = np.flatnonzero(~mask)
    if len(todo) > sample:
        todo = np.sort(np.random.default_rng(0).choice(todo, sample, replace=False))
    dev, lean = _fit(pts, skin.nor, panel, todo, radius, step)
    done = todo[np.isfinite(dev[todo])]
    if not len(done):
        raise ValueError(f"{obj.name}: no panel is wide enough to judge at {radius} m")
    # Beside a line the vertex normal belongs half to the next panel.
    border = np.zeros(skin.count, bool)
    border[skin.edges[mask[skin.edges].any(axis=1)].ravel()] = True
    open_ = done[~border[done]]
    p95 = float(np.percentile(lean[open_], 95)) if len(open_) else 0.0
    found = []
    for i in done[np.argsort(-np.abs(dev[done]))]:
        if abs(dev[i]) <= limit or len(found) >= spots:
            break
        if all(math.dist(pts[i], f["at"]) > radius for f in found):
            found.append({"vertex": int(np.flatnonzero(skin.of == i)[0]),
                          "at": [round(float(c), 4) for c in pts[i]],
                          "mm": round(float(dev[i]) * 1000, 3),
                          "kind": "bump" if dev[i] > 0 else "dent"})
    return {
        "object": obj.name, "pass": not found and p95 <= tilt, "radius": radius,
        "measured": int(len(done)), "of": skin.count, "left_out": int(mask.sum()),
        "too_narrow": int(len(todo) - len(done)), "edge_mm": round(step * 1000, 1),
        "limit_mm": limit * 1000, "limit_deg": tilt,
        "p99_mm": round(float(np.percentile(np.abs(dev[done]), 99)) * 1000, 4),
        "ripple_deg": round(p95, 3), "worst": found,
    }


def _press(skin, mask, panel, start, normal, share, radius, step, rounds, most):
    """Move the vertices with a share toward the surface fitted at `radius`."""
    zone = np.flatnonzero((share > 0.0) & ~mask)
    base = skin.pts.copy()
    for _ in range(rounds if len(zone) else 0):
        dev, _ = _fit(skin.pts, skin.nor, panel, zone, radius, step)
        travel = np.sum((skin.pts - base) * normal, axis=1) - share * np.nan_to_num(dev)
        pts = base + normal * np.clip(travel, -most, most)[:, None]
        pts[mask] = start[mask]
        if not np.isfinite(pts).all():
            raise ValueError("repair failed, mesh left as it was")
        skin.pts = pts
        skin.aim()
    return np.linalg.norm(skin.pts - base, axis=1) >= most * 0.999


def _shade(obj, skin, mask, angle):
    """Replace stored normals, which still describe the bumpy shape."""
    mesh = obj.data
    if not mesh.has_custom_normals:
        return
    mesh.attributes.remove(mesh.attributes["custom_normal"])
    mesh.set_sharp_from_angle(angle=math.radians(angle))
    corner = np.empty(len(mesh.loops) * 3)
    mesh.corner_normals.foreach_get("vector", corner)
    corner = corner.reshape(-1, 3)
    local = np.einsum("ji,kj->ki", np.array(obj.matrix_world)[:3, :3], skin.nor)
    local /= np.maximum(np.linalg.norm(local, axis=1, keepdims=True), 1e-20)
    inside = ~mask[skin.corner]
    corner[inside] = local[skin.corner[inside]]
    mesh.normals_split_custom_set(corner)


def fair(obj, *, spots=(), materials=(), radius=0.08, tilt=0.6, rounds=3,
         most=0.004, angle=25.0):
    """Repair a COPY of a panel in place. Lines do not move.

    Fine ripple over `tilt` degrees is removed everywhere, by 1 mm at most, which
    keeps the designed shape. A bump is taken out only at the `spots` you name,
    as world positions: pass `[w["at"] for w in report["worst"]]` once you have
    looked at each one, because a tight designed curve also measures as a bump.
    `most` is the farthest a bump repair may travel, in metres. Hitting a limit
    means the panel is misshapen and should be rebuilt from the blueprint.
    Expect minutes on a mesh of a million vertices.
    """
    if obj.data.shape_keys:
        raise ValueError(f"{obj.name}: apply or remove shape keys first")
    skin, mask, panel, step, dense = _split(obj, materials, angle, radius)
    if not dense:
        raise ValueError(f"{obj.name}: {step * 1000:.0f} mm edges are too coarse to "
                         "repair. Rebuild the panel from the high-detail master")
    todo = np.flatnonzero(~mask)
    start, normal = skin.pts.copy(), skin.nor.copy()
    capped = np.zeros(skin.count, bool)

    def fade(gap):
        part = np.clip(2.0 - gap / radius, 0.0, 1.0)
        return part * part * (3.0 - 2.0 * part)

    if len(spots):
        gap = np.full(skin.count, np.inf)
        for spot in spots:
            gap = np.minimum(gap, np.linalg.norm(start - np.asarray(spot), axis=1))
        capped |= _press(skin, mask, panel, start, normal, fade(gap),
                         2 * radius, step, rounds, most)

    fine = max(radius / 2, 3 * step)
    _, lean = _fit(skin.pts, skin.nor, panel, todo, fine, step)
    border = np.zeros(skin.count, bool)
    border[skin.edges[mask[skin.edges].any(axis=1)].ravel()] = True
    bad = np.flatnonzero((np.nan_to_num(lean) > tilt) & ~border)
    if len(bad):
        cells = np.unique(np.round(start[bad] / (radius / 8)), axis=0) * (radius / 8)
        tree = KDTree(len(cells))
        for k, q in enumerate(cells):
            tree.insert(q, k)
        tree.balance()
        gap = np.full(skin.count, np.inf)
        gap[todo] = [tree.find(Vector(q))[2] for q in start[todo]]
        capped |= _press(skin, mask, panel, start, skin.nor.copy(), fade(gap),
                         fine, step, rounds, 0.001)
    move = skin.pts - start
    moved = np.linalg.norm(move, axis=1)
    if moved.max() > 1e-6:
        inverse = np.linalg.inv(np.array(obj.matrix_world))
        co = np.empty(len(skin.of) * 3)
        obj.data.vertices.foreach_get("co", co)
        shift = np.einsum("ij,kj->ki", inverse[:3, :3], move)[skin.of]
        obj.data.vertices.foreach_set("co", co + shift.ravel())
        obj.data.update()
        _shade(obj, skin, mask, angle)
    return {"object": obj.name, "moved": int((moved > 1e-6).sum()),
            "farthest_mm": round(float(moved.max()) * 1000, 3),
            "at_limit": int(capped.sum()),
            "line_moved_mm": float(moved[mask].max() * 1000) if mask.any() else 0.0}


def stripes(name="Surface stripes", *, count=14, shift=0.0):
    """Black and white bands seen in a mirror finish. Needs no lights.

    Even, flowing bands mean a clean panel. Pinched or wavy ones mark a bump.
    Render again with a different `shift` to slide the bands along the car.
    """
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    coord = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    wave = tree.nodes.new("ShaderNodeMath")
    wave.operation = "MULTIPLY_ADD"
    wave.inputs[1].default_value = count * math.pi
    wave.inputs[2].default_value = shift * 2 * math.pi
    sine = tree.nodes.new("ShaderNodeMath")
    sine.operation = "SINE"
    band = tree.nodes.new("ShaderNodeMath")
    band.operation = "GREATER_THAN"
    band.inputs[1].default_value = 0.0
    glow = tree.nodes.new("ShaderNodeEmission")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    link = tree.links.new
    link(coord.outputs["Reflection"], split.inputs[0])
    link(split.outputs[2], wave.inputs[0])
    link(wave.outputs[0], sine.inputs[0])
    link(sine.outputs[0], band.inputs[0])
    link(band.outputs[0], glow.inputs[0])
    link(glow.outputs[0], out.inputs[0])
    return mat
