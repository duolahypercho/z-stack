# 6-Sheet CAD Blueprint Layout, Drafting & Artifact Templates

Use this reference during **Stage 3 (CAD Sheet Generation & Visual Polish Gate)** and **Stage 4–5 (Artifact & Engine-First Build Handoff)**.

---

## 1. Visual Drafting Standard (Publication-Grade Engineering CAD)

Every generated sheet MUST follow these exact visual engineering standards (implemented in `scripts/cad_kit.py`):

- **Resolution & Supersampling:** Draw at **2× supersampling** (`S = 2`: `5200 × 3560` or `5200 × 3640` working canvas) and downsample with `Image.Resampling.LANCZOS` to **`2600 × 1780`** or **`2600 × 1820`** PNG so every 1 px grid line, diagonal hatch, leader line, and monospace CAD label is razor-sharp.
- **Drafting-Table Theme:**
  - Deep navy-slate canvas background: `#0e141e` `(14, 20, 30)`
  - Map viewport background: `#111824` `(17, 24, 36)`
  - Subtle metric grid lines (every `10 m` / `20 m`): `#192434` `(25, 36, 52)`
  - Header bar: `#141e2e` `(20, 30, 46)` with accent rule matching the sheet's discipline (Blue `#3c82c8` for Civil, Cyan `#3294b8` for Systems, Emerald `#3a9868` for Landscape, Amber `#c6863e` for Roofs/Parking/Bikes/Storefronts)
  - Comparison frame accents: **Green `(46, 160, 95)` = Real-Life Reference**, **Red `(215, 72, 68)` = Current Engine Render**.
- **Typography & Pill Discipline (Prevents 95% of CAD Clutter!):**
  - Always scale `pad_x`, `pad_y`, border widths, and font sizes by `S` (`pad_x = 7 * S`, `pad_y = 3 * S`).
  - Always use `multiline_textbbox(..., align="center")` + `multiline_text(..., align="center")` inside `draw_label_pill` so 2–3 line building/roof labels stay cleanly centered inside their footprint boxes.
  - Keep a dedicated **bottom legend strip** (`>= 44 * S` px tall) and reserve a **`>= 12 * S` px breathing margin** above it — NEVER place building/roof/bay labels on top of the bottom legend bar!
  - Run `cad_kit.check_overlaps(placed_boxes)` before saving, AND visually inspect every PNG via `read_file`!

---

## 2. Exact Contents of All 6 Sheets (Layers 1–7)

### Sheet 1 — `bp_01_aerial_comparison.png` (Real-Life Aerial vs. Current Engine Audit)
- **2×2 Matched Grid:**
  - Top-Left (**Green Header**): Real-Life Tight Intersection / Hero Aerial (USGS NAIP or open ortho).
  - Top-Right (**Red Header**): Current Engine Top-Down Orthophoto (exact same orientation, North up).
  - Bottom-Left (**Green Header**): Real-Life Full Corridor Aerial (`300–400 m`).
  - Bottom-Right (**Red Header**): Current Engine Full Corridor Top-Down Orthophoto.
- **Annotations:** High-contrast Green lettered callouts (`A–E`) on Real Life pointing to true street-blending features, materials, transit lanes, bike boxes, and wall widths; Red numbered callouts (`1–5`) on Current Engine pointing to exact gaps/defects.
- **Footer:** Provenance strip citing exact public-domain / open source (zero Google imagery).

