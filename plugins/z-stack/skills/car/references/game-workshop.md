# From reference photos to a drivable car

Run these stages in order for a new game vehicle. For a partial job inspect what is already usable, resume at the first missing step and stop at the requested deliverable. A request for a blueprint, a repair or runtime wiring alone does not authorize generation or billing.

## 1. Research the target and generate four complete views

Start with the supplied photos, name, sketch or design brief. Inspect the original images before searching. Research the specific vehicle, generation, year, trim and body style. Prefer manufacturer brochures, technical dimensions, press galleries and independent photographs of matching examples. Look for side profiles, both ends, lamp close-ups, cabin, wheel design and open panels. Save source links, usage constraints and which features each source supports. Never use prohibited imagery. Keep research-only photos out of shipped files.

If the identity is uncertain, report the identifying features and likely matches. Keep the chosen design authoritative. For an original or fictional vehicle use analogues for plausible construction and label inferred areas. Do not replace it with the closest production model.

Generate **four separate full-resolution photorealistic whole-car images** with Image Gen before isolating parts. Use the same independent references, trim, studio, lens, ride height and proportions across the set. Retain the wheels, accessories, entire silhouette and contact patches here.

| Image | Check |
| --- | --- |
| Straight front | Track, grille, lamp spacing, bumper and windshield |
| Straight rear | Hatch outline, rear glass, lamp split and bumper |
| Right profile | Wheel centers, roof arc, shoulder, beltline and rocker |
| 45° three-quarter | Requested corner, otherwise front right. Verify depth, fender volume and lamp wrap |

Match the wheelbase, overhangs, pillar positions, panel count, paint, trim and handed details across all four. Repair inconsistent views before proceeding. Keep the originals and full images for the wheel build and later comparison.

## 2. Prepare a separate body-only set

Make aligned copies for body generation. Remove wheels and tires when building them independently or if they could fuse with the body. Remove roof luggage, loose cargo and confusing accessories that could obscure the silhouette or be mistaken for permanent structures. Retain a permanent rack when appropriate. Preserve the original camera, body height, empty wheel wells, correct arch lips, sill edges and shadows. Check for baked tire shadows, phantom axles and filled arches across the set. Save a list of removed parts and their mounting locations. Never overwrite the complete reference set.

## 3. Create the blueprints before 3D generation

Build actual visual sheets using independent evidence and supplementary Image Gen views where necessary. Use the full images from step 1 for the assembled car. The cleaned inputs serve body generation only. Keep clean photo sheets and annotated overlays separate. Mark inferred details, scale anchors and uncertainty. Supplement the four images for the main skill's nine-view review without changing the four requested deliverables.

- **Exterior and body lines.** Register the whole car around wheel centers and ground plane. Trace silhouette, arch crowns, hood ridges, fender shoulders, beltline, glazing, roof rails, rocker, door gaps and rear quarter into the lamp corners. Mark straight runs, intended crowns, tangent changes and endpoints on both sides of seams. Include front, profile, overhead and oblique checks. Separate actual creases from reflections. Dimension only from supported measurements.
- **Interior.** Include driver-eye and passenger views, front and rear seating, doors open, console, floor, pillars, headliner and cargo area. Add detailed views of dashboard, instrument artwork and sweep, steering column, air vents, seat seams, switches, latches and door trim. Establish material boundaries, sightlines and moving clearances.
- **Headlights.** Use straight, oblique and grazing close-ups unlit and operating. Record lens profile, seal, pocket depth, projector centers, reflectors, guides, indicators and beam pattern. Keep light functions distinct.
- **Rear lights.** Map the lens wrap and seams across body and lid, internal reflector cells, light guides, tail, brake, center stop, turn and reverse states. Check registration closed and which parts move when open.
- **Parts and materials.** Record wheel and tire proportions, mirrors, seals, rails, hinge axes, closure travel, paint and trim samples. Label independently moving pieces. Use the main skill's lighting checks and rear-lamp guide.

Resolve contradictions against the originals before spending credits. The HD model can preserve detail during repair. It cannot supply missing evidence for the blueprint.

## 4. Generate one HD source in Tripo Studio MCP

For a Tripo build, use the Studio subscription route only. Check project permission and the installed integration's actual capabilities and billing before submitting. Keep this owner's API credits untouched. Follow applicable confirmation requirements and the current credit authorization. Never assume approval from a previous job, send private files to a different service, switch to API or CLI billing, or retry a paid job automatically. Reuse an existing matching HD source or completed task where possible.

