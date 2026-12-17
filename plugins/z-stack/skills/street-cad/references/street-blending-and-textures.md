# Street Blending Geometry & 4K PBR Street Surface Texture Reference

Use this reference during **Stage 2 (Blending & Texture Audit)** and **Stage 3 (Sheets 2 & 5)** so every CAD blueprint explicitly specifies **how adjacent streets, sidewalks, curbs, bridges, and special zones physically meet**, plus the exact **micro-details and 4K PBR material parameters** that make real urban streets look real instead of flat untextured polygons.

---

## 1. Street-to-Street & Surface Blending Engineering Rules

Most 3D cities look "fake" at the **seams** — where two roads, a bridge and an intersection, a brick sidewalk and a concrete corner, or a retaining wall and a frontage lane meet. Every CAD blueprint MUST explicitly specify and dimension all 8 seam types that occur in the corridor:

### 1.1 Longitudinal Roadway & Bridge-to-Intersection Joins
- **Unified Material Zones:** Never split a single continuous bridge deck or carriageway into mismatched 2-tone patchwork strips between center and outer lanes. Keep one continuous material across the full curb-to-curb width (e.g., light-warm weathered concrete bridge deck `#92918a` across all lanes).
- **Flush Transverse Expansion Joints (`0.0 mm` step):** Where a concrete bridge deck meets dark-charcoal asphalt intersections (`#3a3e44`), define exact joint coordinates (`z = ±L/2`) with a flush `0.08–0.12 m` steel/elastomeric expansion joint strip. **Zero vertical drop or lip** between the bridge approach and the intersection pavement.
- **Grade Transitions & Vertical Curves:** Sample elevation smoothly across intersection crowns and bridge approaches so vehicle axles never visibly snap or sink across the seam. Never let a lower grade-separated median or wall sample the upper bridge deck's height!

### 1.2 Four-Corner Sidewalk Blending & Curved Aprons
- **Curved Curb Returns (`R = 2.0–3.5 m`, never 90° dead-end squares):** Real urban corners turn smoothly via circular or compound curb-return arcs. Document the exact radius `R` for every corner (smaller `R = 2.0–2.5 m` for pedestrian-priority / transit corners; larger `R = 3.0–4.5 m` for truck/bus turns).
- **Paving-to-Paving Transition Header:** Where decorative corridor/bridge pavers (e.g., dark charcoal running-bond brick `#5c5d5a`) meet standard neighborhood scored concrete sidewalks (`#b8b6ae`), terminate the pavers cleanly against a straight or curved scored-concrete apron band (`0.8–2.5 m` wide) — never let jagged brick triangles bleed into asphalt or terminate mid-air.
- **ADA Curb Ramps & Tactile Domes:**
  - Place flush yellow (or municipal-standard) truncated-dome detectable warning pads (`~0.91 m` deep × `1.2–1.8 m` wide) strictly **inside** the curved sidewalk apron, recessed flush to grade (`0 mm` overhang).
  - Aim every ramp **dead-center** into its receiving crosswalk.
  - **Anti-protrusion check:** Never stamp fixed-width yellow ramp rectangles across an outer curved corner without clipping to the actual curb polygon — otherwise yellow squares spill into the asphalt crosswalk!
- **Aligned Crosswalks:** Align continental zebra bars (`0.60 m` wide bars, `0.60 m` gaps, `3.0 m` bar length) or yellow school-zone crosswalks cleanly to the bridge/apron tips and stop bars (with a `1.2–2.0 m` setback from the crosswalk edge).

### 1.3 Curb, Gutter, Drainage & Colored Curb Stack
Document the exact lateral cross-section from building face to street centerline:
1. **Building Frontage Zone (`0.45–0.90 m`):** Storefront steps, recessed doorways, café tables, A-frame boards, base plinth grime.
2. **Pedestrian Clear Throughway (`>= 1.83 m` / `6 ft` min):** Unobstructed walking path — zero tree trunks, bike racks, meters, or sign posts!
3. **Furnishing & Tree Zone (`0.90–1.50 m`):** Street trees inside flush cast-iron grates (`3×3` to `4×6 ft`), parking meters (`0.45 m` back from curb), galvanized inverted-U bike rack rows (`0.90 m o.c.`), transit shelters, benches, Bigbelly trash bins, fire hydrants, streetlights, and utility poles.
4. **Curb Top & Face (`0.15–0.20 m` wide × `0.15 m` tall):** Painted in official municipal curb colors where regulated (e.g., SFMTA: bare concrete Grey = general, **Red** = no stopping / bus stop / hydrant, **Yellow** = commercial loading, **Green** = 10–30 min retail, **Blue** = ADA accessible, **White** = passenger loading) with scuffed top-edge wear showing concrete underneath.
5. **Flush Gutter Pan & Catch Basins (`0.30–0.45 m`):** Slightly darker damp concrete strip along the curb base carrying storm-drain catch-basin iron grates at low points and upstream of crosswalks.

