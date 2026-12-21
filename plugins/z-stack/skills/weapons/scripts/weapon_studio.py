"""Charcoal studio for polished weapons, sized to the weapon and switched per frame.

    blender -b model.blend --python-exit-code 1 --python weapon_studio.py -- --root rifle --save studio.blend

Frame 1 side, 2 rear three-quarter, 3 first person, 4 opposite side. The weapon must stand on the modelling axes:
barrel or blade on +Y, up +Z, origin at the trigger or grip, the picture side towards -X (--side -1: towards +X).
Everything it adds sits in the collection `studio`; run it again to rebuild. Lights shine on the weapon only,
so the backdrop keeps its own level in every view. Tune by importing: card(), sweep(), fit().
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_blender as wb  # noqa: E402

WARM = (1.0, .89, .76, 1)
VIEWS = ('side', 'rear', 'fps', 'right')
# direction from the weapon to the camera, sweep yaw. Distance and lens follow from the weapon's size
CAMS = {'side': ((-1, 0, 0), 0), 'rear': ((-.83, -.83, .27), 46), 'fps': (None, 88), 'right': ((1.01, .79, .27), -143)}


class Studio:
    def __init__(self, root, side=1):
        self.root, self.side = root, side
        self.parts = wb.meshes(root)
        p = np.array([o.matrix_world @ v.co for o in self.parts for v in o.data.vertices])
        self.lo, self.hi = Vector(p.min(0)), Vector(p.max(0))
        self.c = (self.lo + self.hi) / 2
        self.k = max((self.hi.y - self.lo.y) / .88, (self.hi.z - self.lo.z) / .30)     # 1 on a full-size rifle
        self.points = [Vector(q) for q in p]
        self.touch = Vector(p[p[:, 2].argmin()])            # where it meets the floor
        old = bpy.data.collections.get('studio')
        if old:
            for o in list(old.objects):
                bpy.data.objects.remove(o)
            bpy.data.collections.remove(old)
        self.col = bpy.data.collections.new('studio')
        bpy.context.scene.collection.children.link(self.col)
        self.only = self.receivers('studio_lit', self.parts)

    def receivers(self, name, objs):
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        for o in objs:
            if o.name not in c.objects:
                c.objects.link(o)
        return c

    def at(self, x, y, z):
        """Offset from the weapon's centre in rifle-sized metres; -x is the picture side."""
        return self.c + Vector((x * self.side, y, z)) * self.k

    def card(self, name, loc, tgt, sx, sy, value, soft=(.35, .6), only=None):
        """Emissive card with soft edges: a gradient polished metal can mirror. `only` limits it to some objects."""
        sx, sy = sx * self.k, sy * self.k
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [(0, 1, 2, 3)])
        o = bpy.data.objects.new(name, me)
        self.col.objects.link(o)
        o.location = self.at(*loc)
        o.rotation_euler = (self.at(*tgt) - o.location).to_track_quat('Z', 'Y').to_euler()
        m = bpy.data.materials.new('studio_' + name)
        wb.nodes_on(m)
        nt = m.node_tree
        nt.nodes.clear()
        N, L = nt.nodes.new, nt.links.new
        tc, xy, e = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeEmission')
        L(tc.outputs['Object'], xy.inputs[0])
        last = value
        for axis, half, s in ((0, sx / 2, soft[0]), (1, sy / 2, soft[1])):
            a, r, x = N('ShaderNodeMath'), N('ShaderNodeMapRange'), N('ShaderNodeMath')
            a.operation, r.interpolation_type, x.operation = 'ABSOLUTE', 'SMOOTHSTEP', 'MULTIPLY'
            r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = half, half * (1 - s)
            r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 0, 1
            L(xy.outputs[axis], a.inputs[0])
            L(a.outputs[0], r.inputs['Value'])
            L(r.outputs[0], x.inputs[0])
            if axis:
                L(last, x.inputs[1])
            else:
                x.inputs[1].default_value = last
            last = x.outputs[0]
        L(last, e.inputs['Strength'])
        e.inputs['Color'].default_value = WARM
        # from behind it is not there, so it never cuts the weapon out of the floor's reflection
        g, tr, mx, out = N('ShaderNodeNewGeometry'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader'), N('ShaderNodeOutputMaterial')
        for a, b in ((g.outputs['Backfacing'], mx.inputs[0]), (e.outputs[0], mx.inputs[1]), (tr.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])):
            L(a, b)
        me.materials.append(m)
        o.visible_camera = o.visible_shadow = False
        o.light_linking.receiver_collection = self.receivers('studio_' + name, only) if only else self.only
        return o

    def lights(self, k=1.0):
        """One dim panel for the flats, strips for edges and barrels, a bank overhead. Returns the views each belongs to."""
        card, on = self.card, {}
        on[card('panel', (-.62, 0, .24), (0, 0, .06), 1.7, .72, 1.0 * k, (.5, .95))] = ('side', 'rear')
        on[card('panel_low', (-.60, 0, -.42), (0, 0, 0), 1.5, .16, 1.3 * k, (.4, .8))] = ('side', 'rear')
        on[card('strip_front', (-.42, .74, .05), (0, .1, 0), .28, .62, 4.5 * k, (.5, .5))] = ('side', 'rear')
        on[card('key_top', (-.30, 0, 1.25), (0, 0, .05), 2.8, 1.5, 1.25 * k, (.25, .95))] = VIEWS
        on[card('key_core', (-.42, 0, 1.18), (0, 0, .05), 2.6, .26, 18 * k, (.25, .8))] = VIEWS
        on[card('front_low', (-1.0, .1, -.62), (0, 0, 0), 2.4, .22, 3.2 * k, (.4, .8))] = VIEWS
        on[card('end_muzzle', (-.80, 1.30, .22), (0, .1, -.05), .75, 1.3, 8 * k, (.8, .6))] = ('side', 'rear', 'right')
        on[card('end_butt', (-.8, -1.7, .35), (0, -.3, 0), .7, 1.1, 2.4 * k, (.5, .5))] = VIEWS
        on[card('rim_back', (.95, .1, .85), (0, 0, 0), 2.4, .35, 5 * k, (.3, .5))] = VIEWS
        on[card('fps_ahead', (.45, 1.45, .66), (0, 0, 0), 2.3, 1.0, .95 * k, (.3, .85))] = ('fps',)
        on[card('fps_left', (-1.1, 1.0, .10), (0, .1, 0), 1.3, .8, 1.3 * k, (.4, .6))] = ('fps',)
        on[card('right_soft', (.80, -.62, .16), (0, 0, 0), 2.0, 1.0, .42 * k, (.7, .8))] = ('right',)
        on[card('right_strip', (.9, 1.15, .25), (0, 0, 0), .3, 1.2, 6 * k, (.6, .5))] = ('right',)
        w = bpy.context.scene.world or bpy.data.worlds.new('World')
        bpy.context.scene.world = w
        wb.nodes_on(w)
        bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.055, .052, .055, 1), .25
        return on

    def camera(self, view):
        cam = bpy.data.objects.new('cam_' + view, bpy.data.cameras.new('cam_' + view))
        self.col.objects.link(cam)
        cam.data.clip_start = .005
        if view == 'fps':                               # eye level in real metres: at the butt of a rifle, an arm behind a pistol
            long = self.hi.y - self.lo.y
            cam.location = (-self.side * (.09 + .106 * long), self.lo.y - max(.014, .38 - .6 * long), self.hi.z + .093)
            d = Vector((self.side * .125, .753, -.159))
            cam.rotation_euler, cam.data.lens = d.to_track_quat('-Z', 'Y').to_euler(), 37
            return cam
        d = Vector(CAMS[view][0]).normalized()
        d.x *= self.side
        aim, far = self.c.copy(), (4.67 if view == 'side' else 1.2) * self.k
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        turn = cam.rotation_euler.to_matrix()
        for _ in range(4):                              # centre the outline, then let it fill the frame
            q = np.array([turn.transposed() @ (v - aim - d * far) for v in self.points])
            q = q[:, :2] / -q[:, 2:]
            mid = (q.min(0) + q.max(0)) / 2
            aim += turn @ Vector((mid[0], mid[1], 0)) * far
        half = np.ptp(q, axis=0) / 2
        cam.data.lens = 36 * .5 * .93 / max(half[0], half[1] * 1.9 * 1.12)
        cam.location = aim + d * far
        return cam

    def sweep(self, view, glow=None, floor=.02):
        """Seamless backdrop. Its level is painted in (`glow` per vertex), a weak glossy layer near the weapon adds the reflection."""
        k, z = self.k, self.lo.z - (1.1 * self.k if view == 'fps' else 0)
        prof = [(x, 0) for x in (-9, -7, -5.4, -4.3)] + [(-3.4 + 4.3 * i / 70, 0) for i in range(71)]
        prof += [(.9 + 1.1 * math.sin(math.pi / 2 * i / 40), 1.1 * (1 - math.cos(math.pi / 2 * i / 40))) for i in range(1, 41)]
        prof += [(2.0, 1.1 + 2.6 * i / 20) for i in range(1, 21)]
        n = 97
        co = [(x * k, (-6 + 12 * j / 96) * k, h * k) for x, h in prof for j in range(n)]
        me = bpy.data.meshes.new('sweep_' + view)
        me.from_pydata(co, [], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n - 1)])
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        yaw = CAMS[view][1] * self.side + (180 if self.side < 0 else 0)
        me.transform(Matrix.Translation((0, self.c.y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'))
        glow = np.full((len(co), 3), .02) if glow is None else glow
        me.attributes.new('glow', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([glow, np.ones((len(co), 1))], 1).astype(np.float32).ravel())
        o = bpy.data.objects.new('sweep_' + view, me)
        self.col.objects.link(o)
        m = bpy.data.materials.new('studio_sweep_' + view)
        wb.nodes_on(m)
        nt = m.node_tree
        nt.nodes.clear()
        N, L = nt.nodes.new, nt.links.new
        a, b, g, mx, out, geo = (N('ShaderNode' + q) for q in ('Attribute', 'Emission', 'BsdfGlossy', 'MixShader', 'OutputMaterial', 'NewGeometry'))
        a.attribute_name, g.inputs['Roughness'].default_value = 'glow', .34

        def near(radius, inner, at0, at1):
            """at0 inside `inner`, at1 beyond `radius`, round the point where the weapon meets the floor."""
            d, r = N('ShaderNodeVectorMath'), N('ShaderNodeMapRange')
            d.operation, d.inputs[1].default_value, r.interpolation_type = 'DISTANCE', self.touch, 'SMOOTHSTEP'
            for i, v in (('From Min', inner * k), ('From Max', radius * k), ('To Min', at0), ('To Max', at1)):
                r.inputs[i].default_value = v
            L(geo.outputs['Position'], d.inputs[0])
            L(d.outputs['Value'], r.inputs['Value'])
            return r.outputs[0]
        L(a.outputs['Color'], b.inputs['Color'])
        L(near(.08, 0, .25 if view != 'fps' else 1, 1), b.inputs['Strength'])         # contact shadow
        L(near(.5, .05, 0 if view == 'fps' else floor, 0), mx.inputs[0])               # wider, it would mirror the cards as grey patches
        L(b.outputs[0], mx.inputs[1])
        L(g.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs[0])
        me.materials.append(m)
        return o

    def fit(self, view, cam, tmp, rounds=3, level=(.0075, .022)):
        """Solve the sweep so this camera sees one even charcoal vignette, whatever the angle."""
        s = bpy.context.scene
        H, W = 252, 448
        y, x = np.mgrid[0:H, 0:W]
        T = (level[0] + level[1] * np.exp(-1.5 * (((x / W - .5) / .62) ** 2 + ((y / H - .46) / .60) ** 2)))[..., None] * np.array([1.06, .99, 1.0])
        o = self.sweep(view)
        s.camera = cam
        s.render.resolution_x, s.render.resolution_y = 1920, 1080
        bpy.context.view_layer.update()
        uv = np.array([world_to_camera_view(s, cam, v.co)[:] for v in o.data.vertices])
        behind = uv[:, 2] < .3 * self.k
        pu, pv = np.clip(uv[:, 0], .004, .996), np.clip(1 - uv[:, 1], .006, .994)
        pv[behind], pu[behind] = .994, .5
        ix, iy = (pu * W).astype(int), (pv * H).astype(int)
        goal = T[iy, ix]
        g = goal * .8
        for q in self.parts:
            q.hide_render = True
        for r in range(rounds):
            bpy.data.objects.remove(o)
            o = self.sweep(view, g)
            wb.render(tmp, W, H, 16)
            a = wb.pixels(tmp) / 255
            a = np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
            q = np.pad(a, ((24, 24), (24, 24), (0, 0)), mode='reflect')        # blur, or the sweep picks up noise as streaks
            fy, fx = np.fft.fftfreq(q.shape[0])[:, None, None], np.fft.fftfreq(q.shape[1])[None, :, None]
            a = np.fft.ifft2(np.fft.fft2(q, axes=(0, 1)) * np.exp(-72 * np.pi ** 2 * (fx ** 2 + fy ** 2)), axes=(0, 1)).real[24:-24, 24:-24]
            err = goal / np.maximum(a[iy, ix], 1e-4)
            g = np.clip(g * np.clip(err, .2, 4) ** .9, 0, 1)
        os.remove(tmp)
        for q in self.parts:
            q.hide_render = False
        bpy.data.objects.remove(o)
        print('%s backdrop fitted, median ratio %.3f' % (view, np.median(err[~behind])))
        return self.sweep(view, g)


def look(exposure=.4):
    """Filmic high contrast; glossy depth 3, because deeper gold-on-gold bounces turn the gaps blood red."""
    s = bpy.context.scene
    s.view_settings.view_transform = 'Filmic'
    s.view_settings.look = 'High Contrast'
    s.view_settings.exposure = exposure
    c = s.cycles
    c.use_adaptive_sampling, c.adaptive_threshold, c.denoiser = True, .01, 'OPENIMAGEDENOISE'
    c.sample_clamp_indirect, c.max_bounces, c.glossy_bounces, c.blur_glossy = 8, 10, 3, .3
    s.render.film_transparent = False


def build(root, side=1, light=1.0, tmp='studio_fit.png'):
    s = bpy.context.scene
    s.timeline_markers.clear()                      # a bound marker overrides scene.camera
    st = Studio(root, side)
    wb.use_gpu()
    look()
    on = st.lights(light)
    cams = {v: st.camera(v) for v in VIEWS}
    sweeps = {}
    for v in VIEWS:
        for o in sweeps.values():
            o.hide_render = True
        sweeps[v] = st.fit(v, cams[v], tmp)
        on[sweeps[v]] = (v,)
    for i, v in enumerate(VIEWS, 1):
        s.timeline_markers.new(v, frame=i).camera = cams[v]
        for o, views in on.items():
            o.hide_render = v not in views
            o.keyframe_insert('hide_render', frame=i)
    s.frame_start, s.frame_end = 1, len(VIEWS)
    s.frame_set(1)
    return st


if __name__ == '__main__':
    ap = argparse.ArgumentParser(prog='weapon_studio.py')
    ap.add_argument('--root', required=True)
    ap.add_argument('--save', required=True)
    ap.add_argument('--side', type=int, choices=(1, -1), default=1)
    ap.add_argument('--light', type=float, default=1.0)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    build(a.root, a.side, a.light, os.path.abspath(a.save) + '.fit.png')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True, copy=True)