In Earth Online, follow the checkout's current AGENTS.md on generated bodies. Its owner lifted the hand-built-only rule for new work in December 2026, so a generated body may be used as the starting shape there. Check the generator's licence before a model is shipped or put in Git, and keep private cars private.

Use this preset for permitted generations unless explicitly changed.

| Control | Requested value |
| --- | --- |
| Input | One multi-view vehicle from the four prepared body images |
| Model | H3.5 HD |
| Mesh quality | Ultra |
| Target polygon count | 2,500,000 |
| Texturing | On |
| Texture quality | 8K |
| PBR | On |
| Export | HD master with 8K textures enabled, textured GLB plus available source maps |

Check the angle slots. If the service requires front, back, left and right, generate a true left profile from independent sources and retain the 45° image for validation. Never pass the oblique image as a side profile. If settings are missing, incompatible or unavailable through Studio MCP, name the gap before spending and seek a supported Studio path. Do not silently substitute settings. Record the task ID, confirmed options, billed credits when reported, actual vertex/face/triangle counts and decoded texture dimensions. A requested target is not proof of the output.

## 5. Break the car apart in Blender MCP

**This is the critical modeling step. Complete it before final smoothing, retopology or game export.** Use Blender MCP to inspect the scene and edit a versioned copy. If the connection is missing, establish it or report the limitation. Preserve the untouched HD mesh, UVs and maps in a separate source file. Keep a working high-detail master and a later runtime copy. For a hand-built shell use the same part hierarchy from the start.

1. Verify units, forward/up axes, wheelbase and alignment against the blueprints. Render the untouched import from the matched cameras. Inventory fused components, false seams, dents, duplicated surfaces, missing undersides, asymmetry and texture-only details.
2. Cut actual boundaries along the blueprint panel gaps. Separate each front and rear door, hood, trunk or hatch, hinged glass, fuel flap and removable accessories as applicable. Rebuild missing inner skins, jambs, seals, hinge pockets, engine compartment, engine components and cargo opening. Close exposed cut surfaces. Leave fixed pillars and fixed glass on the shell.
3. Split glazing, window trim, mirrors, handles, bumpers, grille, roof rack, lamp housings, lenses, guides, emitters and reflectors as needed. Parent opening panel trim, moving glass and lid lamps to the correct pivot. Keep body-side optics stationary. Split upholstery, dashboard, steering column, wheel, instrument cluster and door cards into serviceable parts.
4. Restore wheels and tires from the complete references. Build four hub-centered spin assemblies with separate front steering parents. Match tread, sidewalls, rim offset, hub, rotor and caliper. Keep the caliper outside the spinning hierarchy. Check mesh clearance and tire contact at full lock and through suspension travel. Restore permanent accessories from the parts list. Reattach loose cargo only if the target calls for it. Use separate named controls for the steering wheel and every gauge needle.
5. Test the hierarchy with an exploded inspection and isolated motion at closed, intermediate and full travel. Check for stranded fragments, holes, internal intersections, wrong origins, mirrored axes and doubled transforms. Reassemble and compare seams to the blueprint. Preserve a verified checkpoint.

## 6. Repair the high-detail surfaces and character lines

Treat the generated shell as an initial shape. Inspect every panel for swollen areas, dents, ripples, wandering straight edges and uneven curvature. Repair geometry before relying on smooth normals. Never use a blanket smoothing pass on the entire assembled car. Follow [Smooth body panels and keep the body lines](surface.md) for the measured loop, and use the steps below for lines and for panels whose shape is wrong.

1. Overlay the blueprint traces on matched orthographic and oblique views. Check lines through every panel seam and lamp corner. Sample longitudinal and transverse sections at the hood, roof, window surrounds, rails, doors, fenders, rockers and rear quarters. Confirm a discrepancy in another view before changing depth.
2. For a verified straight run, fit a line between supported anchors and measure perpendicular drift along its length. For intentional arcs, fit a fair curve through the reference landmarks and inspect tangent continuity. Preserve designed crowns and sharp breaks. Align adjacent panels against the same guide while retaining the designed gap.
3. Rebuild bad strips or whole patches with controlled edge flow, section curves and support loops. Pin border and feature vertices during local relaxation. Use the original HD mesh selectively to recover correct small shapes and trim. Mask defective regions during projection so bumps cannot return. Recheck adjoining panels, clearances and symmetry.
4. Inspect neutral clay, glossy paint and long moving strip reflections from both directions. Check silhouettes, grazing angles, gap widths and highlight continuity with the same camera and lens before and after. Repeat for the cabin, dash, seats, steering rim and door trim. Fix uneven surfaces even if the texture hides them.
5. Reopen the working master. Re-run the main skill's analyzer, hood and motion checks. If a straight section still wanders or a highlight breaks unexpectedly, return to the affected patch. Record unresolved locations and do not mark the model ready for final retopology.

