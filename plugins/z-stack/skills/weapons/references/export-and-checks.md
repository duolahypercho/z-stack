# Export and checks

```bash
blender -b rifle.blend --python-exit-code 1 --python weapon_blender.py -- export --root rifle --out rifle.glb
python3 weapon_check.py rifle.glb --spec spec.json --json report.json
blender -b rifle.blend --python-exit-code 1 --python weapon_blender.py -- roundtrip --root rifle --glb rifle.glb --out check --frames 1 2 4 --pose pose.json
blender -b rifle.blend --python-exit-code 1 --python weapon_blender.py -- render --out renders --shots side:1:3548x1774 rear:2:2560x1440 fps:3:2560x1440
```

Without `--spec` the checker still tests what is wrong in any weapon. With it, the budget, the size, the part names and the pivots count too.
Positions in the spec use the modelling axes (barrel +Y, up +Z). The file itself is Y up, as glTF requires, and the checker converts.

`pose.json` moves parts of the re-imported GLB, in degrees and metres on the modelling axes:

```json
{"_frame": 4,
 "trigger": {"rotate": [-18, 0, 0]},
 "charging_handle": {"move": [0, -0.045, 0]},
 "magazine": {"move": [0, 0, -0.045], "rotate": [12, 0, 0]}}
```

Look at `posed.png`: each part should turn about its pin and leave no hole or floating piece behind. A magazine that drops may sink into the studio floor;
raise the whole weapon in the same file (`"rifle": {"move": [0, 0, 0.05]}`).

## What the exporter works around

| Problem | What you see | What the script does |
| --- | --- | --- |
| Blender's Triangulate modifier recalculates custom normals | dark wedges on polished flats | makes its own triangle copy, marks edges sharp where corners disagree and writes the normals back. It prints the largest error, which should be under 1 degree |
| Bevels fold over in tight corners | black specks, flipped triangles | `clean` welds edges shorter than 0.4 mm and leaves every other normal alone |
| Zero tangents at the tip of long thin triangles | black or flickering pixels in some engines | fills them in after export |
| Occlusion needs the add-on's own node group | the file exports, then re-import crashes with a `KeyError` | `materials` creates it with the add-on's function |
| Single-sided materials | holes at slots and thin covers | materials stay double-sided. Single-sided is faster in some engines: test it on every view first |

The warning "More than one shader node tex image used for a texture" is harmless here. One picture holds occlusion, roughness and metal.

## Reading the round trip

The same scene is rendered with the model and with the re-imported GLB. The mean difference should be close to 0 (the golden AK-47: 0.012 of 255;
the limit is 0.5). A larger number usually means changed normals, a lost texture or a part in another place. Compare `frameN_model.png` and `frameN_glb.png`.

This proves the file is intact. It does not prove how an engine shows it. In the engine, check: normal map direction (glTF uses +Y up; Unreal expects
green flipped), colour space (base colour sRGB, the others linear), scale, that the sockets point forward, and the reflection
environment. Gold without anything to reflect looks brown in every engine.

## If a check fails

- **flipped or zero-area triangles:** run `clean` with a larger `--short-mm`, or fix the outline. A bevel wider than half the part folds over.
- **length:** compare `front` and `back` in `Space` with the parts that really are the ends.
- **applied transforms:** apply rotation and scale in the build, not by hand in the saved file.
- **pivots:** change `origins` in `assemble`, not the object afterwards.
- **triangles:** halve segments on screws and hidden rods first. Avoid a decimate modifier, because it breaks the bevels.