### 1.4 Transit Lanes, Mixing Zones, Bus Pads & Bus Bulbs
- **Red Transit-Only Lanes (`#a8443e` terracotta red):** Run continuously along the designated transit lane width, **probed/clamped cleanly inside the real carriageway curb bounds** so sloped or curved streets never drop quads when an outer corner touches the sidewalk!
- **Mixing Zones (Turn Merges):** Transition solid white lane borders to dashed red/white checkered or dashed white merge stripes `15–30 m` ahead of right-turn intersections so turning cars blend legally across the transit lane.
- **Poured-Concrete Bus Pads (`#c4c2ba`):** At heavy bus stops, embed pale jointed concrete slabs flush inside the asphalt bus lane (`20–30 m` long × `3.0–3.4 m` wide) — real cities pour concrete here because heavy buses rut hot asphalt. Add subtle dark diesel/oil streaks at rear-axle dwell spots.
- **Bus Bulbs (Curb Extensions):** Where sidewalks bulge out to meet the bus lane, document the exact bulb taper curves and decorative brick/concrete curb-edge coping (snapped flush to the actual curb edge, never floating mid-sidewalk around sign posts!).

### 1.5 Bike Infrastructure Blending
- **Green Class II Bike Lanes & Intersection Bike Boxes:** Dedicated `1.5–1.8 m` lanes marked with solid/dashed white buffers + weathered CFR 23-655 green conflict paint (`#2ace70` weathered) expanding into a full-width **green bike box** behind the crosswalk / ahead of the motor-vehicle stop bar at major intersections.
- **Class III Shared Bike Sharrows:** White double-chevron + bicycle stencils centered in shared outer/through lanes where lane width does not fit a separate green lane.
- **Exclusion Enforcement:** Strictly prohibit parked cars (`kerb_stalls` & static parked vehicles) inside green Class II bike lanes, transit-only lanes, bus stops, and crosswalk daylighting zones (`>= 6.0 m` upstream of crosswalks).
- **Bike Rack Rows & Bike-Share Docks:** Sidewalk inverted-U staples spaced `0.90 m o.c.` inside the furnishing zone; large GBFS bike-share dock rows (e.g., 19–35 docks) verified against existing street trees and hydrants so zero trunks punch through dock rails!

### 1.6 Grade-Separated Walls, Trench Dividers & Planters
- **True Structural Thickness:** Measure retaining-wall dividers directly off aerial orthophotos + vlog frames (often slim `1.5–1.8 m` concrete walls + `0.5 m` recessed shrub planter troughs + `1.1–1.2 m` guardrails — NEVER guess oversized `4–5 m` promenades that squeeze adjacent frontage lanes!).
- **Dual-Grade Seating:** Verify the retaining wall seals cleanly at **both** the lower depressed roadway curb AND the upper frontage curb with zero air gaps, and exclude pedestrian spawns and tall street trees from narrow retaining-wall dividers!

### 1.7 Courtyard / Park-to-Sidewalk Blending & Zero Terrain Z-Fighting
- Never float thin ground-cover quads (`+1–2 cm`) over curved/tessellated terrain — they will Z-fight into jagged shards!
- Build courtyards, plazas, and landscaped beds as **coherent raised/levelled architectural podium slabs** (`+0.12–0.25 m` above max local terrain sample) with downward concrete retaining skirts (`-0.50 m` into terrain) and distinct elevated garden curbs (`+0.12 m`) separating `:brick` paving from `:grass` turf beds.

### 1.8 Driveways, Curb Cuts & Underground Garage Entrances
- Document depressed apron wings (`1:10` side flares), continuous sidewalk scoring or cross-slope across driveways, recessed concrete garage throats, ribbed/paneled sectional garage doors, safety piers, and high-contrast illuminated vertical/header signage (`PARK` / `ENTER`).

---

## 2. Street Details & 4K PBR Texture Specification Table

Every surface in Sheet 2 & Sheet 5 MUST carry calibrated physical PBR ranges (linear dielectric albedo `0.03–0.85`; never flat chalk whites `> 0.85`, crushed blacks `< 0.03`, or plastic unweathered paint):