## 7. Finish the master, retopologize and bake

- Build the lamps and cabin to the detailed blueprints. Evaluate the cabin from the driver's seat and both rows with neutral lighting. Check cushion contour, piping, stitching, leather grain, trim grain direction, vents, switch travel, wheel spokes and door-panel fit. Separate dial print, lens, hub and needles. Calibrate pivot, zero, sign, units and sweep against the numbers. Test minimum, midpoint and maximum independently. Check readable gauges from the seat and maintain brake, signal and closure combinations.
- Retopologize the runtime copy part by part from the corrected master. Preserve panel edges, silhouette, moving seams, pivot transforms and material boundaries. Allocate detail around optics, glass, tire shoulders and cockpit controls. Keep collision proxies simple. Set LOD and triangle budgets from the target game. The generation target is for the source.
- Unwrap finite nondegenerate UV0, inspect checker distortion, padding and texel density, and validate smooth unit normals, bevels and tangents. Preserve or rebake 8K PBR maps for the master. Bake isolated parts with matched cages from the repaired high detail, never from the bumpy source, or the normal map brings the bumps back. Recover intact paint and trim from the HD source. Avoid baking highlights, old dents, door shadows or adjacent parts into maps. Confirm native resolution and disclose upscaling.
- Check base color in sRGB, data maps in linear space, normal orientation and packed channels against the destination. Keep full-resolution sources. Choose runtime compression, mipmaps, streaming and map sizes by measured cost. Reimport the export and repeat line, lamp, joint and UV checks on every LOD.

## 8. Integrate with the target engine

Inspect the destination project before export. Use its material library, texture conventions, vehicle controller, animation system and validation tools. After import inspect the actual in-game materials under neutral daylight, grazing light and night conditions. A good Blender render cannot verify the runtime result.

### Unreal Engine

Use the project's Unreal automotive master materials, Material Instances and native texture assets. Assign separate slots for layered paint, clear coat, bare metal, chrome, glass, lamp lenses, emitters, rubber, leather, plastics and fabric. Tune flake, roughness, clear coat and reflections against the references. Keep rubber and upholstery dielectric. Use metallic response where the substrate warrants it. Check texture color space, normal orientation, mask packing, compression and mip streaming in the project. Verify the imported surfaces in the material editor and on the vehicle in play.

Bind wheel and steering pivots, suspension, opening panels, lamp states and needles through the project's vehicle movement and animation systems. Use Chaos Vehicles and an Animation Blueprint where the project already uses them. Feed the actual vehicle state to independent bindings. Verify in play and in the target build.

### Earth Online

Use Earth Online's existing car pipeline. Keep the native Rust and wgpu material path. Do not introduce an Unreal dependency or a separate vehicle shader.

- Inspect `native/eo-agents/src/automotive.rs` for current material slots and presets, `vehicles.rs` and `library.rs` for cooking and bindings, and `native/eo-render/src/agents_draw.wgsl` for runtime shading. Reuse existing finishes, optical roles and per-car overrides.
- From `native/`, build the checker with `cargo build --release -p eo-agents --example vehicle_presets`. Follow the current workshop instructions in `native/README.md` and use `scripts/assets/earth_vehicle_export.py`. Assign each distinct surface its Earth Online role before export. Export embedded maps, named pivots and extras. Use the engine checker and exporter to validate and write the receipt. Preserve the previous active selection for rollback.
- Use `VehiclePaint` for body panels, `VehicleGlass` or `VehicleGlassTint` for glazing, and separate lens and emitting roles such as `VehicleHeadlampLens` and `VehicleHeadlamp`. Preserve `VehicleTaillamp`, `VehicleBrakeLamp`, `VehicleIndicator` and `VehicleReverse`. Match `VehicleChrome`, `VehicleAlloy`, `VehicleTyre`, `VehicleBrakeDisc`, `VehicleCaliper`, `VehicleLeather` and other current slots to the actual surfaces.
- Test the private preview with `--vehicle-materials` and `--gltf-materials`. Check clear coat, flakes, gloss, glass and lamp states through the existing finish controls. Verify supported wheel finishes with `--wheel-finish --caliper-pbr --rotor-pbr`. Check for missing textures, default white paint, blank dial faces and silent fallback to a different car. Confirm the active ID. Use the normal approved fleet pipeline for eligible shipped cars only.

