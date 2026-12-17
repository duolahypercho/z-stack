---
name: street-cad
description: >-
  Usage: /z-stack:street-cad [--spot <lat,lon|street,city>] [--corridor <meters>]
  [--vlogs <auto|off|urls...>] [--refs <paths...>] [--sheets <all|1-6>]
  [--build <off|ask|native|swarm>] [--rounds <N>] [<target street, intersection, bridge, or plaza>].
  Survey-grade 6-sheet, 7-layer Architectural & Civil Engineering CAD Blueprint workflow for 3D
  cities, games, and real-world urban corridors before touching product code. Harvests maximum
  real-world reference evidence strictly out-of-repo (public-domain USGS NAIP / open aerial
  orthophotos, YouTube walking/driving/transit 4K vlogs with targeted timestamp frame extraction,
  Wikimedia Commons & KartaView CC-BY-SA eye-level & storefront photos, user screenshots,
  OpenStreetMap geometry, municipal GIS inventories for street trees/parking meters/bike racks,
  and GBFS bike-share feeds — strictly zero Google Maps/Earth/Street View). Documents every detail
  of how adjacent streets, bridges, intersections, curbs, curved aprons, ADA ramps, crosswalks,
  bus bulbs, bike boxes, driveways, and grade-separated walls blend seamlessly together, plus full
  street micro-details and 4K PBR material/texture/wear specs, traffic flows, named buildings and
  rooftops (R1-R8), photometric lighting (L1-L5), surveyed trees/trays & grass truth, public art &
  furniture, parking stalls/curb colors, bike lanes/rows, and a real storefront reference board.
  Generates 2x-supersampled anti-aliased CAD blueprint sheets, enforces a visual zero-clipping
  self-inspection gate, presents the blueprint for approval, and optionally hands off to an
  engine-first native implementation (or /swarm) with multi-round 1080p visual verification. Use
  for /z-stack:street-cad, /street-cad, "create a CAD blueprint", "street blueprint", "street CAD",
  "blueprint compared to real life", "how the streets blend together", "map out the entire street",
  or whenever an urban street/corridor needs true 1:1 real-world planning before coding.
---

# z-stack:street-cad

**Survey first, draft the full 1:1 multi-layer CAD blueprint, visually verify every sheet, get owner approval — then build natively with the game engine.** Never guess street widths, pavement colors, sidewalk blending, building facades, roofs, trees, parking meters, bike lanes, or storefront craft from memory.

```text
/z-stack:street-cad --spot "37.784367,-122.432937" "Fillmore Bridge & Geary Blvd"
/z-stack:street-cad --spot "Market & Powell, San Francisco" --corridor 340 --vlogs auto
/z-stack:street-cad --vlogs "https://youtu.be/..." --refs ./my-corner.jpg "Chinatown Gate"
/z-stack:street-cad --sheets 1,2,5,6 --build off "Lombard & Hyde street blending"
/z-stack:street-cad --build swarm --rounds 2 "Full corridor blueprint -> native engine build"
```

| Flag | Default | Behavior |
|---|---|---|
| `--spot` | `auto` | Anchor `lat,lon` (or street + city name); auto-extracted from engine scene/camera config if present. |
| `--corridor` | `300` | Longitudinal corridor extent in meters (e.g., `120` for one intersection, `300–400` for a 3-block street corridor). |
| `--vlogs` | `auto` | `auto` (search YouTube walking/driving/transit 4K vlogs + harvest timestamped frames via `scripts/harvest_vlogs.py`), `off`, or comma-separated YouTube URLs / local video paths. |
| `--refs` | none | Optional comma-separated user-supplied photos, screenshots, or architectural drawings to include on reference boards. |
| `--sheets` | `all` | Which of the 6 CAD sheets to render (`all` or subset like `1,2,5,6`). |
| `--build` | `ask` | `off` (blueprint artifact only, zero product code edits), `ask` (present blueprint & wait for approval before coding — recommended default), `native` (proceed after approval using native engine systems), `swarm` (hand off to disjoint native-engine `/swarm` builders + verifier). |
| `--rounds` | `2` | Visual critique-and-refinement rounds when `--build` executes. |

