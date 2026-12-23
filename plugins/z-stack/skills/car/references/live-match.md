# Match the materials to the photo in the running game

Do this last, after the body passes its surface check. Good paint makes a bumpy body look worse.

A Blender render does not prove the game. Match the car in the game itself, where the light, reflections and exposure are the ones the player sees.

1. **Set up one fair comparison.** Pick a real photo of the target with a known kind of light: clear midday, overcast or night under lamps. Place the car in the game at the same angle and focal length, with the sun on the same side. Capture it. Keep the camera, place, time and weather fixed for every later capture.
2. **Find what the game lets you change.** List the live fields through its tools. Change them there: colour, roughness, metal, flakes, clear coat, glass tint and reflectance, lamp levels, dirt. If a field needs a restart or a rebuild, say so, and batch those changes.
3. **Compare one thing at a time, in this order.** Overall brightness against the road beside the car, then paint colour, then how sharp and how bright the reflection is, then flakes up close, then glass, tyres, trim, lamps, dirt. Use the ratio to the sunlit road in the same picture, because the photo's exposure is unknown.
4. **Change the cause.** Dull paint is usually a weak reflection and not the wrong colour. Do not add fake light, brighten the paint past what real paint reflects, or tune one value to hide another.
5. **Capture, compare, adjust.** Two or three values per round. Undo a change that did not help. Stop when a person cannot name the difference, or when what is left is not a material: then report which engine feature is missing.
6. **Check it elsewhere.** Same car in shade, at night and in the wet, beside two other cars. A match that works in one light is not a material.
7. **Save it.** Write the values to the car's material records with the photo or source for each one, reload the game once and confirm that it looks the same. Report the frame time with and without the features you turned on.

## Realistic starting points

| Part | What to expect |
| --- | --- |
| Paint | Non-metal clear coat over the colour. The flakes sit under the coat and show only close up |
| Windscreen, front side glass | Fairly clear, about 70 to 75 % of light through |
| Glass behind the front doors | Often dark on SUVs and vans. Check the photo |
| Tyres and seals | Rough, dark grey and never pure black |
| Chrome and alloy | True metal. Their colour is mostly what they reflect |

## Earth Online

Use the `earth-performance` tools: read `earth_features` for the live fields and `earth_apply` to change them, with the latest revision. Read what is there before you promise a live edit: as of December 2026, look settings preview live but a part's own colour, roughness and metal still needed a game restart, and the engine was being changed to remove that. Only one session may run the game or a GPU test at a time, so ask for the slot first. Captures from the game's own play settings are the only ones that count.
