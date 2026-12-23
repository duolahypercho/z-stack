---
name: car
description: Research a car from photos, a model name or a concept and build it through four-view image generation, detailed blueprints, Tripo Studio MCP where permitted, Blender MCP part separation, body-line repair, retopology, 8K PBR and game integration. Use for car creation, reference matching, interior and lighting work, rigging, telemetry and vehicle materials in Earth Online or Unreal Engine.
---

# Build a car from references and bring it into the game

For a new vehicle, follow the [complete car workflow](references/game-workshop.md) in this order. For a focused request, use the relevant stages and preserve completed work.

1. Research the supplied photos, named vehicle or concept. Generate four separate complete views showing the front, rear, right profile and 45° angle.
2. Prepare cleaned copies for the body. Remove wheels for independent modeling and any luggage or other objects that could confuse generation. Keep the original views intact.
3. Create the exterior, body-line, interior, headlight and rear-light blueprints before starting 3D work. Use the nine-view sheet below for additional inspection.
4. For generated builds, use Tripo Studio MCP with the subscription-only H3.5 HD preset in the workflow. Preserve the original high-detail source. A generated body is a starting shape: it always needs step 6.
5. **Use Blender MCP to separate the car into functional parts first.** Verify the hierarchy and every moving assembly. Rebuild fused or missing geometry.
6. Match the high-detail master to the blueprints. Repair bumps, crooked lines, panel gaps and reflections in the geometry with the [surface repair loop](references/surface.md): measure each panel, keep the body lines, check striped reflections. Recheck in multiple views before reducing the mesh.
7. Retopologize a game copy, unwrap UVs and bake from the corrected master. Retain the 8K PBR master.
8. Integrate through the destination engine's vehicle and material systems. Earth Online uses its own car pipeline. Unreal Engine projects use their native materials and textures.
9. Match paint, glass, metal and lamps to a real photo [in the running game](references/live-match.md), adjusting them live where the engine allows it, and save the values.
10. Verify the car in game, including exterior and cockpit views, lighting, closures, controls, independent gauges, steering, wheel motion and performance.

**The photorealistic images are the blueprint.** Keep the reference independent of the vehicle being built or repaired. Never use the existing or rebuilt car's mesh, renders, screenshots, silhouettes, measurements, depth maps or earlier model-derived sheets to create, condition or fill in a blueprint, even through Image Gen. Keep model renders exclusively for comparison after the reference is set.

For a full build or rebuild, use the Studio 06 review process in [Full vehicle workflow](references/full-vehicle.md). Read it before changing geometry or setting comparison cameras. Reuse the inspection method across vehicles. Derive dimensions, panel count, hinge paths, lamp layout and styling anew for each target. Preserve what the user already likes. For a focused repair, run the applicable checks on the changed parts and their neighbors. For a comparison alone, report findings without changing the model.

## Choose the reference before modeling

1. Inspect the user's chosen photographs or independent photorealistic concept images at full size. Preserve good original views unchanged. If a concept differs from a similar production car, follow the chosen design down to its lamp internals, grille and panel seams. Never silently mix trims or generations.
2. If only the project car is available, find independent photographs of the specified year, model and trim. For an original design with a usable brief, generate a photorealistic studio reference from that brief. If the target cannot be identified, ask for a photo or vehicle identity. Never fall back to the project car.
3. For missing angles or details, use Image Gen with the independent originals attached. Keep the originals and identify generated views and inferred features separately. Check each new view against the originals and adjacent angles. Regenerate only inconsistent views. If generation is unavailable, deliver the available photos and name the gaps. Never fill gaps with line art, CAD views, wireframes or a dimensioned mesh drawing.

Use a photographic prompt for each missing view. Keep technical annotations out of the images.

> Photograph this exact vehicle in a neutral studio from the requested angle. Preserve trim, wheel design, tire sidewall, stance, paint, roof arc, glass outline, panel cuts, mirrors, lamp geometry and asymmetries. Keep the same vehicle across the series. For full views frame the entire silhouette with space around the visible bumpers, wheels and contact shadows. Use a long lens with minimal distortion, natural reflections and consistent framing, camera height and exposure across pairs. For close-ups preserve lens detail and surrounding panel edges. No redesign, lettering overlays, grid, dimensions or diagram styling.

## Assemble and inspect the photo blueprint

For blueprint delivery show the clean photo sheet first. For a rebuild lead the final handoff with matched geometry comparisons. For full vehicle review, supplement the four generation views with this nine-view layout and retain full-resolution views for inspection. Keep front and rear lighting close-ups on separate, equally detailed sheets. For a focused task collect only the relevant views.