Read the bundled references as you reach each stage:
- [references/street-blending-and-textures.md](references/street-blending-and-textures.md) — exact civil geometry rules for how streets, bridges, curbs, curved aprons, ADA ramps, crosswalks, bus bulbs, bike boxes, retaining walls, and driveways blend seamlessly together, plus calibrated 4K PBR texture/albedo/roughness/wear specs for every urban surface.
- [references/sheet-templates.md](references/sheet-templates.md) — full layout, typography, 2× supersampling, layer color tokens, overlap QA checklist, and Markdown Blueprint Artifact + Engine-First Handoff templates for all 6 sheets.

Companion scripts (all Python 3, save all downloads strictly **outside** the git repo):
- `scripts/harvest_vlogs.py` — searches YouTube for 4K walking/driving/bus/night vlogs of the exact location, scans chapters & auto-captions to pinpoint exact street timestamps, clips only the target segment (`yt-dlp --download-sections`), extracts crisp reference frames (`ffmpeg`), and builds an annotated contact sheet + `manifest.json`.
- `scripts/fetch_site_data.py` — pulls public-domain USGS NAIP aerial orthophotos (tight + full corridor), OpenStreetMap Overpass vector geometry, municipal GIS inventories (trees, parking meters, curb colors, bike racks, bikeways), GBFS bike-share docks, and filtered exterior Wikimedia Commons / KartaView CC-BY-SA photos into one unified local meter coordinate frame.
- `scripts/cad_kit.py` — reusable 2× supersampled Pillow CAD drafting toolkit (local-meter projector, metric grid, centered multiline `draw_label_pill` with automatic scale-aware padding, leader callouts, directional flow arrows, hatched medians, continental crosswalks, curved aprons, material swatch tables, storefront photo boards, and bounding-box label overlap detector).

---

## Stage 0 — House Rules, Provenance Lock & Local Architectural Frame

1. **Read repository rules first:** `AGENTS.md`, `CLAUDE.md`, street-standards registries (e.g., CA MUTCD / Caltrans / SF Better Streets / Tokyo / Amsterdam), material/4K PBR rules, kill-switch conventions (`--no-<feature>`), build-once caching rules, and frame-time budgets. **House rules always outrank skill defaults.**
2. **Hard provenance guardrail:**
   - **NEVER** use Google Maps, Google Earth, Google Street View, or their tiles/imagery as a data or photo source.
   - Store **all** downloaded aerials, vlog frames, street photos, GIS dumps, and contact sheets strictly **outside** the git repository (under `<artifact-dir>/scratch/street-cad/<slug>/` or `/tmp/street-cad/<slug>/`). Never commit third-party screenshots, video frames, or photos into tracked repo folders.
   - Always record source URL, license, and timestamp/attribution in `manifest.json`.
3. **Establish ONE Local Architectural Coordinate Frame (`site_frame.json`):**
   - Pick an origin `(ox, oz)` at the primary intersection / hero center and align local `+X` (East / along main corridor) and `+Z` (South / perpendicular cross street) to the corridor's true tangent/normal axes.
   - Project **every** external dataset (OSM ways, building polygons, municipal trees, parking meters, bike racks, bike-share stations, engine coordinates) into this exact `(lx, lz)` meter frame so all 6 CAD sheets align 1:1 to the centimeter!

---

## Stage 1 — Maximum Real-World Reference & YouTube Vlog Harvesting

Gather **all five complementary reference modalities** before drawing a single CAD line. Never rely on aerials alone (aerials miss facade brick colors, awnings, curb heights, underpasses, and micro-wear), and never rely on a single photo alone (photos miss full-block proportions, roofs, and adjacent street blending).

### 1A. YouTube Walking, Driving, Transit & Night Vlogs (Hyper-Detail Goldmine)
Street walking tours, 4K driving dashcams, bus-route POVs, and night/rain walks reveal **exact street-to-street blending, sidewalk paving, curb returns, crosswalk alignment, storefront colors, awnings, signage, traffic lane behavior, lighting mood, and street surface wear** that static aerials and sparse archival photos miss!