#### Earth Online workshop rig and telemetry

Keep private exports in the ignored `external/vehicle-workshop` folder or configured workshop root. Preserve provenance and verify the SHA-256 receipt. Never stage private models or textures.

- Inspect native/eo-agents/src/library/local_coupe/{workshop,instruments}.rs. The Estate rig uses DashboardControls with Needle_Speedometer, Needle_RPM, Needle_Fuel and Needle_Temperature, plus SteeringWheel_Rim and Wheel_{FL,FR,RL,RR}_Spin. The exporter checks Seat_FL, Door_FL, Wheel_{FL,FR,RL,RR} and their spin nodes. Preserve hingeAxis, openSign and openLimitRadians on Door_FL. Check the actual seat coordinates, hinge anchors and wheel parents. Reimport to check transforms, hierarchy, axes, rest rotations and inherited part tags. Confirm the active model ID to catch silent fallback.
- In eo-player use the existing fixed physics clock. Read the magnitude of longitudinal speed in the dial's units, engaged gear and final drive, wheel radius, idle, launch slip and engine state. Prefer existing engine telemetry. Where missing, explicitly model fuel burn from engine load and idle, coolant from load, airflow and thermostat. Keep values per car, clamp display ranges, stop fuel consumption and cool on shutdown. Document persistence and empty-tank behavior.
- In eo-app bind the controlled car's readings and actual steering rack to the rig. Read each wheel's rotation and steering from physics. Match axle positions, track and tire radius to the asset. Preserve distinct front angles and stationary rear steering. Apply spin about the hub before steering. In eo-render upload rigid transforms relative to the baked rest pose through the existing palette. Preserve closures and materials. Check for shared poses if multiple copies can spawn.
- The Estate uses 120 mph, 8,000 RPM, a 75 L tank, a 90 °C operating midpoint, a 264° sweep and a 10.5 steering ratio. Check actual dial tick alignment before reuse. Keep driver-seat metadata available even with entry animations disabled. Verify road visibility and all four needles through steering travel before changing the camera or wheel dimensions.

#### Earth Online checks

From native/ with the private asset installed, use these focused checks when present. Verify that the asset-dependent tests actually exercised the rig.

```sh
export EO_VEHICLE_WORKSHOP_ROOT="${EO_VEHICLE_WORKSHOP_ROOT:-$PWD/../external/vehicle-workshop}"
cargo build --release
cargo test --release -p eo-player --lib workshop_instruments
cargo test --release -p eo-agents automotive_workshop_export -- --nocapture
cargo test --release -p eo-app --bin eo-app workshop -- --nocapture
cargo test --release -p eo-render --test integration workshop_instruments_move_independently_on_gpu -- --nocapture
```

For a matched capture pair run each side from a fresh process with a new output directory. Inspect the actual images.

```sh
out=$(mktemp -d)
for mode in workshop-instruments no-workshop-instruments; do
  ./target/release/eo-app --play --bench --vehicle local-coupe --vehicle-workshop \
    --vehicle-materials --gltf-materials --workshop-cockpit "--$mode" \
    --segments drive_player --frames 91 --capture --capture-every 45 --out "$out/$mode"
done
```

Check F5 cockpit/chase in the workshop.

## 9. Verify the finished vehicle in game

Match its materials to a real photo first with [the live matching loop](live-match.md).

For either engine, use actual vehicle telemetry. Test the four dials independently and together with steering and wheel motion. Verify the speedometer's units, RPM through gear changes, fuel burn and coolant warm-up against recorded values. Confirm each wheel spins independently and only the intended axle steers. Check start, idle, acceleration, shifts, braking, reverse, turning, exit and reentry. Compare live values to angles and rendered pixels. Use longer fixed-step tests for fuel and temperature. Check steering direction and wheel contact from outside. Run applicable project gates. Separate player-step timings from whole-frame performance and report failed or unrun checks. Deliver editable source, runtime location, launch controls, matched evidence and limitations within the approved scope.
