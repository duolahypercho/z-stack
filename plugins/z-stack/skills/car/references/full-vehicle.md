# Full vehicle workflow

The Studio 06 standard is a repeatable way to catch errors in volume, fit and motion. A vehicle should look intact under moving reflections, function through its travel and remain editable after reopening. Use the host project's storage and export rules. Save a new working version and a recoverable checkpoint at each accepted stage. Keep references, baseline, candidate and temporary tests separate.

## 1. Establish the target and the control views

- Inspect the independent nine-view photographs and optical studies from SKILL.md. Inventory distinctive features, including intentional asymmetry. Identify the controlling images and mark generated or inferred details. A supplied drawing can help registration. Never derive the target from a model.
- Inspect the installed Blender version, units, axes, evaluated transforms, scales, modifiers, normals, parent inverses, constraints, drivers, pivots, strut anchors, material slots and keyframes. Record the closed pose. Keep body, moving panels, interior, wheels, lamps, cameras, light rig, floor and packed references separately selectable. Hide reference collections from renders.
- Measure world-space wheel centers, wheelbase, tracks, tire diameters and contacts, overhangs, roof height, body bounds and overall bounds with mirrors. Use approved mechanical anchors as constraints. Preserve any prior repairs that already match. For a new build make a proportion study before cutting panels. Label it as a study.
- Register a true profile by both axle centers and ground. For an orthographic drawing use axle spacing in pixels divided by wheelbase in metres. Translate and scale uniformly. Check end views by centerline, tracks, tire contacts and roof. Match perspective photos with their own cameras. If views conflict, compare the most direct views of that feature and the adjacent corners. For example, a narrow overhead drawing may describe taper well while both ends agree on a wider body. Record the conflicting landmarks and choice. Never stretch an image or move an axle to lower the error.
- For an edit render the untouched master first. Save matched cameras for both profiles, ends, overhead, four corners, a high front view and macros at lamp and wheel height. Lock pose, focal length, sensor, shifts, resolution, paint, exposure, color transform, lights and floor within each pair. If a shot crops a tire, mirror, bumper, exhaust or raised panel, reframe and rerender both members. Keep the baseline files untouched.
- Run the [vehicle analyzer](analyzer.md) on the untouched model or earliest study. Freeze the reference crops, anchors, masks, limits and camera setup for all revisions. Keep measured dimensions separate from projected proportions.

## 2. Shape the sheet metal

Before cutting the rear corners, follow [Rear combination lamps](rear-lamps.md). Fit the pocket, seals and lid split to a shared curved surface. Revisit the guide during optical fitting and export.

Trace editable guides for the hood crown and ridges, fender peaks, windshield rake, glass and roof arcs, shoulder, door hollow, sill, arches, rear glass, deck and bumper returns. Build controlled quad surfaces with supporting loops. Fair the surface across future seams, then cut the moving panels and form the jambs. Preserve deliberate folds supported by other views. Use symmetry where the real structure agrees.

- Inspect the hood center between its ridges and the fenders at the cowl. Follow the metal behind the headlight tip down to the intake and wheel opening. Retain a full painted bridge and a recessed grille.
- Follow the shoulder through the vent, handle and shut lines. Check the rising sill reflection. Round arch ends into the rocker and bumper without square tabs, exposed liners, overlapping lips or daylight.
- Roll the haunch over the tire and around the rear light. Continue into the deck or liftgate, plate pocket, bumper and lower return. A broad convex panel can turn inward deliberately at the diffuser. Investigate a triangular hollow or sudden reversal between them.
- Cut across the car at lamps, axles, cowl, door, haunch, deck and bumper. Compare crown height and half-width at several heights. Probe outward oblique rays at neighboring angles and elevations under the lamps and vertical rays along the hood. Keep ray origins, axes, part sets and sampling intervals identical between revisions. Record inward and outward changes in millimetres. A moving intersection at a lip can exaggerate local displacement. Check neighboring sections and the actual vertices.

## 3. Review the body before adding detail

1. **Outline.** Rerun the analyzer on the shell. Inspect its registered contours and landmark offsets against the source images. Render semi-transparent orthographic comparisons against calibrated independent drawings where available. Otherwise compare directly with matched photos. Include both photographic profiles. Inspect roof and glass, shoulder width, arches, contact patches, bumper depth, overhangs and lamp endpoints. Identify the sample region and units for any error statistic.
2. **Volume.** Render the same panels in neutral matte clay and plain gloss. Replace only the body finish in a temporary session. Move one long white rectangular light along each side and diagonally across the hood, trunk and four corners. Hold camera and exposure fixed. Save a sequence of positions and inspect forward and backward. Check broad highlights at normal size and full resolution. Look for a kink, double-back, sharp shelf, dark pocket, pinhole or interrupted reflection at a seam. Examine sections, surface normals, support loops and neighboring panels before deciding whether a line is a design crease.
3. **Independent review.** For substantial body work, use a separate reviewer when authorized and available. Supply the target photos, lamp study, drawing if present, anchors, starting images and full-resolution candidate views. Ask for separate judgments on outline and undamaged volume, with view, part, severity and crop or section for each finding. Show metrics after the visual pass. If a separate reviewer is unavailable, do a second pass with views shuffled and disclose the self-review.
4. Reproduce defects from another angle or section. Fix the mesh, preserve nearby approved features and repeat affected comparisons and review. Never hide damage with darker paint, roughness, overlays, extra skins, custom normals or a new angle. Resolve major unexplained defects before detailing. Repeat review on the finished vehicle, including trim and framing. Label any remaining mismatch honestly.

