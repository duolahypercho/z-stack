# Smooth body panels and keep the body lines

Generated bodies come out bumpy. Their panels ripple, straight edges wander and shiny paint shows all of it. A shader cannot fix that: it can blur a reflection, but the outline, the dents and the crooked lines stay. Repair the shape in Blender, on the high-detail master, before retopology and baking.

**Never smooth the whole car at once.** That melts the hood ridges, shoulder line and door gaps that make it this car.

## The loop

1. **Copy the master.** Keep the source file untouched. Work part by part: hood, roof, each door, each fender, each quarter.
2. **Mark the lines to keep.** The tool finds hard and rounded creases of 25° or more by itself. A soft shoulder line or door scallop is weaker than that, so select its vertices and put them in a vertex group named `keep`, or mark its edges sharp. Trace them from the photo blueprint and not from the bumpy mesh.
3. **Measure.** `check` names the worst bumps with their position and height, and gives the fine ripple in degrees.
4. **Look.** Put `stripes` on the paint and render from both front quarters, the side and the rear, at two or more shifts. Even, flowing bands mean a clean panel. Ragged edges mean ripple. A pinch or a loop marks a bump.
5. **Repair.** `fair` removes fine ripple everywhere, moving nothing more than 1 mm. It takes out a bump only at the `spots` you pass. Look at each entry in `worst` against the blueprint first: a wheel-arch lip or a tight shoulder also measures as a bump, and flattening it puts waves into the panel. Pass only the real ones. If it reports many vertices `at_limit`, or a line itself wanders, the shape is wrong: rebuild that panel from section curves on the blueprint.
6. **Straighten the lines.** `fair` never moves a line, so a wobbly edge stays wobbly. Fit wandering edges to the traced guide first, then repair the panels on both sides.
7. **Measure and look again.** Same cameras, same shifts, before beside after. Then compare the silhouette and the line positions with the blueprint. Stop when every panel passes and the bands flow, not when the numbers merely improve.
8. **Carry it over.** Retopologize and bake from the repaired master, never from the source: a normal map baked from the old mesh paints the bumps straight back. Imported files also store normals of the bumpy shape. `fair` replaces them, so do the same after any repair by hand. Run `check` on the game mesh as well.

```python
import sys; sys.path.insert(0, SKILL_SCRIPTS)  # this skill's scripts folder
import surface

report = surface.check(hood)                       # metres, world space
wide = surface.check(hood, radius=0.16)            # long, shallow waves
paint_only = surface.check(body, materials=("VehiclePaint",))
real = [w["at"] for w in report["worst"]]          # keep only the ones you confirmed
result = surface.fair(hood_copy, spots=real)       # moves panels, never lines
hood_copy.data.materials[0] = surface.stripes(shift=0.25)
```

## Reading the report

| Field | Meaning |
| --- | --- |
| `pass` | No bump over `limit_mm`, and the ripple is within `limit_deg`. A tightly curved panel can fail on its designed shape: judge it by the stripes and the blueprint, or use a smaller radius |
| `worst` | Each bump or dent, with its place and height in mm |
| `ripple_deg` | Tilt that 95 % of the surface stays under. This is what ragged reflections come from |
| `too_coarse` | Triangles too big to judge or repair. Rebuild that shell from the high-detail master. Never call it smooth |
| `too_narrow` | Vertices on strips with too little surface around them. Inspect those by eye |
| `left_out` | Vertices on lines, open edges and other materials. If this is most of the mesh, lines were found where there are none, or the shell is torn |
| `at_limit` | Vertices `fair` wanted to move further than allowed. Rebuild the panel |

The 0.4 mm and 0.6° limits are starting values and not a published standard. Set them from a panel you accept by eye in glossy paint. Vents, grilles, badges and mesh inserts are not panels: leave them out by material or separate them first.

Black stripes over the whole car mean the render is under-exposed, usually from a scene set up for bright lamps. Use an empty scene with the Standard view transform and exposure 0.

`python surface.py` alone does nothing: run it inside Blender. Test it with `blender --background --factory-startup --python-exit-code 1 --python test_surface.py`.
