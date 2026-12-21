# Light and matching the reference

## The studio

```bash
blender -b model.blend --python-exit-code 1 --python weapon_studio.py -- --root rifle --save rifle.blend
```

It adds a charcoal sweep and light cards sized to the weapon, and four cameras on frames 1 to 4: side, rear three-quarter, first person, far
side. Each frame turns on its own backdrop and lights. The cards light the weapon only, and the sweep's brightness is solved for every camera, so
the backdrop looks the same from each angle.

For your own setup, import it and call `card(name, position, target, width, height, strength, soft_edges)`. Positions are offsets from the weapon's
centre in metres on a 0.88 m rifle and scale with the weapon. `only=[object]` lights a single part.

What each kind of light does on polished metal:

| Light | Effect |
| --- | --- |
| Large dim panel in front | the flats' base tone. Its gradient becomes their gradient |
| Bright narrow strips beside it | crisp lines on edges, ribs and barrels |
| Overhead bank with a hot core | sheen on the top, a thin line on every upper edge |
| Cards beyond both ends | glints on the muzzle, the butt, and curved spines |
| Weak card from behind | separates the outline from the dark backdrop |

## When the metal looks wrong, measure where it looks

A flat, dark or muddy part mirrors something dark. Do not raise the exposure, and do not change the material. Find the direction:

```bash
blender -b rifle.blend --python-exit-code 1 --python weapon_blender.py -- reflect --root rifle --frame 1 --size 1774x887 --out reflect.npz
python3 match_reference.py directions reference.png side.png --mirror reflect.npz --box 690 390 1010 740
```

The table groups pixels by the direction they mirror and gives the reference's and the render's brightness for each group. It ends with the
directions that lack light. Put a card there. If other parts already look right, limit it with `only=`.

`match_reference.py tones` compares named boxes. Record its output before and after each change, and keep the change only if the
worst region improved without spoiling another. The two pictures must share their framing: set the side camera to the
reference's, then check a sheet.

### Solving the front panel

For a close match, the big panel's pattern can be computed rather than guessed. This worked on the golden AK-47:

1. Render the side view with the panel, and again with it black. The difference is what the panel gives each pixel.
2. Render the panel alone with its own coordinates as colour, on white metal. Each pixel then says which spot of the panel it mirrors.
3. For each spot, take the ratio between what the reference shows and what the render has, averaged in log space over the pixels that see it.
4. Multiply the panel by it, blur, and repeat about five times. Blur strongly, so the result is a believable soft light and not a projected photo.

Fit the backdrop first. Otherwise its light is counted as the panel's.

## Mistakes that cost time

- **Grey patches or a line on the floor.** The floor mirrors the light cards. Limit its reflection to about 0.5 m round the contact point and make
  cards invisible from behind. `weapon_studio.py` does both.
- **Blood-red gaps between gold parts.** Deep reflections of gold in gold. Keep glossy bounces at 3.
- **A light or camera that ignores your change.** `hide_render` is keyed per frame and cameras are bound to markers. Change the keys, or clear them before
  experimenting.
- **A backdrop fit that no longer matches.** It belongs to one camera and one floor mesh. Run the fit again after changing either.
- **Judging crops only.** The crop improved, and the full frame had a bright patch in the corner. Always look at the whole picture too.
- **Judging one view.** A light added for the side view can flood the first-person view. Render all of them after the last change.
- **Chasing the last few percent.** A reference is often generated or retouched and may not be physically consistent. When a change helps one
  region and hurts another twice in a row, stop and report the difference.

## First-person view

The camera sits above and behind the rear sight, 30 to 40 mm lens. It shows the top cover, the sights and the back of the receiver, which the
side view hides. Check that the sights line up, that the near parts hold up at that distance, and that the top has something to mirror.