| Surface / Detail | Reference sRGB / Hex | Dry Roughness | Wet Roughness | Normal, Micro-Detail & Real-World Aging Signatures |
|---|---|---|---|---|
| **Weathered Asphalt Roadway** | `#3a3e44` (aged dark charcoal) | `0.62–0.84` (tire tracks smoother `0.55`) | `0.10–0.28` (puddle sheets `0.06`, rough crests `0.32`) | Coarse `4K` mineral stone aggregate, meandering glossy black tar-sealed alligator cracks, darker rubber wheel-track ruts, stop-bar oil drips, subtle utility-trench cut patches, damp gutter seams. |
| **Weathered Concrete Bridge Deck** | `#92918a` (warm neutral grey) | `0.68–0.88` | `0.18–0.36` | Fine transverse broom/tining grooves, light rubber tire darkening in wheel paths, crisp flush steel expansion-joint plates + black elastomeric sealant beads at bridge ends. |
| **Dark Running-Bond Brick Pavers** | `#5c5d5a` (charcoal slate brick) | `0.68–0.86` | `0.20–0.38` | Rectangular running-bond interlocking masonry (`~20 × 10 cm`), recessed dark grit-filled mortar joints, subtle per-brick hue/value/roughness variance, **anisotropic per-axis AA** so grazing angles never moiré-shimmer! |
| **Clay / Bus-Bulb Red Brick** | `#6b4238` – `#7a483c` (weathered terracotta) | `0.72–0.88` | `0.24–0.42` | Calibrated matte clay masonry with mortar joints & per-brick tonal variation — **never flat oversaturated orange!** |
| **Scored Concrete Sidewalk** | `#b8b6ae` (pale warm concrete) | `0.72–0.90` | `0.22–0.40` | `0.9–1.2 m` expansion score lines, fine broom grain, subtle chewing-gum specks, dark grime/water-drip bands near building plinths, tree grates, and trash bins. |
| **Poured-Concrete Bus Pad** | `#c4c2ba` (pale jointed slab) | `0.70–0.88` | `0.20–0.38` | Large panel control joints, heavy dark tire scrub & rear-axle diesel/oil drip staining inside bus dwell zone. |
| **Thermoplastic / Epoxy Red Bus Lane** | `#a8443e` (SFMTA terracotta red) | `0.56–0.76` | `0.28–0.42` | **Never a flat sticker!** Asphalt aggregate normal bleed-through, anti-skid quartz grit, dark wheel-track scuffing & chipped paint edges, pebbled wet-night specular breakup. |
| **Epoxy Green Bike Lane / Bike Box** | `#2e9e5c` – `#38ad68` (weathered CFR green) | `0.58–0.78` | `0.28–0.44` | Anti-skid silica grit, asphalt normal bleed-through, slight faded wear along tire-crossing zones near driveways & mixing zones. |
| **White / Yellow Road Markings** | `#dcdad2` / `#d4a82a` | `0.52–0.72` | `0.24–0.38` | Retroreflective glass-bead sparkle in headlights, micro-cracking & tire wear gaps across wheel tracks (never pristine laser-white bars!). |
| **Board-Formed Retaining Wall & Fascia** | `#8e8a80` (warm poured concrete) | `0.72–0.94` | `0.36–0.72` (streaks `0.36`, damp faces `0.58`) | Subtle `1.22 m` formwork panel seams, tie-rod dimples, faint vertical rain-drip water streaks below coping & railings. **CRITICAL:** Keep normal strength calm & wet roughness `>= 0.36` on vertical concrete walls so wet-night renders NEVER explode into high-contrast gravel TV-static! |
| **Planter Trough Soil / Bark Mulch** | `#332920` (dark shredded mulch) | `0.84–0.98` | `0.62–0.82` | Shredded dark wood-chip/bark micro-AO & normal bump + **dense continuous evergreen shrub coverage** (`70–90%` fill so troughs never read as flat brown plastic!). |
| **Curb Paint (6 Municipal Colors)** | Calibrated matte enamel (never neon) | `0.55–0.78` | `0.26–0.44` | Heavy scuffing & chipped concrete show-through along the upper curb bullnose from tires and footwear. |
| **Street Hardware & Catenary Wires** | Iron `#3b3f44`, Galv `#969b9e`, Copper `#2e3230` | Metal `0.22–0.48`, painted `0.38–0.58` | `0.14–0.34` | Flush cast-iron manholes & tree grates (`metallic 0.85`), galvanized inverted-U bike racks (`0.9 m o.c.`), color-capped parking meters (cap enamel tinted, steel post untinted), weathered/oxidized signs (bare aluminum edge scratches + bolt rust drips), and **authentic thin `~1.0–1.5 cm` overhead trolley/catenary wire gauge** (never thick black beams!). |
