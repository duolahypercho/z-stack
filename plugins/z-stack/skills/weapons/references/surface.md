# UVs, baking and painting

## UVs

`assemble` unwraps each material into its own square, evens out the density, shrinks `dark` and `hidden` regions, and packs by
true shape. It prints texels per millimetre. The golden AK-47 has 5.6 per mm on all three
materials. Aim for 5 or more on a first-person weapon.

- One long strip sets the density for everything. `prism` cuts its rim for that reason. If coverage is under 50%, look for a long
  narrow island and add a seam with `b.E(...)` where nobody looks.
- Put seams on hard edges and undersides. The painter works in 3D, so patterns still run across them.
- Left and right get their own texture space. Mirrored UVs save space, and then every scratch appears twice.
- Run `clean` before the bake. Any later change to geometry or UVs makes the baked normals wrong: it shows as dashes along edges. Bake again.

## Bake

```bash
blender -b clean.blend --python-exit-code 1 --python weapon_blender.py -- bake --root rifle --maps maps --res 4096
```

This writes position, normal, region, rounded-edge normal, wide and tight occlusion and convexity for each material. Bake at twice the final
size. The painter filters down and turns lost detail into roughness, which keeps fine scratches from sparkling.

`--bevel-mm` (default 0.45) rounds edges in the normal map. Keep it under the smallest real bevel.

## Paint

A `Sheet` gives every texel its place on the weapon: `sh.u`, `sh.v`, `sh.x` in reference pixels, `sh.nx` for the flank it is on, and
`sh.is_('receiver')` for the region. Draw a feature once, in the coordinates you read off the picture.

```python
import weapon_paint as wp
sh = wp.Sheet('maps', 'gold')
side = sh.is_('receiver') & (abs(sh.nx) > .5)
line = side * wp.stamp(wp.seg(sh.u, sh.v, [(780, 390), (1115, 403)]) - .4, .8)
sh.h -= line * .15e-3                                   # metres
wp.metal(sh, 'textures', 'gold', engraved=line * .6)    # also blackens the line
```

`stamp(distance, shoulder)` turns any distance into a rounded pressing. `seg` measures from a polyline, `rrect` from a rounded box, `np.hypot`
from a point. Typical depths: pressing 0.5 to 1.2 mm, engraving 0.1 to 0.3 mm, layout line 0.05 mm.

`metal()` takes `gold`, `steel`, `blued`, or a dict with the same keys for another finish. `wood()` takes three colours, the fibre direction
and an optional checkered area. They are starting points and look plain on their own.
A hero weapon needs its own paint script, like the [AK's](../examples/golden-ak47/paint_ak47.py): pressed ribs, engraving, sight numbers, screw slots, and the
scratches the reference shows.

### Metal

- Base colour comes from the reference's mid-tones, not its highlights. Polished gold is about (0.98, 0.54, 0.14) linear with metal 1.
- Roughness 0.07 to 0.12 for polished plating, 0.2 to 0.3 for blued or brushed steel. A value of 0 looks like chrome in a game.
- Very slight waviness (surface slope around 0.015) breaks up reflections the way real plate does. Three times that looks melted.
- Lathe lines on barrels run round the axis. Name those regions in `brushed`.
- Dirt goes where occlusion is tight and round screw heads. Wear goes on convex edges. Both are broken up by noise, never complete.
- Keep hairlines faint: 1 to 3 micrometres deep, thousands of them. Only a few dozen should be visible as single scratches.

### Wood

- The figure is a solid 3D field, so it carries over the comb and the belly. Turn the fibre along each part: a grip's grain runs down the grip.
- Pores, short dark streaks and light fibre bundles sell it. Growth rings with an even spacing do not.
- Lacquer: roughness about 0.2 with hand-rubbed unevenness, dirt at metal joints, a few dents on the edges.
- Cut checkering into the height, darken the grooves and brighten the points.

## Judge the maps

Look at a flat preview of each map, then at crops at first-person distance. Then change the light. If a surface only looks right under one light,
that light has been painted into the base colour.