```bash
# 1. Search for 4K walking, driving, transit POV, and night/rain vlogs of the exact corridor
python3 <this skill's base directory>/scripts/harvest_vlogs.py search \
  --query "<Street Name> <Cross Street> <City>" \
  --modes walk,drive,transit,night \
  --out <scratch-dir>/vlogs

# 2. Scan chapters & auto-captions to find the exact minute/second timestamps for the target street
python3 <this skill's base directory>/scripts/harvest_vlogs.py find-moments \
  --url "<youtube-url>" \
  --keywords "<street>,<cross-street>,<landmark1>,<landmark2>" \
  --out <scratch-dir>/vlogs

# 3. Extract ONLY the target timestamp windows into crisp 1080p/4K PNG frames + contact sheet
python3 <this skill's base directory>/scripts/harvest_vlogs.py extract \
  --url "<youtube-url>" \
  --start 04:10 --end 05:25 \
  --fps 0.5 --scene-thresh 0.16 \
  --out <scratch-dir>/vlogs/<clip-slug>
```

**What to extract and inspect from vlog frames (aim for 15–40 curated sharp frames across day + night/wet if available):**
- **Every street-to-street blend:** approach view into each intersection, bridge-to-asphalt expansion joint, grade changes, curb radii, sidewalk apron continuity, crosswalk-to-ramp alignment.
- **Ground & surface micro-textures:** close-ups of asphalt cracks & wheel polish, concrete deck tining, running-bond brick vs. scored concrete sidewalks, red/green painted lane wear, concrete bus pads, storm grates, manhole covers, curb paint flaking.
- **Vertical streetscape & storefronts:** real building materials (e.g., verifying buff-tan Roman brick vs. assumed red brick!), awning colors, corner marquees, murals, roll-up shutters, garage entrances, trash bins, hydrants, parking meter cap colors, bike rack spacing, tree grates, planter shrubs, overhead trolley/power wire gauge, and nighttime practical lighting + wet reflections.
- *(If `yt-dlp` is unavailable or rate-limited, inspect video chapters via web search, ask the user for local video clips/screenshots via `--refs`, and maximize Wikimedia + KartaView + open municipal photos.)*

### 1B. Public-Domain High-Resolution Aerial Orthophotos (2 Scales)
```bash
# US sites: USGS NAIP public-domain orthoimagery (EPSG:3857) at tight hero + full corridor scales
python3 <this skill's base directory>/scripts/fetch_site_data.py naip \
  --lat <LAT> --lon <LON> \
  --tight-m 120 --corridor-m 340 \
  --out <scratch-dir>/blueprint
```
- **Tight scale (`~110–140 m`):** sharp enough to read every lane stripe, yellow hatched median, red transit lane, concrete bus pad, green bike box, crosswalk bar count, curved corner apron, and rooftop HVAC unit.
- **Full corridor scale (`~300–400 m`):** captures cross-street approaches, adjacent intersections, school-zone crosswalks, park/courtyard grass lawns, and multi-block building massing.
- *(Outside the US: pull municipal open ortho portals, OpenAerialMap, or user-provided open aerials.)*

### 1C. Open Municipal GIS, OSM & Bike-Share Datasets
```bash
# 1. OpenStreetMap Overpass geometry projected into local meter frame
python3 <this skill's base directory>/scripts/fetch_site_data.py osm \
  --lat <LAT> --lon <LON> --radius-m 220 \
  --out <scratch-dir>/blueprint

# 2. Municipal GIS inventories (built-in SF DataSF preset: trees, meters, bike racks, bikeways; or custom Socrata/GeoJSON URLs)
python3 <this skill's base directory>/scripts/fetch_site_data.py gis \
  --preset datasf --lat <LAT> --lon <LON> --radius-m 220 \
  --out <scratch-dir>/blueprint

# 3. Open GBFS bike-share docks (Bay Wheels, Citi Bike, Divvy, or custom --gbfs-url)
python3 <this skill's base directory>/scripts/fetch_site_data.py gbfs \
  --preset baywheels --lat <LAT> --lon <LON> --radius-m 450 \
  --out <scratch-dir>/blueprint
```
*Socrata tip:* When a municipal dataset uses geometry `shape` columns that reject `$where` lat/lon bounds (HTTP 400), query by street name (`$q=<STREET>`) and filter/deduplicate locally in Python inside your bounding box (`fetch_site_data.py` handles this automatically!).

