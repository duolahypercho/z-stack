# Modelling

## Work in the picture's pixels

Read coordinates straight off the side view and let `Space` turn them into metres. `u` runs right, `v` runs down, `x` is the
half-width in the same unit, positive on the side away from the camera.

```python
import weapon_mesh as wm
sp = wm.Space(length_m=.88, front=28, back=1723, origin=(1103, 392.7), picture=(1774, 887))
b = wm.Builder()
b.use('gold', 'receiver', 'rifle')       # material, region for the painter, object
```

`front` and `back` are the two ends that are `length_m` apart. A picture that points right works too: put the larger number in `front`.
The AK's [build script](../examples/golden-ak47/build_ak47.py) is about 500 lines, one function per part. Expect the same for a hero weapon.
Zoom into the reference (3x crops) to read outlines to about half a pixel. On a 0.88 m rifle in a 1774-pixel picture, one pixel is 0.5 mm.

Widths come from other views or from known sizes of the type. Write down which ones are guesses.

## Primitives

| Call | Use |
| --- | --- |
| `prism(outline, x0, x1, bev, seg, hole=, mirror=)` | anything cut from plate or milled: receiver, slide, guard, trigger, sights |
| `rp([(u, v, radius), ...])` | outline with rounded corners for `prism` |
| `loft(rings)` with `rrect(...)` rings | shapes that change along the length: stock, handguard, grip, blade |
| `lathe([(u, r), ...], v)` | round parts along the barrel. A profile that runs back inside makes a real bore |
| `boss([(x, r), ...], u, v)` | round parts across the weapon |
| `rivet`, `pin` | screw, pin and rivet heads on both flanks |
| `pchip`, `curve2` | smooth curves through traced points, for lofts |
| `V`, `F`, `E` | single vertices, faces and seams, for the odd shape |

- Parts may intersect. Do not boolean them together: overlaps are cheaper, keep clean bevels, and nobody sees the inside.
- Name an end that is buried in another part with `back='lo'` or `'hi'` in `prism`: no cap, no bevel, no wasted triangles.
- Give outline corners a radius of at least the bevel. A smaller one folds the bevel over, and `prism` prints a note.
- Bevels of 0.5 to 1 mm on machined parts, 2 to 4 mm on stamped or cast ones, two segments. Sharper than 0.3 mm vanishes at game distance.
- Give round parts 24 to 28 sides if the player sees them up close, 10 to 16 for screws and thin rods.
- Put pressed ribs, large fluting and slots in the mesh when they change the outline or the reflection. Put engraving,
  serrations, checkering and shallow pressings in the normal map.
- Use the region name `dark` for bores and the inside of slots, `hidden` for faces nobody can see. They get little texture space.

## Moving parts and pivots

Give each part that moves its own object name in `b.use` and an origin in `assemble`. Child axes stay parallel to the weapon's.

| Weapon | Parts | Origin |
| --- | --- | --- |
| Rifle | trigger, magazine, charging handle or bolt, selector | pin; front top lug, where it rocks in; handle root; pivot screw |
| Pistol | slide, trigger, magazine, hammer | rear of the rail; pin; top of the well; pin |
| Shotgun | pump, trigger, loading gate | centre of the travel; pin; hinge |
| Revolver | cylinder and crane, hammer, trigger | crane hinge, with the cylinder's own axis as a child; pin; pin |
| Launcher | tube or breech, sights, trigger | hinge; hinge; pin |
| Sword, axe, knife | usually one piece; scabbard separate | centre of the hand |
| Bow | string, limbs | nock point; limb roots |

`muzzle_point` sits in the centre of the muzzle face, `eject_point` in the port, both with +Y towards the muzzle unless the engine wants
something else. For melee weapons use `tip_point` and `base_point` for the trail.

Pose every moving part once before texturing. A magazine that slides out may show an empty hole: give it a dark lining.

## Triangle budget

The golden AK-47 spent 22,000 on the body, 5,100 on the magazine (its ribs are real), 1,500 on the selector and under 500 each on the handle
and the trigger. Spend on what the first-person camera sees: rear sight, top cover, receiver, near side of the magazine. Take from
the underside and the far end of the barrel.

## Silhouette check

`wm.clay('clay.png', sp)` renders the model on the reference's framing with an alpha outline.

```bash
python3 match_reference.py silhouette reference.png clay.png --out overlay.png
```

Look at the magenta outline first. If it is wrong (dark parts on a dark backdrop often are), paint a mask and pass `--mask`. Aim for a
median edge distance of 1 pixel or less, then look at each crop: a good average can hide one wrong sight or a bent stock line. A photo has
perspective and the clay view has none, so parts far from the centre plane can be right and still be a pixel or two off.