### Sheet 2 — `bp_02_master_cad_blueprint.png` (1:1 Master Civil Plan, Street Blending & Material/Texture Spec)
- **Top Panel:** Full-corridor 1:1 metric plan (`lx ∈ [-L/2, +L/2]`) showing unified roadway materials, bridge/special-paving decks, flush expansion joints, transit-only lanes, mixing zones, concrete bus pads, crosswalks, curved corner aprons, and named building footprints.
- **Bottom-Left Panel:** Zoomed **Hero Intersection / Street-Blending Detail** (`1:150` scale) calling out exact lane widths, median hatching, `BUS ONLY` / sharrow stencils, curved corner apron radii (`R = 2.0–3.0 m`), flush yellow ADA ramps aimed dead-center into aligned continental zebra crosswalks, and `0 mm` expansion joints.
- **Bottom-Right Panel:**
  - **Transverse & Longitudinal Civil Cross-Sections** showing exact elevations (e.g., depressed underpass `-5.5 m`, bridge deck `0.0 m`, curb `+0.15 m`, canopy `+3.3 m`, catenary `+5.8 m`, retaining-wall width `1.5–1.8 m`).
  - **Street Material & 4K PBR Texture Swatch Schedule:** Color swatches + sRGB hex + dry/wet roughness + normal/wear cues for Asphalt, Concrete Deck, Dark Running-Bond Brick AA, Scored Sidewalk, Terracotta Red Bus Lane, Concrete Bus Pad, Green Bike Paint, and Board-Formed Concrete Wall.

### Sheet 3 — `bp_03_traffic_buildings_lighting_cad.png` (Layers 1, 2 & 3 — Traffic, Real Buildings & Lighting)
- **Top Panel (`Layer 1 — Traffic & Transit Routing`):** Color-coded directional lane flow arrows for every lane (express/sunken, frontage, bus-only transit routes + overhead trolley wires, cross streets), signalized mast-arm nodes, and legal vs. no-parking curb zones.
- **Bottom-Left Panel (`Layer 2 — Real-World Buildings Schedule`):** Named building swatch rows covering every prominent parcel along the corridor: exact address, stories & height (`m`), and **photo/vlog-verified** facade materials, trim, awnings, signage, and corner marquees.
- **Bottom-Right Panel (`Layer 3 — Complete Lighting & Photometry Plan`):** Corridor luminaire map plotting every light class (`L1` median/arterial poles, `L2` tunnel/soffit fixtures, `L3` shelter/canopy downlights, `L4` outer sidewalk poles & signal combos, `L5` storefront/marquee/plaza practicals) + photometric schedule (count, mounting height `H`, spacing, Kelvin CCT, wet-night reflection role).

### Sheet 4 — `bp_04_trees_greenery_art_decor_cad.png` (Layers 4, 5 & 6 — Trees, Grass vs. Planters, Art & Furniture)
- **Top Panel (`Layer 4 — Surveyed Street Trees, Tree Trays & Grass Truth`):** Every surveyed municipal street tree plotted at exact `(lx, lz)` color-coded by botanical species, tree-well/cast-iron grate callouts, shaded polygons showing **ONLY where real green grass lawn exists** vs. recessed evergreen shrub planter troughs vs. hardscape, and explicit tree-exclusion zones.
- **Bottom-Left Panel (`Tree Species, Tree-Tray & Grass Answer Schedule`):** Explicit **Is there grass?** answer box, species counts & canopy/foliage traits, tree-basin grate dimensions (`3×3`–`4×6 ft`), and planter shrub palette (*Agapanthus*, pittosporum, trailing rosemary/ivy, etc.).
- **Bottom-Right Panel (`Layers 5 & 6 — Public Art, Decorations & Street Furniture`):** Coded schedule (`A1–A6+`) of site-unique art installations, wall medallions, murals, neighborhood banners, architectural lettering, transit shelters, benches, transit totems, trash bins, fire hydrants, manholes, utility alcoves, and weathered regulatory/expressway signs.

### Sheet 5 — `bp_05_street_level_vlog_material_audit.png` (Eye-Level Street Blending, Texture & Vlog Reference Audit)
- **Multi-Row Visual Comparison Grid:** Pairs real-life eye-level Wikimedia/KartaView photos **AND extracted YouTube walking/driving vlog frames** (Green headers with source/timestamp labels) directly against current engine street-level captures (Red headers) across:
  1. Primary street/bridge deck texture, markings & blending seam
  2. Sidewalk paver pattern, curb return & bus-bulb material craft
  3. Underpass / frontage / planter retaining wall & lighting mood
  4. Micro-details (tree grates, meters, bike racks, signage aging, overhead wire gauge)
- Includes concise 2-line texture/blending engineering takeaways beneath each card.