### 1D. Openly Licensed Eye-Level Street, Corner & Storefront Photos + User Refs
```bash
python3 <this skill's base directory>/scripts/fetch_site_data.py photos \
  --lat <LAT> --lon <LON> --radius-m 180 \
  --queries "<Landmark 1> exterior,<Street> <Cross> intersection,<Corner building> facade" \
  --kartaview \
  --out <scratch-dir>/blueprint/store_refs
```
- Visually inspect **every** downloaded photo and vlog frame with `read_file`! Reject interiors, concert stages, portraits, maps, logos, or wrong blocks.
- **Mandatory Facade Truth Check:** Compare every building's real photo/vlog frame against your assumptions before drafting Sheet 3 & Sheet 6 (e.g., brick hue, cornice finish, awning color, storefront base wall color, garage entrance signage, murals).

### 1E. Matched Current-Engine Captures (Same Orientation & Framing)
If auditing/upgrading an existing 3D engine scene, capture matched baseline renders **before** drafting Sheet 1 & Sheet 5:
1. **Top-Down Hero Intersection Orthophoto** (North up, matching the tight aerial crop).
2. **Top-Down Full Corridor Orthophoto** (North up, matching the full corridor aerial crop).
3. **2–4 Eye-Level Street Seam & Corner Views** (Day + Night/Rain if applicable, matching key vlog/photo angles).

---

## Stage 2 — Street-to-Street Blending & Street Detail / Texture Audit

Before drafting the CAD sheets, complete the full **Blending & Surface Detail Audit** using [references/street-blending-and-textures.md](references/street-blending-and-textures.md). Every blueprint **MUST** explicitly specify:

1. **How Every Street & Sidewalk Blends Together (Zero Unplanned Seams!):**
   - **Roadway-to-roadway & bridge-to-intersection joins:** exact joint coordinates, `0 mm` vertical flush tolerance, expansion-joint steel plates/sealants, and surface transitions (e.g., light concrete bridge deck `#92918a` ↔ dark charcoal asphalt `#3a3e44`).
   - **Sidewalk-to-sidewalk & 4-corner curved returns:** exact corner apron radii (`R = 2.0–3.5 m`, never dead-end 90° slabs!), paving-pattern transitions (e.g., dark running-bond brick pavers transitioning cleanly into scored pale-concrete corner aprons), and ADA truncated-dome ramp placement aimed dead-center into aligned continental zebra / school crosswalks (strictly *inside* the apron, never spilling into asphalt!).
   - **Curb, gutter & drainage continuity:** curb height (`~0.15 m`), painted municipal curb zones (Grey/Yellow/Green/Red/Blue/White) with tire-scuff wear, flush gutter pans, catch-basin grates, and driveway curb-cut ramps.
   - **Transit, bike & grade-separated blending:** red transit-only lanes with dashed red/white merge mixing zones, flush pale poured-concrete bus pads, curved bus-bulb curb extensions, green Class II bike lanes expanding into intersection green bike boxes behind stop bars, Class III sharrows, and slim grade-separated retaining walls (`1.5–1.8 m`) bridging cleanly between depressed lanes and upper frontages without squeezing carriageway widths.
2. **Street Micro-Details & 4K PBR Texture Spec:**
   - Exact calibrated physical albedo hex/linear ranges (`0.03–0.85` linear — zero dead chalk white or flat neon!), roughness min/max (dry & wet), normal micro-frequency (anisotropic brick AA, asphalt aggregate normal bleed-through under red/green thermoplastic paint, board-formed concrete seams without wet-night gravel static, shredded bark mulch in planter troughs), and street-level aging details (tar cracks, wheel-track polish, oil drips, utility patches, flush cast-iron manholes/tree grates, weathered signs, thin `~1.0–1.5 cm` overhead wires).

