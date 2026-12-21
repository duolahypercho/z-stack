"""Blender side of the weapons skill: bake, materials, clean, export, round-trip check, reflection directions, renders.

    blender -b mesh.blend  --python-exit-code 1 --python weapon_blender.py -- clean     --root rifle --save clean.blend
    blender -b clean.blend --python-exit-code 1 --python weapon_blender.py -- bake      --root rifle --maps maps --res 4096
    blender -b clean.blend --python-exit-code 1 --python weapon_blender.py -- materials --root rifle --textures textures --save model.blend
    blender -b model.blend --python-exit-code 1 --python weapon_blender.py -- export    --root rifle --out rifle.glb
    blender -b model.blend --python-exit-code 1 --python weapon_blender.py -- roundtrip --root rifle --glb rifle.glb --out check --frames 1 2 --pose pose.json
    blender -b model.blend --python-exit-code 1 --python weapon_blender.py -- reflect   --root rifle --frame 1 --out reflect.npz
    blender -b model.blend --python-exit-code 1 --python weapon_blender.py -- render    --out renders --shots side:1:3548x1774 rear:2:2560x1440

It can also be imported from other Blender scripts: `weapon_blender.clean(obj)`, `export_glb(root, path)`.
The weapon is `--root` and everything parented under it. Nothing is saved over the opened file.
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np


def tree(root):
    r = bpy.data.objects[root] if isinstance(root, str) else root
    return [r] + list(r.children_recursive)


def meshes(root):
    return [o for o in tree(root) if o.type == 'MESH']


def nodes_on(m):
    if bpy.app.version < (5, 0, 0):                     # always on since 5.0
        m.use_nodes = True


def use_gpu():
    """First GPU backend this machine has; CPU otherwise."""
    p = bpy.context.preferences.addons['cycles'].preferences
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        p.get_devices()
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            s.cycles.device = 'GPU'
            return kind
    s.cycles.device = 'CPU'
    return 'CPU'


# ------------------------------------------------------------------------------------------ surface
def bake_shader(mat, img, kind, bevel):
    nodes_on(mat)
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, tex = N('ShaderNodeOutputMaterial'), N('ShaderNodeTexImage')
    tex.image = img
    if kind == 'tan':                                   # rounds the hard edges in the normal map
        b, v = N('ShaderNodeBsdfDiffuse'), N('ShaderNodeBevel')
        v.samples, v.inputs['Radius'].default_value = 8, bevel
        L(v.outputs[0], b.inputs['Normal'])
        L(b.outputs[0], out.inputs[0])
    else:
        e = N('ShaderNodeEmission')
        L(e.outputs[0], out.inputs[0])
        if kind in ('pos', 'nrm'):                      # offset, because a bake cannot hold negative light
            g, v = N('ShaderNodeNewGeometry'), N('ShaderNodeVectorMath')
            v.operation, v.inputs[1].default_value = 'ADD', (10, 10, 10) if kind == 'pos' else (2, 2, 2)
            L(g.outputs['Position' if kind == 'pos' else 'Normal'], v.inputs[0])
            L(v.outputs[0], e.inputs[0])
        elif kind == 'region':
            a = N('ShaderNodeAttribute')
            a.attribute_name = 'region'
            L(a.outputs['Fac'], e.inputs['Strength'])
        else:
            a, q = N('ShaderNodeAmbientOcclusion'), N('ShaderNodeMath')
            a.samples, a.inside, a.only_local = 8, kind == 'cvx', kind == 'cvx'
            a.inputs['Distance'].default_value = {'ao': .012, 'aos': .0022, 'cvx': .0011}[kind]
            q.operation, q.inputs[1].default_value = 'ADD', 1       # keeps 'not baked' apart from 'fully occluded'
            L(a.outputs['AO'], q.inputs[0])
            L(q.outputs[0], e.inputs['Strength'])
    nt.nodes.active = tex
    tex.select = True


def bake(root, maps, res=4096, bevel=.00045):
    """Source maps for the painter, one .npy per kind and material: position, normal, region, rounded edges, occlusion, convexity."""
    use_gpu()
    s = bpy.context.scene
    obs = meshes(root)
    mats = sorted({m for o in obs for m in o.data.materials}, key=lambda m: m.name)
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(o in obs)
    vl.objects.active = obs[0]
    s.render.bake.margin, s.render.bake.use_clear, s.render.bake.use_selected_to_active = 0, True, False
    s.render.bake.normal_space = 'TANGENT'
    s.cycles.use_denoising = False
    os.makedirs(maps, exist_ok=True)
    for kind in ('pos', 'nrm', 'region', 'tan', 'ao', 'aos', 'cvx'):
        exact = kind in ('pos', 'nrm', 'region')
        r = res if exact else res // 2                  # the soft maps are upsampled by the painter
        s.cycles.samples = 1 if exact else 8
        imgs = {}
        for m in mats:
            imgs[m] = bpy.data.images.new('bake', r, r, float_buffer=True, alpha=False, is_data=True)
            imgs[m].generated_color = (0, 0, 0, 1)
            bake_shader(m, imgs[m], kind, bevel)
        bpy.ops.object.bake(type='NORMAL' if kind == 'tan' else 'EMIT')
        for m, im in imgs.items():
            a = np.empty(r * r * 4, np.float32)
            im.pixels.foreach_get(a)
            a = a.reshape(r, r, 4)
            np.save('%s/%s_%s.npy' % (maps, kind, m.name), a[..., :3] if kind in ('pos', 'nrm', 'tan') else a[..., 0])
            bpy.data.images.remove(im)
        print('baked', kind, r)


def materials(root, textures):
    """Principled metal-rough materials from <material>_basecolor/_normal/_orm.png, packed, with glTF occlusion."""
    for m in {m for o in meshes(root) for m in o.data.materials}:
        nodes_on(m)
        nt = m.node_tree
        nt.nodes.clear()
        N, L = nt.nodes.new, nt.links.new
        out, b = N('ShaderNodeOutputMaterial'), N('ShaderNodeBsdfPrincipled')
        out.location, b.location = (600, 0), (250, 0)
        L(b.outputs[0], out.inputs[0])
        t = {}
        for kind, y in (('basecolor', 300), ('orm', 0), ('normal', -300)):
            im = bpy.data.images.load(os.path.abspath('%s/%s_%s.png' % (textures, m.name, kind)))
            im.name = '%s_%s' % (m.name, kind)
            im.colorspace_settings.name = 'sRGB' if kind == 'basecolor' else 'Non-Color'
            im.pack()
            t[kind] = N('ShaderNodeTexImage')
            t[kind].image, t[kind].location = im, (-500, y)
        s, n = N('ShaderNodeSeparateColor'), N('ShaderNodeNormalMap')
        s.location, n.location = (-150, 0), (-150, -300)
        L(t['basecolor'].outputs[0], b.inputs['Base Color'])
        L(t['orm'].outputs[0], s.inputs[0])
        L(s.outputs[1], b.inputs['Roughness'])
        L(s.outputs[2], b.inputs['Metallic'])
        L(t['normal'].outputs[0], n.inputs['Color'])
        L(n.outputs[0], b.inputs['Normal'])
        # the exporter's own group: a hand-made one crashes the importer
        g = bpy.data.node_groups.get('glTF Material Output')
        if g is None:
            from io_scene_gltf2.blender.com.material_helpers import create_settings_group
            g = create_settings_group('glTF Material Output')
        o = N('ShaderNodeGroup')
        o.node_tree, o.location = g, (250, -400)
        L(s.outputs[0], o.inputs['Occlusion'])
        m.use_backface_culling = False                  # single-sided metal opens holes at slots and thin covers


# ------------------------------------------------------------------------------------------ mesh health
def bad_faces(me):
    """Polygons holding a triangle that faces against its shading normals, and polygons with a zero-area triangle."""
    me.calc_loop_triangles()
    flip, flat = set(), set()
    for t in me.loop_triangles:
        p = [me.vertices[v].co for v in t.vertices]
        n = (p[1] - p[0]).cross(p[2] - p[0])
        if n.length < 1e-12:
            flat.add(t.polygon_index)
        elif sum(n.dot(me.corner_normals[i].vector) for i in t.loops) < 0:
            flip.add(t.polygon_index)
    return flip, flat - flip


def clean(o, short=.0004, rounds=8):
    """Weld bevel slivers that folded over in tight corners and drop zero-area faces, keeping all other corner normals.

    `short` (metres) is the longest edge it may collapse. Returns how many bad polygons are left."""
    me = o.data
    for r in range(rounds + 1):
        flip, flat = bad_faces(me)
        print('%s: %d flipped, %d flat polygons, %d triangles' % (o.name, len(flip), len(flat), len(me.loop_triangles)))
        if r == rounds or not (flip or flat):
            break
        want = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get('vector', want)
        me.attributes.new('want', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', want)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        gone = [bm.faces[i] for i in sorted(flat) if bm.faces[i].calc_area() < 1e-9]
        target, used = {}, set()
        for i in sorted(flip | flat):
            f = bm.faces[i]
            if f in gone:
                continue
            e = min(f.edges, key=lambda q: q.calc_length())
            a, b = e.verts
            if e.calc_length() > short:
                print('  left alone: polygon %d, shortest edge %.2f mm' % (i, e.calc_length() * 1000))
            elif a not in used and b not in used:
                used.update((a, b))
                a.co = (a.co + b.co) / 2
                target[b] = a
        if gone:
            bmesh.ops.delete(bm, geom=gone, context='FACES_ONLY')
        if target:
            bmesh.ops.weld_verts(bm, targetmap=target)
        bm.to_mesh(me)
        bm.free()
        at = me.attributes['want']
        want = np.empty(len(me.loops) * 3, np.float32)
        at.data.foreach_get('vector', want)
        me.attributes.remove(at)
        want = want.reshape(-1, 3)
        want /= np.maximum(np.linalg.norm(want, axis=1, keepdims=True), 1e-9)
        me.normals_split_custom_set(want.tolist())
        if not (gone or target):
            break
    return len(flip) + len(flat)


def triangulated(me):
    """Triangle copy with the original corner normals written back.

    The Triangulate modifier re-reads custom normals in each corner's new fan and bends them, which shows as dark
    wedges on polished flats. This writes the normals back and marks an edge sharp wherever corners disagree."""
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    loops, poly = np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
    me.loop_triangles.foreach_get('loops', loops)
    me.loop_triangles.foreach_get('polygon_index', poly)
    vi, cn = np.empty(len(me.loops), np.int32), np.empty(len(me.loops) * 3, np.float32)
    me.loops.foreach_get('vertex_index', vi)
    me.corner_normals.foreach_get('vector', cn)
    co, mat = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.polygons), np.int32)
    me.vertices.foreach_get('co', co)
    me.polygons.foreach_get('material_index', mat)
    t = bpy.data.meshes.new(me.name + '_tri')
    t.from_pydata(co.reshape(-1, 3).tolist(), [], vi[loops].reshape(-1, 3).tolist())
    if len(t.polygons) != nt:
        raise RuntimeError('%s: duplicate triangles; run clean first' % me.name)
    for m in me.materials:
        t.materials.append(m)
    t.polygons.foreach_set('material_index', mat[poly])
    t.polygons.foreach_set('use_smooth', np.ones(nt, bool))
    for layer in me.uv_layers:
        uv = np.empty(len(me.loops) * 2, np.float32)
        layer.uv.foreach_get('vector', uv)
        t.uv_layers.new(name=layer.name).uv.foreach_set('vector', uv.reshape(-1, 2)[loops].ravel())
    want = cn.reshape(-1, 3)[loops]
    key = {}
    for f in range(nt):
        for k in range(3):
            i, j = f * 3 + k, f * 3 + (k + 1) % 3
            p, q = vi[loops[i]], vi[loops[j]]
            key.setdefault((min(p, q), max(p, q)), []).append((want[i], want[j]) if p < q else (want[j], want[i]))
    sharp = np.zeros(len(t.edges), bool)
    for e in t.edges:
        k = key[tuple(sorted(e.vertices))]
        sharp[e.index] = len(k) != 2 or min(float(k[0][0] @ k[1][0]), float(k[0][1] @ k[1][1])) < .9999
    t.edges.foreach_set('use_edge_sharp', sharp)
    t.normals_split_custom_set(want.tolist())
    got = np.empty(nt * 9, np.float32)
    t.corner_normals.foreach_get('vector', got)
    err = np.degrees(np.arccos(np.clip((got.reshape(-1, 3) * want).sum(1), -1, 1)))
    print('%s: %d triangles, corner normals off by at most %.2f degrees' % (me.name, nt, err.max()))
    return t


def mend_tangents(path):
    """Fill in tangents the exporter left at zero: it weights by corner angle, which rounds to nothing at the tip of a
    very long thin triangle. A zero tangent turns into black or flickering pixels in some engines."""
    b = bytearray(open(path, 'rb').read())
    n = int.from_bytes(b[12:16], 'little')
    g = json.loads(b[20:20 + n])

    def view(i):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        kind = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']]
        w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(b, kind, a['count'] * w, 28 + n + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    fixed = 0
    for p in (p for m in g['meshes'] for p in m['primitives']):
        at = p['attributes']
        T, N, P, U = (view(at[k]) for k in ('TANGENT', 'NORMAL', 'POSITION', 'TEXCOORD_0'))
        tri = view(p['indices']).reshape(-1, 3)
        for i in np.flatnonzero(np.linalg.norm(T[:, :3], axis=1) < .9):
            f = tri[(tri == i).any(1)][0]
            e, d = P[f[1:]] - P[f[0]], U[f[1:]] - U[f[0]]
            v = e[0] * d[1, 1] - e[1] * d[0, 1]
            v = v * np.sign(d[0, 0] * d[1, 1] - d[1, 0] * d[0, 1])
            v = v - N[i] * (v @ N[i])
            if np.linalg.norm(v) < 1e-12:               # no usable UV direction: any vector across the normal
                v = np.cross(N[i], np.eye(3)[np.abs(N[i]).argmin()])
            T[i, :3] = v / np.linalg.norm(v)
            fixed += 1
    if fixed:
        open(path, 'wb').write(b)
        print('mended %d zero tangents at the tips of thin triangles' % fixed)


def export_glb(root, path):
    """GLB of the root and its children: embedded textures, tangents, Y up, original normals."""
    objs = tree(root)
    ms = [o for o in objs if o.type == 'MESH']
    for o in ms:
        if o.modifiers:
            raise RuntimeError('%s still has modifiers; apply them first' % o.name)
    keep = {o: o.data for o in ms}
    names = {o: o.data.name for o in ms}
    vl = bpy.context.view_layer
    try:
        for o in ms:
            o.data = triangulated(keep[o])
            keep[o].name, o.data.name = names[o] + '_src', names[o]
        vl.update()
        for q in vl.objects:
            q.select_set(q in objs)
        vl.objects.active = objs[0]
        bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), export_format='GLB', use_selection=True, export_apply=False,
                                  export_yup=True, export_normals=True, export_tangents=True, export_texcoords=True,
                                  export_materials='EXPORT', export_image_format='AUTO', export_animations=False,
                                  export_cameras=False, export_lights=False, export_extras=False, export_attributes=False)
        mend_tangents(os.path.abspath(path))
    finally:
        for o in ms:
            t = o.data
            if t is not keep[o]:
                o.data = keep[o]
                bpy.data.meshes.remove(t)
                keep[o].name = names[o]


# ------------------------------------------------------------------------------------------ pictures
def render(path, w, h, spp, border=None, denoise=True):
    s = bpy.context.scene
    use_gpu()
    s.cycles.samples = spp
    s.cycles.use_denoising = denoise
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.use_border = s.render.use_crop_to_border = bool(border)
    if border:
        s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = border
    im = s.render.image_settings
    im.file_format, im.color_mode, im.color_depth = 'PNG', 'RGB', '8'
    s.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)


def pixels(path):
    im = bpy.data.images.load(os.path.abspath(path))
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    w, h = im.size
    bpy.data.images.remove(im)
    return a.reshape(h, w, -1)[::-1, :, :3] * 255


def roundtrip(root, glb, out, frames=(1,), size=(1600, 900), spp=96, pose=None, limit=.5):
    """Import the GLB beside the model, render both the same way, compare, then pose the GLB's moving parts."""
    s = bpy.context.scene
    os.makedirs(out, exist_ok=True)
    mine = {o.name: o for o in meshes(root)}
    for f in frames:
        s.frame_set(f)
        render('%s/frame%d_model.png' % (out, f), *size, spp)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
    new = {o.name.rsplit('.', 1)[0] if o.name.rsplit('.', 1)[-1].isdigit() else o.name: o for o in bpy.data.objects if o not in before}
    missing = [n for n in mine if n not in new]
    for n, o in new.items():
        for c in (mine[n].users_collection if n in mine else ()):      # same light linking as the original
            if o.name not in c.objects:
                c.objects.link(o)
    for o in mine.values():
        o.animation_data_clear()                                    # a keyed hide_render would bring the model back
        o.hide_render = True
    ok = not missing
    if missing:
        print('FAIL missing from the GLB:', missing)
    for f in frames:
        s.frame_set(f)
        render('%s/frame%d_glb.png' % (out, f), *size, spp)
        d = np.abs(pixels('%s/frame%d_model.png' % (out, f)) - pixels('%s/frame%d_glb.png' % (out, f)))
        good = d.mean() <= limit
        ok &= bool(good)
        print('%s frame %d: mean difference %.3f of 255, pixels over 12: %.4f%%' % ('PASS' if good else 'FAIL', f, d.mean(), 100 * (d.max(-1) > 12).mean()))
    if pose:
        for n, p in pose.items():
            if n.startswith('_'):
                continue
            o = new[n]
            o.rotation_mode = 'XYZ'
            for i in range(3):
                o.rotation_euler[i] += math.radians(p.get('rotate', (0, 0, 0))[i])
                o.location[i] += p.get('move', (0, 0, 0))[i]
        s.frame_set(pose.get('_frame', frames[-1]))
        render('%s/posed.png' % out, *size, spp)
        print('posed parts:', ', '.join(n for n in pose if not n.startswith('_')), '-> look at posed.png')
    return ok