| Left column | Center | Right column |
| --- | --- | --- |
| Front left 45° | Straight front | Front right 45° |
| Left profile | Directly overhead | Right profile |
| Rear left 45° | Straight rear | Rear right 45° |

- **Stance and silhouette.** Compare wheel centers, wheelbase, overhangs, track, tire profile, rim offset, arch gaps and ground clearance. Check roof crown, pillar angles, glass perimeter, mirror placement, hood slope, fender volume, rear haunches and plan-view taper against at least two angles where available.
- **Hood profile.** Follow the chosen car’s hood and fender shoulders into the grille and lamp brows. Preserve a flat hood or a defined break when the evidence shows one. Repair unintended dips, kinks and bulges. Use the vehicle’s own proportions. Sample longitudinal sections at the center, both ridges and both outside seams, measure the steepest sustained slope and look for sudden changes in tangent. Inspect the side silhouette, both front quarters and moving highlights. Recheck the shut lines, projector clearance, hood supports, engine clearance and opening arc. Repeat the profile check on the exported game meshes before delivery.
- **Body lines and reflections.** Follow each hood ridge, shoulder, beltline, door scallop, rocker, roof edge and deck lip from its origin through every curvature change and seam to its end. Check how the lines meet the lamp corners, grille, intakes, vents, handles, bumper, diffuser and exhaust. Use broad strip reflections from both directions to separate real creases from moving highlights. Check gap widths, flushness, trim and paint transitions.
- **Detail continuity.** Check grille pattern and depth, mirror stalks, window seals, wipers, fuel or charge flap, wheel spokes, brake hardware, lower bumper trim and exhaust finish where visible. Keep left and right asymmetries. Reject mirrored substitutes and generated views that change the design between angles.
- **Headlights.** Get straight, grazing and side close-ups, unlit first. Resolve outer lens curvature, recess depth, projector count and spacing, reflector texture, bezels, light-guide thickness, corner wrap and dark gaps. Isolate daytime running lights, low beam, high beam, indicators and any fog or cornering lamps at fixed exposure. Look for beam photos on a wall and road showing cutoff, hotspot, spread and throw.
- **Taillights.** Repeat those angles unlit and lit. Follow each segment around the quarter panel and across the trunk or hatch seam. Check lens tint, internal depth, reflectors, light bars, dark separators and lit endpoints. Isolate tail, brake with center stop, indicators, hazards, reverse and rear fog where fitted. Check combined brake and turn behavior, brightness changes and sequencing against available evidence.
- **Openings.** Pair closed and open photos on each side. Check door count, hinge location, opening direction and travel for this vehicle. Apply vehicle-specific instructions such as upward-opening doors only to the intended car. Include hood, engine bay or front storage, trunk or hatch, cargo floor, hinges, seals and latches. Identify which glass, mirrors, trim and rear lamp sections move. Mark unseen mechanisms as inferred.

Deliver or link the actual photo sheets. Keep any supplied styling drawing as secondary alignment evidence. Trace target contours only from independent references. Put model outlines and section measurements on separate, clearly labeled comparison plates. For a blueprint-only request, include the requested cabin, light and body-line studies from stage 3 and stop before 3D generation.

## Measure the biggest differences first

For comparisons, builds and rebuilds, follow the [vehicle analyzer guide](references/analyzer.md) and run [analyze_car.py](scripts/analyze_car.py). Measure the untouched car or first proportion study, the shell before detail and the reopened final model. For a focused job use relevant views and adjoining angles. If inputs are missing, identify the missing evidence and limit claims to what can be checked.

Inspect the original images before scores. Verify the overlay alignment and trace in each view. Resolve camera and reference conflicts first, then physical size, stance and body volume, then character lines and optics. Report the largest supported discrepancy by part, view, direction, magnitude, uncertainty and corroborating angle. Keep the same evidence and camera settings across iterations. Rerender after corrections and check for regressions. Include the offline comparison and measurement file in the handoff. A clean score still requires visual review, undamaged surfaces and collision-free motion.

## Keep repairing until every required check passes

