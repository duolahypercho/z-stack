# Rear combination lamps in Blender

Build the lamp with emission off. In a quarter view, you should be able to point to the reflection on the cover, the dark depth behind the rim, and the individual optics below it. When the lights come on, each zone should still have a readable edge.

## Read the Lagoon example

These are matched Cycles renders of the Lagoon CH–05 Blender master. Open each at full size. Use them to learn construction and diagnosis only. Establish the new car's shape, layout and timing from its own independent references. Never use these renders to generate or complete a photo blueprint.

| Unlit | Tail | Tail and brake |
| --- | --- | --- |
| ![Dark red cells, silver band and a continuous cover reflection](lagoon/off.jpg) | ![Upper guides and the curved outer guide glow between dark borders](lagoon/tail.jpg) | ![Three rows of cells light up and the curved guide intensifies](lagoon/brake.jpg) |
| Follow the softbox reflection across the clear band. The red still has depth. | Look for fine ribs inside the red strips. The cells below the silver band stay dark. | The upper strip keeps its level. The lower guide brightens and the individual brake emitters become visible. |

## Fit the lamp to the body

1. Trace the perimeter, panel cut, guide centerlines, clear bands and dark gaps on straight and rear-quarter photos. Use a grazing view to see how far the tip reaches around the side. Identify which parts move from open-lid evidence. Mark hidden geometry as inferred.
2. Fit one continuous curved surface through the rear and quarter-panel sections. Use it to shape both the sheet-metal opening and the lamp. Cut out the paint under the lamp. Carry the shoulder smoothly past its ends. Sweep a strip reflection around the corner to find kinks.
3. Set the lens outlines on either side of the real panel gap. Give each side its own housing, walls, gasket, lens, rim and optics. At the closed seam match guide height, width and tangent while leaving two finished ends. On Lagoon the inner unit moves with the liftgate, the outer unit stays on the quarter panel, and the high stop follows the gate. Keep the whole optical stack with its mounting panel.
4. Sample each layer from that curved surface. Offset along a smoothly turning outward direction from rearward to sideward. A constant world-axis offset collapses the separation around the corner. Check sections through the seam, guide bend and outer tip.

## Build from the housing outward

Lagoon's example depths are local design offsets in millimetres from the curved lamp surface. Positive offsets point outward. Fit new values to the available pocket and references. The dimensions illustrate this design. They are not factory measurements.

| Layer | Lagoon example | How to build it |
| --- | --- | --- |
| Shell and seal | Housing −33, bowl −26 | Seat a deep burgundy tray behind a smoked bezel. Close its sides and ends with dark returns. Add a rubber seal at the body, a shadow groove and narrow stepped rims. |
| Upper running light | Cove −18, pipe −11 | Sink a broad, flat red guide into a darker channel. Add shallow facets across its face and two narrow, brighter strips just inside the edges. Leave a visible dark margin. |
| Clear band | Well −15, cells −14, diffuser near −7 | Back the cells with dark nickel and bright reflector edges. Add a lightly fluted, clear diffuser in front. On Lagoon the outer band flashes amber and the inner band lights white in reverse. |
| Brake array | Cups −22, emitters near −13, front prisms near −12 | Step three rows of 4, 5 and 6 cups into separate recesses. Center a small emitter in each cup. Keep the return faces darker. Divide the rows with opaque ribs and cover each row with clear pillow optics. |
| Curved tail and stop guide | Bowl −19, cradle −15, face −9 | Sweep a flat ribbon along two straight sections joined by a tangent arc. Offset both edges from the same centerline. Carry parallel grooves and fine bright edge strips through the turn. Check for pinching at the inner radius. |
| Outer cover | About +4 at the face, +6 at the crown | Bow a smooth shield across the stack and roll it down into its own weld rim. Keep the shield non-emissive. Check that it clears the prisms and catches a moving highlight. |

