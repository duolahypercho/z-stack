"""Read evaluated Blender geometry. Create a new Snapshot after every pose change."""
from functools import cached_property
from math import isfinite

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


class Surface:
    def __init__(self, obj):
        self.obj = obj
        mesh = obj.data
        if not mesh.polygons:
            raise ValueError(f"No faces on {obj.name}")
        xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", xyz)
        matrix = np.asarray(obj.matrix_world)
        self.points = xyz.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        if not np.isfinite(self.points).all():
            raise ValueError(f"Non-finite coordinates on {obj.name}")

    @cached_property
    def tree(self):
        # Framing a complete car needs only vertices, even for dense trim.
        faces = [p.vertices[:] for p in self.obj.data.polygons]
        return BVHTree.FromPolygons(self.points.tolist(), faces)


def _names(items):
    names = tuple(items) if not isinstance(items, str) else (items,)
    if not names:
        raise ValueError("Select at least one mesh")
    return names


class Snapshot:
    """World coordinates in Blender units. Use explicit mesh names in the active layer."""

    def __init__(self):
        bpy.context.view_layer.update()
        self.graph = bpy.context.evaluated_depsgraph_get()
        self.cache = {}

    def _surface(self, name):
        if name in self.cache:
            return self.cache[name]
        obj = bpy.context.view_layer.objects[name].evaluated_get(self.graph)
        if obj.type != "MESH":
            raise TypeError(f"{name} must be a mesh")
        self.cache[name] = Surface(obj)
        return self.cache[name]

    def bounds(self, meshes):
        surfaces = [self._surface(n) for n in _names(meshes)]
        lo = np.min([s.points.min(axis=0) for s in surfaces], axis=0)
        hi = np.max([s.points.max(axis=0) for s in surfaces], axis=0)
        return dict(min=lo.tolist(), max=hi.tolist(), size=(hi - lo).tolist())

    def depth(self, meshes, origin, outward, reach):
        """Outer skin distance from origin along a ray. Start beyond all skins."""
        axis = Vector(outward)
        if not axis.length or not isfinite(axis.length) or not 0 < reach < float("inf"):
            raise ValueError("Use a finite nonzero direction and positive ray length")
        axis.normalize()
        start = Vector(origin) + axis * reach
        hits = []
        for name in _names(meshes):
            point, _, _, distance = self._surface(name).tree.ray_cast(start, -axis, reach)
            if point is not None:
                hits.append(reach - distance)
        return max(hits, default=None)

    def contacts(self, pairs):
        """Return every tested pair and its count of overlapping face pairs."""
        rows = []
        for a, b in pairs:
            if a == b:
                raise ValueError(f"Self-pair {a}")
            hits = self._surface(a).tree.overlap(self._surface(b).tree)
            rows.append(dict(meshes=[a, b], overlaps=len(hits)))
        if not rows:
            raise ValueError("No contact pairs supplied")
        return rows

    def framing(self, meshes, camera):
        """Signed full-frame margins as fractions. Negative values indicate clipping."""
        scene = bpy.context.scene
        cam = bpy.context.view_layer.objects[camera].evaluated_get(self.graph)
        if cam.type != "CAMERA" or cam.data.type not in {"PERSP", "ORTHO"}:
            raise ValueError("Use a perspective or orthographic camera")
        r = scene.render
        if r.use_border:
            raise ValueError("Render border enabled. Check the full frame first.")
        view = np.asarray(cam.matrix_world.normalized().inverted())
        proj = np.asarray(cam.calc_matrix_camera(
            self.graph, x=r.resolution_x, y=r.resolution_y,
            scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y))
        clip = proj @ view
        margins = np.full(4, np.inf)
        clipped = 0
        for name in _names(meshes):
            p = self._surface(name).points
            q = p @ clip[:, :3].T + clip[:, 3]
            inside = (q[:, 3] > 0) & (np.abs(q[:, 2]) <= q[:, 3])
            clipped += int((~inside).sum())
            if inside.any():
                xy = .5 + .5 * q[inside, :2] / q[inside, 3:4]
                margins = np.minimum(margins, [*xy.min(axis=0), *(1 - xy.max(axis=0))])
        if not np.isfinite(margins).all():
            raise ValueError("No selected vertices inside camera depth range")
        return dict(left=float(margins[0]), bottom=float(margins[1]),
                    right=float(margins[2]), top=float(margins[3]), depth_clipped=clipped)