For builds, rebuilds and authorized fixes, **own the entire [repair loop](references/analyzer.md#repair-until-clear)**. A failed check starts another pass in the same task. Do not stop at a diagnosis, a better score, the first failed script, a batch limit or a proposed next step. Never wait for a routine “continue”. Comparison-only and blueprint-only requests stay read-only with respect to the car.

1. Keep a recoverable checkpoint. Resolve bad registration or missing evidence. Confirm the cause in another angle or section, then repair the actual Blender source. Preserve working features. Use the optional scripted batch only for validated vehicle-specific repairs.
2. Rebuild, reopen, rerender and run the analyzer with `--previous`. Inspect fixed, persistent and newly failing parts. Repeat the full affected tests, including lighting, moving panels and neighboring surfaces. If an attempt stalls or causes damage, restore the best checkpoint, change strategy and continue.
3. For a full vehicle, require all nine views, strict measurements, independent review, and `--final` returning exit 0 with `action: pass` for the exact saved master. Keep iterating on any other result. A focused job must clear all checks for its agreed scope and neighbors without claiming whole-car approval.
4. Only a genuine external blocker or user stop can leave required work open. Exhaust independent fixes first. Preserve the best recoverable version, report the exact outstanding checks and evidence needed, and label it incomplete. Never weaken limits, remove a failing check, invent evidence or carry over a stale approval.

## Earth Online vehicle imports

When working in the Earth Online checkout, read its AGENTS.md and the Vehicle registration section of native/README.md before material authoring. Follow the project's vehicle source and local-only rules. Use the shared engine material roles, preset catalog, lamp channels, wheel pivots, vehicle physics and hinge extras. Preserve UVs, authored color and embedded maps. Register a specific supported preset or scoped alias for an unusual finish. Never use a catch-all assignment to make validation pass.

For every Earth Online car, bake the in-game PBR maps at 4096 × 4096. Preserve the higher-resolution source. Disclose any resampling. Use distinct VehicleWindshield and side glass, a VehicleMirror face for each door mirror plus the cabin rearview mirror, VehicleLampReflector geometry and separate transparent VehicleHeadlampLens and VehicleTaillampLens over the emitters. Keep the white reverse signal outside the ruby lens. Verify that the driver can see the road behind at the correct angle in game.

Use scripts/assets/earth_vehicle_export.py and the engine checker. From native/ run `cargo run --release -p eo-agents --example vehicle_presets -- --check VEHICLE_ID /path/to/body.glb` for a standalone workshop check. Resolve every reported part and rerun before publishing. Check all detail levels for fleet work. Confirm the actual vehicle ID and resolved surfaces in game, inspect exterior and cockpit, and exercise panel travel, wheel steering, lighting and driving. Report failed or untested checks. A Blender render alone cannot verify game integration.

## Build for motion from the first surface

Preserve the source model and work in a new version. Follow the host project's asset rules. For an authorized Tripo build, work on a copy of the HD source. For a hand-built vehicle, construct the body directly in Blender from the independent blueprints, using scripted mesh construction where useful. For a focused edit preserve unrelated geometry and controls. For a new build set Blender metres from a verified wheelbase or other known length. For a rebuild check and preserve agreed wheel centers, scale, orientation, hierarchy, parent inverses, drivers and existing controls. Record assumed scale separately from measured dimensions. Photographs and generated views alone cannot establish physical 1:1 accuracy.

Keep a continuous master surface for checking reflections. Split the working shell along the actual seams. Build thickness, rolled returns, jambs, seals, sill, pillars, inner skins, hinge hardware and latches. Remove the fixed painted faces underneath moving parts. Complete visible cabin, lined cargo well, hood underside and engine compartment with the correct powertrain or storage layout. Check highlights with long softboxes from both directions. Resolve buckles and pinching before new paint, trim or optics.

**Check the silhouette and the volume separately.** Freeze a recoverable body checkpoint. Compare registered outlines, transverse cuts and oblique depths. Inspect neutral clay and moving strip reflections at all four corners. A good profile can still hide a crushed bumper. Repair the underlying skin and repeat the affected views before detailing. For a full build or substantial body rebuild, have an independent checker inspect the images before seeing scores when delegation is available and authorized. Follow the review loop in the full workflow.

Give every door its own control, plus trunk or hatch and hood. Fit pivot axes to the hinge pins. Use linked pivots or a constrained path for multi-link lids and rails for sliding doors. Keep the windshield, pillars and fixed quarters stationary. Move door glass, lining, handles and door-mounted mirrors with their doors. Attach lid-mounted lenses, light guides, plate and camera to the lid. Keep body-side rear lamps fixed. Model struts that extend between their actual anchors.

## Prioritize optical function

- **Front.** Cut real pockets. Model gasket, clear curved cover, black housing, metallic reflector facets, lens barrels, convex optics, amber prisms and continuous light guides as appropriate to the input. Match projector count, spacing, depth and illuminated outline. Separate running lights, dipped beam, high beam and indicators. Pair visible emitters with actual projected light. Inspect low cutoff, side spread and high central throw on the floor and a matte wall. Match the reference traffic side. Avoid blown-out cores, false cones and bloom that hides lens structure.
- **Rear.** For builds and rear-light repairs, read [Rear combination lamps](references/rear-lamps.md) and inspect its three Lagoon examples before cutting the pockets. Start unlit. Fit a recessed housing, dark dividers, faceted cells and flat guides under a curved reflective cover where the target shows them. Derive the layout from the target car. Match clear or tinted covers, internal reflectors, segmented emitters, diffuser depth, dark separators, wraparound contour and any cross-trunk strip. Register the strip on both sides of the closed seam. Test parking, brake including center stop, left and right signals, hazards and reverse separately and in combination. Preserve the observed signal color, sequencing and shared stop/turn logic. Brake must visibly intensify over tail at fixed exposure. Check reverse illumination on the ground, light leaks into the cabin and continuity while the lid moves.
- **Controls.** Expose named controls on a vehicle root. Keep controls independent so brake, signals and lid motion can coexist. Save named camera and light presets. Render in Cycles with the same transform, exposure and camera per comparison pair. Describe simulated beam patterns as illustrative unless supported by measured photometry.

## Blender helpers

Run [surface.py](scripts/surface.py) on every painted panel. `check` finds bumps, dents and fine ripple, `fair` removes ripple and the bumps you confirm from a copy without moving the body lines, and `stripes` shows what is left. It refuses a mesh too coarse to judge. See [the loop and the report](references/surface.md).

Run [hood_profile.py](scripts/hood_profile.py) on the closed hood before export. For a rectangular grid use `hood_profile.check_hood(skin, columns, start, forward=(0, -1))`. Supply the top skin, vertex count across each row, and forward coordinate in metres where the descent starts. Measure every lengthwise line, including the outer seams. The defaults for a gently sloping road car keep the local descent below 20° and the change between consecutive 100 mm spans below 6°. These are styling targets. Set them from the approved design before fitting. Correct any rise, abrupt turn or steep drop at the reported column and station, then rerun. On irregular meshes use equivalent longitudinal plane cuts through the evaluated surface. Recheck every exported detail level.

Import [vehicle.py](scripts/vehicle.py) and [beam.py](scripts/beam.py) from this skill's scripts directory in Blender Python. These constructors are for new rigs with an unscaled root, fresh properties and unanimated channels. Leave inherited rigs intact. For measurements, framing and contact tests use [inspect_car.py](scripts/inspect_car.py) as shown in the [inspection examples](references/full-vehicle.md#blender-inspection-examples). Example calls use model-specific variables supplied by the builder.

```python
vehicle.hinge(root, "Open hood", hood_parts, hinge_point, hinge_axis, signed_angle)
vehicle.lamp(root, red_strength, {"Tail": tail_level, "Brake": stop_level})
vehicle.lamp(root, amber_left_strength, {"Left": turn_level, "Hazards": turn_level}, flash=True)
low, high = beam.create(low_centers, high_centers)
```

The hinge helper takes world coordinates, signed degrees and top-level moving objects. The lamp helper takes a free scalar emission strength socket. Use distinct materials for separately switched zones. Flash timing is illustrative at 24 fps. The beam helper assumes metres, nose toward negative Y, positive X on the driver's left, Z up and right-hand traffic. Pass outer cover positions left then right for each pair. Adapt for different layouts. Both pairs start enabled. Parent lights to the vehicle preserving world transforms and drive their power together with corresponding emitter brightness. Check the actual projection after moving the vehicle.

## Prove the result

Reopen the saved file. Exercise each closure alone from shut through intermediate poses to full travel and back, then open all together. Inspect clearances through the sweep, including adjacent doors, tires, fenders, wipers, glass, rear lamps and struts. Check that child transforms follow, fixed panels stay put and closed gaps and reflections return. Repair clipping, duplicate skins, empty cavities or detached parts and repeat.

Match camera pose, focal length and framing to each reference. Align wheel centers and ground contact first. Compare the silhouette at thumbnail scale, then inspect the body lines, lamp outlines and internal light paths at full size. Check the same feature from the adjoining angles. Correct the model and rerender when they disagree. Never alter the reference to fit the model.

For a full build deliver the [editable master and evidence](references/full-vehicle.md#delivery) with the independent photo blueprint. For a focused task show matched evidence of the requested change. Report verified behavior, measured differences and remaining mismatches. Never certify 1:1 fidelity from a single image or score. Keep the Blender master separate from any game export. If exporting, reimport and retest pivots and light behavior. Disclose unsupported shader or driver features.