**Make the facets catch light.** Map each cell's four corners to the curved insert. Raise a slightly off-center fifth point toward the lens and connect each edge to it with a triangle. Keep those four faces flat shaded and the cover smooth. Lagoon uses about 1.3 mm of relief on the upper guide and 2.6 mm on the signal facets. Vary the peak position slightly in a repeatable pattern. Reverse the winding on a mirrored side when needed. Inspect from both sides for missing faces, intersections and flicker.

**Keep the red inside.** Lagoon gets most of its color from the passive acetate, reflector and illuminated guides. In Cycles its single outer skin mixes a lightly tinted Transparent BSDF (linear RGB 0.988, 0.928, 0.935) with a nearly neutral glossy reflection (roughness 0.052). Connect Fresnel at IOR 1.55 to the Mix Shader factor, transparency first and reflection second. The internal clear diffuser uses roughness 0.15. This is an artistic approximation. Test it unlit with a broad softbox before tuning emission. A saturated glowing cover hides the cavities, especially under braking.

## Wire the zones

For a fresh rig, import [vehicle.py](../scripts/vehicle.py) from the skill scripts directory. Supply a vehicle root and a dictionary of **separate, free Principled Emission Strength sockets** keyed as below. Set emission colors on the corresponding materials first. Keep existing rigs and animation intact when repairing a car. The values reproduce selected Lagoon Blender controls and have no photometric units.

```python
import vehicle

def bind_lagoon_example(root, sockets):
    vehicle.lamp(root, sockets["upper"], {"Tail lights": 0.66})
    vehicle.lamp(root, sockets["bend"], {"Tail lights": 0.69, "Brake": 2.42})
    vehicle.lamp(root, sockets["brake_led"], {"Brake": 3.55})
    vehicle.lamp(root, sockets["high_stop"], {"Brake": 3.75})
    vehicle.lamp(root, sockets["reverse"], {"Reverse": 5.2})
    for side in ("L", "R"):
        vehicle.lamp(root, sockets[side],
                     {"Indicator " + side: 3.28, "Hazards": 3.28}, flash=True)
```

The helper takes the brighter active level on a shared guide. Tail plus brake therefore gives 2.42 on the bend. Keep the dimmer cup faces and brighter edge filaments on separate sockets if modeled. Use distinct left and right materials so one signal can flash alone. Keep passive bumper reflectors unpowered. For a shared stop/turn emitter, derive priority from the target's observed behavior and implement it explicitly. The example assumes separate amber signals.

## Check the saved lamp and the export

- Reopen the master. Lock camera, exposure, color transform and light rig. Inspect both sides unlit, with tail alone, brake alone and tail plus brake. Capture the same macro and a full rear view that includes the center stop. Disable bloom while diagnosing. If the guide looks like a glowing tube, check its flat face, dark cradle and edge strips first.
- Test reverse alone, each turn signal, hazards and brake plus a turn. With the example helper, sample frames 5 and 16 at 24 fps. The amber zones flash together on hazards and go dark between pulses. Braking stays steady through both phases. Check reverse spill on the ground and leaks into the cabin.
- Inspect the shut gap along its length. Crack the lid open, exercise the full sweep and close it again. Watch the end walls and seals at grazing angles. Check for intersections with the fixed lens and for loose emitters or trim. Recheck the guide endpoints on closing.
- For game delivery, reimport each level of detail. Verify finite, non-collapsed UVs, outward normals, material assignments and panel parents. Inspect in the actual renderer at close range and driving distance. Preserve the dark gaps and distinct lit zones when simplifying fine ribs. Blender drivers and the Fresnel node graph need an explicit runtime mapping.

**Earth Online example.** In the Lagoon Studio car exporter, the guides use `VehicleTaillamp`, separate brake cells and the high stop use `VehicleBrakeLamp`, and the clear bands use `VehicleIndicator` and `VehicleReverse`. Keep the red shell passive (`VehicleGarnet`) and the outer shield nearly clear (`VehicleTaillampLens`). If the entire cover lights up, check the exported tint and the shared shader's lens fill. The game can brighten both tail guides on braking, while the Blender example keeps the upper guide steady. Check each independently and disclose differences.