## 4. Fit and exercise details

Use the front and rear optical requirements in SKILL.md. Preserve rigid projector stacks as the surrounding skin changes. Inspect both sides from the front, rear, overhead, grazing and three-quarter views.

- Test each bezel, lens and barrel against the cover, housing, bumper, guide and diffuser. Check both guide and diffuser against the cover and bumper. Look behind the barrels for penetrations even if the lens looks correct. Distinguish designed mating surfaces from interference. Recess, taper or reposition the actual seats while maintaining optical alignment.
- Render off, running, low, high and each indicator with fixed exposure. Inspect actual light origins, aim, dipped cutoff, spread and long-range throw on a matte wall and on an unobstructed floor. Check dark exterior views for spill through the hood, fenders or cabin. Preserve lens detail and label illustrative patterns.
- Check rear off, tail, brake, reverse, individual signals, hazards and brake plus turn. Inspect both phases of the flash. Compare inner and fixed lamp segments with the lid closed, just released, partly open and fully open. Check the center stop and reverse lights follow the correct hardware. Avoid a continuous mesh across an opening seam.
- Inspect both intake corners, grille backing and edge radius, parking sensors, lip, vents, mirror indicators, seals, handles, charge or fuel flap, wipers and underbody returns. Compare opposite sides for accidental spikes. Check exhaust count, roundness and alignment where fitted. Verify spoke groups, lug count, sidewalls, tread, rotors and calipers. Spin each wheel through a revolution. Discs follow the wheels, calipers follow the hubs. Test steering if present.

## 5. Prove motion and finish

- Preserve control names, timing and keyability. Verify each door, hood, trunk or hatch individually from 0 to 1 and back, neighboring panels together and all open. Use denser samples in the first 20% of travel and near any close approach. Check outward clearance before lift only when that mechanism is intended. Never transfer a particular car's hinge path to a different design.
- At each pose check evaluated skin, glass, mirror, handles and liner against fixed body, adjacent moving parts, tires, arches and seals. Test hood and inner lining against cowl, wipers and fenders. Test lid returns and moving lamps against fixed lenses, quarters and rear glass. Check both strut endpoints, jambs, latches and exposed compartments. Verify actual movement, fixed parts and return to the original transforms, gaps and reflections. Inspect reported contacts even when the script exits successfully. Test light combinations while panels move.
- Match the reference paint and clearcoat, metal, rubber, tinted glass, lens layers and readable interior. Preserve the locked comparison finish when evaluating shape. If paint changes, provide a separate final beauty set. Use Cycles, neutral studio light and ground contact shadows.

## Delivery

Reopen the saved master in a fresh Blender session. Verify packed references, dependencies, material slots, normals, dimensions, controls, camera framing and the checks above. Where a desktop is available, leave the saved file open with the whole car framed in Material Preview, references hidden and controls easy to find. Confirm its window title.

Follow the [repair loop](analyzer.md#repair-until-clear) through `--final`. Repeat repairs and verification on any open check, including a defect found during independent review. Deliver the baseline, revision comparisons and passing final report for the reopened file. If externally blocked, mark the work incomplete and name every unresolved check.

Lead a rebuild with matched rear-quarter and front-fender views or the user's priority areas. Include the editable master, checkpoint history, original photo sheets, registered comparisons, clay and reflection sequences, measurements and an offline viewer for matched pairs. Provide full-car transparent PNGs at 1920 × 1080 or higher for the nine views and a high front view, plus contact-shadow studio views. Include macros of both lamps, upper fender, hood, door, rear quarter, wheel and lower rear trim. Show lighting states, beam pairs, individual and combined openings. Keep reference photos separate from rendered output. For a standalone handoff, include a ZIP of the complete result. Verify links, image decoding, transparent margins and archive integrity. Report tested pairs and poses, measured changes, unresolved conflicts and untested behavior. For a fresh build compare with the target and clearly label any intermediate study.

## Blender inspection examples

Import [inspect_car.py](../scripts/inspect_car.py) from the skill's scripts directory in Blender Python. Supply actual mesh names from the current view layer. Include only the relevant evaluated surfaces. Exclude reference cards, studio equipment and unrelated internals. Resolve instances to meshes in a temporary copy if necessary.

```python
from inspect_car import Snapshot

snap = Snapshot()
body_bounds = snap.bounds(body_names)
overall_bounds = snap.bounds(body_names + mirror_names)
margins = snap.framing(exterior_names, camera_name)
sections = [snap.depth(skin_names, origin, direction, reach)
            for origin, direction, reach in rays]
pairs = [(a, b) for a in moving_names for b in obstacle_names if a != b]
rows = snap.contacts(pairs)
contacts = [row for row in rows if row["overlaps"]]
```

Use a fresh snapshot after every control, frame, camera or geometry change. Update the rig and dependency graph first. Choose each ray origin inside the intended skin and reach beyond it. A miss returns None. Distances are Blender units. Convert to millimetres using the verified scene scale. Negative margins or depth-clipped vertices flag framing problems. Inspect actual output for shadows and padding. Overlap counts indicate intersecting faces at that pose. They cannot prove a gap, rule out complete containment or certify continuous travel. Save all tested pairs and positions, inspect designed contacts and fail the check for unexplained collisions.