def reflect(root, frame, out, size=(1774, 887)):
    """Per pixel, where the surface mirrors: a unit vector in camera space (x right, y up, z towards the viewer)."""
    s = bpy.context.scene
    s.frame_set(frame)
    cam = s.camera
    mats = {m for o in meshes(root) for m in o.data.materials}
    for m in mats:
        nt = m.node_tree
        nm = next((q for q in nt.nodes if q.type == 'NORMAL_MAP'), None) or nt.nodes.new('ShaderNodeNewGeometry')
        a, e = nt.nodes.new('ShaderNodeVectorMath'), nt.nodes.new('ShaderNodeEmission')
        a.operation = 'MULTIPLY_ADD'
        a.inputs[1].default_value = a.inputs[2].default_value = (.5, .5, .5)
        nt.links.new(nm.outputs['Normal'], a.inputs[0])
        nt.links.new(a.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], next(q for q in nt.nodes if q.type == 'OUTPUT_MATERIAL').inputs[0])
    for o in bpy.data.objects:                                  # weapon only
        if o.type == 'MESH' and o not in meshes(root):
            o.animation_data_clear()
            o.hide_render = True
    s.render.film_transparent = True
    w, h = size
    tmp = os.path.abspath(out) + '.tmp'
    render(tmp + '.png', w, h, 16, denoise=False)
    im = s.render.image_settings
    im.file_format, im.color_mode, im.color_depth = 'OPEN_EXR', 'RGBA', '32'
    bpy.data.images['Render Result'].save_render(tmp + '.exr', scene=s)
    q = bpy.data.images.load(tmp + '.exr')
    a = np.empty(len(q.pixels), np.float32)
    q.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1]
    bpy.data.images.remove(q)
    for p in (tmp + '.png', tmp + '.exr'):
        os.remove(p)
    n = a[..., :3] * 2 - 1
    ln = np.linalg.norm(n, axis=-1)
    ok = (a[..., 3] > .99) & (np.abs(ln - 1) < .1)
    R = np.array(cam.matrix_world.to_3x3().normalized())
    n = (n / np.maximum(ln, 1e-6)[..., None]) @ R               # world to camera space
    c = [np.array(v) for v in cam.data.view_frame(scene=s)]     # top right, bottom right, bottom left, top left
    fx, fy = (np.arange(w) + .5) / w, (np.arange(h) + .5) / h
    p = c[3] + (c[0] - c[3]) * fx[None, :, None] + (c[2] - c[3]) * fy[:, None, None]
    d = p / np.linalg.norm(p, axis=-1, keepdims=True) if cam.data.type != 'ORTHO' else np.broadcast_to([0, 0, -1.], p.shape)
    r = d - 2 * (d * n).sum(-1, keepdims=True) * n
    np.savez_compressed(out, mirror=r.astype(np.float16), ok=ok)
    print('wrote', out, 'weapon pixels', int(ok.sum()))