---

## Stage 3 — Draft All 6 High-DPI CAD Blueprint Sheets & Run Visual Polish Gate

Generate all **6 publication-grade CAD sheets** (covering **all 7 engineering layers**) using 2× supersampled Pillow rendering (`scripts/cad_kit.py` + [references/sheet-templates.md](references/sheet-templates.md)):

| Sheet | File | Layers & Mandatory Contents |
|---|---|---|
| **Sheet 1** | `bp_01_aerial_comparison.png` | **Real-Life Aerial vs. Current Engine Audit (2×2):** Tight hero intersection + full corridor; Green Real-Life Ortho (Left) vs. Red Current Engine (Right) with numbered leader callouts exposing every street-blending, color, proportion, and striping defect. |
| **Sheet 2** | `bp_02_master_cad_blueprint.png` | **1:1 Master Civil Plan, Street Blending & Cross-Sections:** Full corridor surface & striping CAD, zoomed hero intersection/bridge blending detail (`R` corner aprons, `0 mm` expansion joints, aligned crosswalks, ADA ramps, bus pads), longitudinal & transverse cross-sections with exact widths/elevations, and a calibrated **Street Material & 4K PBR Texture Swatch Schedule** (albedo, roughness, normal, wear). |
| **Sheet 3** | `bp_03_traffic_buildings_lighting_cad.png` | **Layers 1, 2 & 3 — Traffic, Real-World Buildings & Lighting:** Directional traffic/transit lane flow diagram + signalized mast-arm nodes + overhead catenary routes; named real-world building schedule (addresses, heights, verified facade materials); complete photometric luminaire map & schedule (`L1–L5`: heights, spacing, Kelvin CCT, night-rain reflection roles). |
| **Sheet 4** | `bp_04_trees_greenery_art_decor_cad.png` | **Layers 4, 5 & 6 — Surveyed Trees, Grass vs. Planters, Public Art & Furniture:** Every surveyed municipal tree plotted by species & GPS + tree-tray/cast-iron grate dimensions + explicit **Grass vs. Planter truth** (where real lawn exists vs. evergreen shrub troughs vs. zero-grass hardscape) + tree-exclusion zones; public art, murals, medallions, banners, architectural lettering, shelters, benches, bins, hydrants, and weathered signage. |
| **Sheet 5** | `bp_05_street_level_vlog_material_audit.png` | **Eye-Level Street Blending, Texture & Vlog Reference Audit:** Curated side-by-side comparison of real-life street photos & **extracted YouTube vlog screenshots** (showing close-up street seams, sidewalk paving, curb returns, bus stops, micro-textures, and night/wet lighting) vs. current engine renders with explicit texture/blending fix callouts. |
| **Sheet 6** | `bp_06_roofs_parking_bikes_stores_cad.png` | **Layer 7 — Building Roofs (`R1–R8`), Parking Spots, Bike Infrastructure & Real Storefront Reference Board:** Full rooftop plan & mechanical schedule (TPO/gravel/membrane/terracotta/glass roofs, HVAC banks, skylights, penthouses, skybridges); surveyed parking meters plotted by official municipal cap/curb color + `6.0 × 2.4 m` parallel stall & `0.9 m o.c.` sidewalk bike-rack CAD detail inset; green Class II bike lanes/boxes, Class III sharrows, bike rack rows, and GBFS bike-share dock rows; **6-photo Real-Life Storefront & Corner Reference Board** (from Wikimedia Commons + YouTube vlog frames). |

### Mandatory Visual Self-Inspection & Label-Polish Gate (NEVER Skip!)
1. Run `cad_kit.py`'s automated pill/legend bounding-box overlap checker while rendering.
2. **Visually open EVERY generated sheet (`bp_01`–`bp_06`) via `read_file`!**
3. Check ruthlessly for:
   - Any pill/label touching or clipping against a bottom legend strip or panel border.
   - Any text overflowing a building footprint box or overlapping another label.
   - Any multiline pill left-aligned instead of centered, or tight pill padding (`pad_x`/`pad_y` must scale by supersampling factor `S`!).
   - Any factual contradiction between Sheet 3/6 text and the actual storefront photos / vlog frames (fix immediately and re-render!).