### Sheet 6 — `bp_06_roofs_parking_bikes_stores_cad.png` (Layer 7 — Roofs, Parking, Bike Rows & Real Storefront Board)
- **Top Panel (`Layer 7 — Rooftops R1–R8, Surveyed Parking Stalls & Bike Infrastructure`):** Every surrounding building roof drawn with real aerial-verified color & rooftop mechanicals (HVAC banks, skylight louver monitors, penthouses, elevator overruns, lightwells, octagonal/mansard crowns, skybridges, glass canopies); every surveyed parking meter plotted by official cap/curb color; green Class II bike lanes + bike boxes + Class III sharrows; surveyed inverted-U bike rack clusters; GBFS bike-share dock rows; off-street garage entrances (`P`); dedicated bottom legend strip.
- **Bottom-Left Panel:**
  - **Standard Parallel Parking Stall (`6.0 × 2.4 m`) + Sidewalk Inverted-U Bike Rack Row (`0.9 m o.c.`) + Pedestrian Clear Path (`1.8 m` min) CAD Detail Inset.**
  - **Surrounding Rooftop Architecture & Mechanical Schedule (`R1–R8`).**
- **Bottom-Right Panel (`Real-Life Storefront & Architecture Reference Board`):** 2×3 grid (6 crisp photos sourced from Wikimedia Commons + YouTube vlog screenshots!) grounding exact storefront brick, trim, awnings, signage, murals, and corner craft.

---

## 3. Master Blueprint Artifact Template (`<slug>_street_blueprint.md`)

Save inside the active conversation's artifact directory with `RequestFeedback: true`:

```markdown
# Deep Master CAD Blueprint — <Corridor / Location Name>

> [!IMPORTANT]
> **Full-Street Deep Blueprint for Review (No code modified yet):** Built from public-domain aerial orthophotos, extracted YouTube walking/driving vlog reference frames, municipal GIS inventories (trees, parking meters, bike racks), open GBFS bike-share feeds, OpenStreetMap geometry, and openly licensed street/storefront photos (zero Google imagery). Covers all **7 engineering layers** across **6 sheets** including street-to-street blending and 4K PBR surface specs.

## Sheet 1 — Real-Life Aerial vs. Current Engine Audit
![Sheet 1](/abs/path/to/blueprint_images/bp_01_aerial_comparison.png)

## Sheet 2 — 1:1 Master Civil Plan, Street Blending & 4K PBR Material Schedule
![Sheet 2](/abs/path/to/blueprint_images/bp_02_master_cad_blueprint.png)
- Bullet summary of roadway/sidewalk blending fixes & 4K PBR textures.

## Sheet 3 — Traffic Flows, Named Real-World Buildings & Complete Lighting Plan
![Sheet 3](/abs/path/to/blueprint_images/bp_03_traffic_buildings_lighting_cad.png)
- Concise layer index (Layers 1–3).

## Sheet 4 — Surveyed Trees, Grass vs. Planters, Public Art & Street Furniture
![Sheet 4](/abs/path/to/blueprint_images/bp_04_trees_greenery_art_decor_cad.png)
- Concise layer index (Layers 4–6, including explicit Grass Truth).

## Sheet 5 — Eye-Level Street Blending, Texture & YouTube Vlog Reference Audit
![Sheet 5](/abs/path/to/blueprint_images/bp_05_street_level_vlog_material_audit.png)
- Key micro-details & blending seams confirmed from vlog frames + real photos.

## Sheet 6 — Building Roofs (R1–R8), Parking Spots, Bike Rows & Storefront Reference Board
![Sheet 6](/abs/path/to/blueprint_images/bp_06_roofs_parking_bikes_stores_cad.png)
- Concise layer index (Layer 7: roofs, meters, bike infrastructure, storefront refs).

## Phased Engine-First Build Plan (Pending Your Approval)
1. **Phase 1 — Roadway, Street Blending & 4K Pavement PBR** (native street/structures + global shader AA/wear)
2. **Phase 2 — Sidewalks, Curved 4-Corner Aprons, Crosswalks, Curbs & Slim Retaining Planters**
3. **Phase 3 — Native Trees/Grates, Color-Capped Meters, Bike Racks/Share, Real Buildings/Roofs (R1–R8), Hero Art, Lighting (L1–L5) & Forensic Verification**
```
