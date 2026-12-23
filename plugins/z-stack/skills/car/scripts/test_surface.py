"""blender --background --factory-startup --python-exit-code 1 --python test_surface.py"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import surface

STEP = 0.01


def panel(name, bump=0.0, fold=0.0, scale=1.0):
    """A crowned 1.2 x 0.8 m panel with a body line at y = 0 and one bump."""
    xs, ys = np.arange(-0.6, 0.6001, STEP), np.arange(-0.4, 0.4001, STEP)
    verts = []
    for y in ys:
        for x in xs:
            z = -0.10 * x * x - 0.15 * y * y - fold * max(0.0, y)
            z += bump * math.exp(-((x - 0.2) ** 2 + (y + 0.2) ** 2) / (2 * 0.025 ** 2))
            verts.append((x / scale, y / scale, z / scale))
    w = len(xs)
    faces = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i)
             for j in range(len(ys) - 1) for i in range(w - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    obj.scale = (scale,) * 3
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def heights(obj):
    return np.array([(obj.matrix_world @ v.co)[:] for v in obj.data.vertices])


clean = panel("clean", fold=0.7)
report = surface.check(clean)
assert report["pass"], report
assert report["left_out"] > 121, "the body line was not found"

for sign, kind in ((1, "bump"), (-1, "dent")):
    bad = panel(kind, bump=sign * 0.0015, fold=0.7, scale=2.0)
    report = surface.check(bad)
    assert not report["pass"], report
    worst = report["worst"][0]
    assert worst["kind"] == kind, worst
    assert math.dist(worst["at"][:2], (0.2, -0.2)) < 0.02, worst

    before, line = heights(bad), surface.lines(bad)
    moved = surface.fair(bad, spots=[w["at"] for w in report["worst"]])
    after = heights(bad)
    ideal = heights(clean)
    assert surface.check(bad)["pass"], surface.check(bad)
    assert np.array_equal(before[line], after[line]) or moved["line_moved_mm"] == 0.0
    assert np.abs(after[line] - before[line]).max() < 1e-6, "a body line moved"
    left = np.abs(after - ideal)[:, 2].max()
    assert left < 0.0005, f"{left * 1000:.2f} mm of the {kind} is left"
    assert moved["at_limit"] == 0, moved

# A soft line is only safe once it is marked.
soft = panel("soft", fold=0.15)
assert surface.lines(soft).sum() < 500
group = soft.vertex_groups.new(name=surface.KEEP)
row = [v.index for v in soft.data.vertices if abs(v.co.y) < STEP / 2]
group.add(row, 1.0, "REPLACE")
before = heights(soft)
surface.fair(soft)
assert np.abs(heights(soft) - before)[row].max() < 1e-6
assert np.abs(heights(soft) - before).max() < 0.0002, "fairing changed a clean panel"

# Paint only: a bump on another material is neither reported nor moved.
mixed = panel("mixed", bump=0.0015)
for name in ("Paint red", "Leather"):
    mixed.data.materials.append(bpy.data.materials.new(name))
for face in mixed.data.polygons:
    face.material_index = int(face.center.y < 0)
before = heights(mixed)
assert surface.check(mixed, materials=("Paint",))["pass"]
assert not surface.check(mixed, materials=("Leather",))["pass"]
surface.fair(mixed, materials=("Paint",), spots=[(0.2, -0.2, 0.0)])
assert np.abs(heights(mixed) - before).max() < 1e-6

# Vertices split at a UV seam still belong to one panel and move together.
split = panel("split", bump=0.0015)
edit = bmesh.new()
edit.from_mesh(split.data)
bmesh.ops.split_edges(edit, edges=[e for e in edit.edges if e.is_manifold])
edit.to_mesh(split.data)
edit.free()
split.data.normals_split_custom_set([(0.0, 0.6, 0.8)] * len(split.data.loops))
report = surface.check(split)
assert not report["pass"]
surface.fair(split, spots=[w["at"] for w in report["worst"]])
stored = np.array([n.vector[:] for n in split.data.corner_normals])
assert stored[:, 2].min() > 0.9, "the old stored normals survived the repair"
assert surface.check(split)["pass"]
assert surface._Skin(split).count == 121 * 81, "the repair tore the panel apart"

# Fine ripple of 0.05 mm spoils paint though no single bump is tall.
rough = panel("rough")
noise = np.random.default_rng(1).normal(0.0, 0.00005, len(rough.data.vertices))
for v, n in zip(rough.data.vertices, noise):
    v.co.z += n
report = surface.check(rough, tilt=0.2)
assert not report["pass"] and not report["worst"], report
surface.fair(rough, tilt=0.2)
assert surface.check(rough, tilt=0.2)["pass"], surface.check(rough, tilt=0.2)

# A tight raised line may measure as a bump. It must keep its shape
# unless someone names it.
curve = panel("curve")
for v in curve.data.vertices:
    v.co.z += 0.006 * math.exp(-(v.co.y / 0.025) ** 2 / 2)  # a raised swage
before = heights(curve)
assert surface.check(curve)["worst"]
surface.fair(curve)
assert np.abs(heights(curve) - before).max() < 0.00101, "a designed line was flattened"

# Big triangles hide bumps, so a coarse shell must fail and never look clean.
assert surface.check(clean, radius=0.02)["too_coarse"]
try:
    surface.fair(clean, radius=0.02)
except ValueError:
    pass
else:
    raise AssertionError("a coarse panel was accepted for repair")

assert surface.stripes().node_tree.nodes
print("surface tests passed")