4. Copy the verified PNGs into the active conversation's artifact directory (`<appData>/brain/<conversation-id>/blueprint_images/`) and publish one crisp **Master Blueprint Artifact** (`<slug>_street_blueprint.md`, `RequestFeedback: true`) embedding all 6 sheets + concise layer indices + a phased build plan.

---

## Stage 4 — User Approval Gate (Hard Stop Before Code!)

- Unless the user explicitly passed `--build native` or `--build swarm` to run end-to-end without pausing, **STOP after publishing the 6-sheet Blueprint Artifact** with **zero repository code modified**.
- Point the user to the artifact, highlight any factual discoveries caught by real photos/vlogs (e.g., actual brick color, curb parking vs. bus lane, where grass actually exists), and ask for approval or tweaks before touching engine code.

---

## Stage 5 — Engine-First Native Build & Multi-Round Forensic Verification (After Approval)

When the user approves the build (or invokes `/swarm` with the blueprint), follow the **Engine-First Native Implementation** playbook:

1. **Rebase / Sync First (if on a stale branch):** Checkpoint & rebase cleanly onto the latest base branch before branching parallel workers so every worker builds on the engine's newest native systems.
2. **Read-Only Engine-First Scout Audit FIRST ("Use the in-game engine instead for everything possible"):**
   - Map every layer of the 6-sheet blueprint (Layers 1–7) to **existing native engine systems** (native street/paving/crosswalk/bikeway/kerb-stall builders, native 4K street-prop models/trees/grates/meters/racks/catenary, native procedural building kit & shared 4K material tables, native GPU-instanced shrubs & grass-blade systems, native traffic/pedestrian sim).
   - Explicitly flag any legacy custom/ad-hoc geometry for **deletion & replacement** by native engine systems.
   - Lock cross-subsystem contracts upfront (bit flags, paving material IDs, vertex alpha tags, meter cap `variant` indices, exact bridge/curb coordinates, bench/shelter coordinates for pedestrian poses).
3. **Disjoint Parallel Execution (or `/swarm`):**
   - Split ownership into non-overlapping crate/module lanes (e.g., Streets & Structures | Render & 4K PBR Shaders | Native Props, Trees, Meters, Racks & Wires | Kit Buildings & Rooftops | Site-Unique Hero Art, Retaining Planters, Courtyard Grass & Sim).
   - Gate all corridor changes cleanly behind a kill switch (`--no-<corridor-feature>`) with build-once disk caching and municipal standards compliance (zero hardcoded street literals where a standards table exists).
4. **Forensic Visual & Performance Verification (`--rounds N`, default 2):**
   - Capture matched 1080p **ON vs. OFF** renders matching the blueprint angles: **Bridge/Hero Overview (Day)**, **Top-Down Aerial (Matched to Sheet 1/6)**, **Night-Rain Hero (Lighting `L1–L5` & Wet PBR)**, **Storefront/Curb/Meter Close-ups**, **Courtyard/Grass/Rooftop Overview**, and **Bike-Lane/Bike-Share Close-up**.
   - Open **every** render with `read_file` and audit pixel-by-pixel against all 6 blueprint sheets for:
     - Geometry poking through sidewalks/decks or terrain Z-fighting
     - Dropped bus-lane / bus-pad quads from curb clamping
     - Wet-night concrete denoiser / micro-normal static noise or floating glare orbs
     - Oversized overhead wires or protruding ADA ramps spilling into crosswalks
     - Tree/prop collisions with bike-share docks, signposts, or bus bulbs
     - Private cars entering transit-only lanes or parking in bike lanes / crosswalks
   - Fix every verified defect in surgical follow-up passes, re-capture, and verify frame-time budgets (`bench_ab` / profiler) before declaring done!