def main(argv):
    ap = argparse.ArgumentParser(prog='weapon_blender.py')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('bake'); p.add_argument('--root', required=True); p.add_argument('--maps', required=True)
    p.add_argument('--res', type=int, default=4096); p.add_argument('--bevel-mm', type=float, default=.45)
    p = sub.add_parser('materials'); p.add_argument('--root', required=True); p.add_argument('--textures', required=True); p.add_argument('--save', required=True)
    p = sub.add_parser('clean'); p.add_argument('--root', required=True); p.add_argument('--save', required=True); p.add_argument('--short-mm', type=float, default=.4)
    p = sub.add_parser('export'); p.add_argument('--root', required=True); p.add_argument('--out', required=True)
    p = sub.add_parser('roundtrip'); p.add_argument('--root', required=True); p.add_argument('--glb', required=True); p.add_argument('--out', required=True)
    p.add_argument('--frames', type=int, nargs='+', default=[1]); p.add_argument('--pose'); p.add_argument('--size', default='1600x900')
    p.add_argument('--samples', type=int, default=96); p.add_argument('--limit', type=float, default=.5)
    p = sub.add_parser('reflect'); p.add_argument('--root', required=True); p.add_argument('--frame', type=int, default=1); p.add_argument('--out', required=True); p.add_argument('--size', default='1774x887')
    p = sub.add_parser('render'); p.add_argument('--out', required=True); p.add_argument('--samples', type=int, default=256)
    p.add_argument('--shots', nargs='+', required=True, help='name:frame:WIDTHxHEIGHT')
    a = ap.parse_args(argv)
    wh = lambda t: tuple(int(v) for v in t.split('x'))
    if a.cmd == 'bake':
        bake(a.root, a.maps, a.res, a.bevel_mm / 1000)
        return True
    if a.cmd == 'materials':
        materials(a.root, a.textures)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True, copy=True)
        return True
    if a.cmd == 'clean':
        left = sum(clean(o, a.short_mm / 1000) for o in meshes(a.root))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True, copy=True)
        print('PASS mesh clean' if not left else 'FAIL %d bad polygons left' % left)
        return not left
    if a.cmd == 'export':
        export_glb(a.root, a.out)
        return True
    if a.cmd == 'roundtrip':
        return roundtrip(a.root, a.glb, a.out, a.frames, wh(a.size), a.samples, json.load(open(a.pose)) if a.pose else None, a.limit)
    if a.cmd == 'reflect':
        reflect(a.root, a.frame, a.out, wh(a.size))
        return True
    os.makedirs(a.out, exist_ok=True)
    loose = [i.name for i in bpy.data.images if i.source == 'FILE' and i.users and not i.packed_file]
    if loose:
        print('NOTE textures not packed in the .blend:', loose)
    for t in a.shots:
        name, f, size = t.split(':')
        bpy.context.scene.frame_set(int(f))
        render('%s/%s.png' % (a.out, name), *wh(size), a.samples)
        print('rendered', name, 'from', bpy.context.scene.camera.name)
    return True


if __name__ == '__main__':
    if not main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['--help']):
        raise SystemExit(1)
