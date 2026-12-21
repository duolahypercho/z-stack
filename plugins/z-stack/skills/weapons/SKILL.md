---
name: weapons
description: >-
  Usage: /z-stack:weapons [--tris <n>] [--tex <1024|2048|4096>] [--length <metres>] [--finish <gold|steel|blued|...>]
  [--views <side,rear,fps,right>] <weapon, brief or reference image> (defaults: 30000 triangles, 2048 textures,
  3 materials, all views). Build a photoreal, game-ready weapon in Blender from a reference picture or a brief: traced
  side profile, separate moving parts with correct pivots, muzzle and eject points, packed UVs, painted PBR maps with
  believable wear, charcoal studio renders, and a GLB that is measured and re-imported before delivery. Use for
  /z-stack:weapons, or when asked to make, model, texture, retopologize, light, export or check a game weapon or its
  first-person view: rifle, pistol, shotgun, launcher, sword, knife, axe, bow or sci-fi gun, including gold and skin
  variants. Visual game art only, never working or printable gun parts.
---

# Weapons: from a reference picture to a game-ready asset

```text
/z-stack:weapons golden AK-47, walnut furniture, match this picture <image>
/z-stack:weapons --tris 12000 --finish blued pump shotgun for a pickup
/z-stack:weapons --finish steel --views side,fps longsword with a leather grip
```

The quality bar and the worked example is the golden AK-47 in [examples/golden-ak47](examples/golden-ak47/): 29,408 triangles,
3 materials, 9 maps at 2048, 0.88 m long. Read its [build](examples/golden-ak47/build_ak47.py) before the first model, and its
[paint script](examples/golden-ak47/paint_ak47.py) before the first texture. They show how much detail a hero weapon needs. For a
new weapon, trace its own reference; do not reshape the AK.

**Make only the weapon that was asked for.** No extra test weapons, variants or renders. Try a step on the real model.

**What it makes is a picture of a weapon.** Model the outside, the parts a player sees move, and dark blocks where a slot shows
the inside. Never model, dimension or explain working internals, and never prepare a weapon for printing or machining. Leave
out makers' names, logos, serial numbers and proof marks. If the project has its own rule on real designs, follow it.

## 1. Fix the spec before modelling

Take what the user gave and fill the rest with these defaults. State them; ask only when the answer changes the model.

| Item | Default |
| --- | --- |
| Triangles | 30,000 for a first-person hero weapon, 5,000 to 12,000 for a pickup or third-person one |
| Materials, textures | at most 3 materials, 2048 each: base colour, normal, occlusion-roughness-metal |
| Size | real overall length in metres. Say where the number comes from |
| Axes | origin at the trigger (gun) or the hand (melee), barrel or blade +Y, up +Z, scale 1, rotation 0 |
| Parts | one root object, every part that moves as its own child, empties `muzzle_point` and `eject_point` |
| Delivery | `.blend` with packed textures, `.glb`, renders, the check's output |

Write it as `spec.json` (`python3 scripts/weapon_check.py --example-spec`) so that the end is measured against the beginning.

Look at the reference at full size and list what is really there: part outlines, which edges are round or sharp, screws and
pins, engraving, wood figure, where it is worn, where the light comes from. With no picture, get a straight side view first:
the user's own, a licensed photo, or a generated one. One side view cannot show thickness, the top or the far side. Look for
other photos of the type, and mark what you had to guess.

## 2. Set up

```bash
python3 -m venv weapon-venv && weapon-venv/bin/pip install numpy scipy numba pillow
```

Set `WEAPON_PY` to that Python. Run Blender in the background from script files (`blender -b file.blend --python-exit-code 1
--python script.py -- args`), so that every step can be repeated. If an open Blender is shared with the user or another
session, leave it alone. On Blender 5.3 all steps are tested.

## 3. Build in this order, and look before moving on

| Step | Tool | Do not continue until |
| --- | --- | --- |
| Block-out and detail | [weapon_mesh.py](scripts/weapon_mesh.py) `Space`, `Builder` | the clay silhouette matches: `match_reference.py silhouette` |
| Split, unwrap, pack | `assemble()`, [pack_uv.py](scripts/pack_uv.py) | texel density is even and high enough for the closest view |
| Clean | [weapon_blender.py](scripts/weapon_blender.py) `clean` | 0 flipped and 0 zero-area triangles. Always before the bake: later changes break the normal map |
| Bake source maps | `weapon_blender.py bake` | - |
| Paint | [weapon_paint.py](scripts/weapon_paint.py) `metal()`, `wood()` and your own details | close crops read as the material, not as noise |
| Materials | `weapon_blender.py materials` | the maps sit where the reference has them |
| Studio | [weapon_studio.py](scripts/weapon_studio.py) | every view works at full frame, not only in crops |
| Match the picture | [match_reference.py](scripts/match_reference.py) `sheet`, `tones`, `directions` | the largest remaining difference is named and either fixed or reported |
| Export, check | `weapon_blender.py export`, [weapon_check.py](scripts/weapon_check.py) | every line says PASS |
| Round trip | `weapon_blender.py roundtrip --pose` | GLB and model render alike, moving parts turn about the right point |
| Final renders | `weapon_blender.py render` from the saved `.blend` | they come from the delivered file, not from a working scene |

Read the guide for the stage you are in:
[modelling](references/modelling.md) · [surface](references/surface.md) · [light and matching](references/light-and-match.md) · [export and checks](references/export-and-checks.md).

The order matters. Silhouette mistakes cannot be painted over, light cannot be judged on wrong normals, and a colour changed
to suit one light will be wrong in the game.

For a job that covers one stage only ("retexture this", "check this GLB"), do that stage and its checks, and leave the rest as it is.

## 4. What makes it look real

- **Rounded edges.** Every visible edge needs a bevel that catches light. Flats stay flat: normals are weighted by area so that
  the bevel carries the turn. This does more for metal than any texture.
- **Something to reflect.** Polished metal is a picture of the room. When it looks flat, dull or plastic, a light is usually missing in
  the direction that surface mirrors. Measure the direction with `reflect` and `directions` before touching the material.
- **Wear with a cause.** Bare metal on edges and grip points, dirt in joints and round screw heads, hairlines everywhere, a few
  real knocks. Even noise over the whole weapon looks artificial at once.
- **Depth in the wood.** Broken streaks, pores and fibre that follow a solid grain across edges. Evenly spaced rings look like a zebra.
- **Contact.** A small dark shadow and a weak reflection where the weapon touches the floor, and nothing else in the floor.

## 5. Deliver with evidence

Show the full-frame reference and render side by side, then the other views. Give the measured numbers (triangles, materials,
texture sizes, length, failed checks) from `weapon_check.py` on the delivered GLB. Say plainly:

- what still differs from the reference, with the tone numbers
- which parts were guessed because no picture showed them
- that a Blender render does not prove how it looks in the game, unless you loaded it there

For a game project, follow its own asset rules for folders, texture formats, sockets and size before registering the weapon. Load it
in the engine, check the first-person view at the game's field of view, and fire, reload and inspect it if the game can.
