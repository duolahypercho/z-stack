# Game-dev vocabulary

Each line: **term**: what it means. *Check:* how to tell it is there and working.

Sections: [Game feel](#game-feel) · [Fun and motivation](#fun-and-motivation) · [Responsiveness](#responsiveness) · [Interface](#interface) · [Multiplayer](#multiplayer) · [Systems correctness](#systems-correctness) · [Testing](#testing) · [Performance](#performance) · [Light](#light) · [Shadows and darkness](#shadows-and-darkness) · [Materials and surfaces](#materials-and-surfaces) · [Reflections](#reflections) · [Sky, air and water](#sky-air-and-water) · [Camera](#camera) · [Anti-aliasing and temporal](#anti-aliasing-and-temporal) · [Geometry and detail](#geometry-and-detail) · [Nature](#nature) · [Audio](#audio) · [Production and quality](#production-and-quality)

## Game feel

- **Coyote time**: a jump still works for a few frames after walking off a ledge. *Check:* jump pressed 50-150 ms after leaving ground still jumps.
- **Jump buffering**: a jump pressed just before landing fires on landing. *Check:* press 50-150 ms before touchdown, jump happens on the landing frame.
- **Input buffering**: any action pressed slightly early is queued, not dropped. *Check:* input log shows early presses executing at the first legal frame.
- **Hitstop**: both attacker and target freeze for a few frames on impact. *Check:* frame-step capture shows 3-6 held frames on a heavy hit.
- **Impact frame**: one stylised frame (flash, inverted colours, smear) at the moment of contact. *Check:* frame-step shows a single distinct frame at contact.
- **Screen shake / trauma**: camera shake driven by a decaying trauma value, squared for falloff. *Check:* shake scales with hit size and returns to zero smoothly; off switch for comfort.
- **Camera lead / look-ahead**: camera shifts toward where the player is moving or aiming. *Check:* more screen space ahead of motion than behind.
- **Camera damping / smoothing**: camera follows with a spring or exponential lag, not rigidly. *Check:* no 1-frame snaps; frame-rate independent (same feel at 30 and 120 fps).
- **Acceleration curves**: how quickly speed builds from rest. *Check:* time-to-max-speed is a named tunable; plot speed vs time.
- **Deceleration / friction curves**: how quickly speed bleeds off on release or turn. *Check:* stop distance and turnaround time are tunables; no ice-skating.
- **Air control**: how much the player can steer mid-air. *Check:* air acceleration is a separate tunable from ground.
- **Variable jump height**: releasing jump early cuts the jump short. *Check:* tap vs hold give clearly different apex heights.
- **Apex hang / gravity modulation**: lower gravity near the top of a jump, higher on the way down. *Check:* rise time longer than fall time; fall feels snappy.
- **Fast fall**: an input that increases fall speed. *Check:* down-input in air raises terminal velocity.
- **Corner correction**: nudges the player around a ceiling corner instead of bonking. *Check:* clipping a corner by a few px still passes.
- **Ledge forgiveness**: snaps or lifts the player onto a ledge they almost reached. *Check:* near-miss within a set margin climbs.
- **Step-up / step offset**: walks up small steps and kerbs without jumping. *Check:* kerb-height step is climbed without a hitch.
- **Slope handling**: speed, sticking and sliding on inclines. *Check:* no launching off crests, no bouncing down slopes.
- **Animation cancelling**: later frames of an action can be interrupted by another input. *Check:* cancel windows are data, not hard-coded.
- **Animation principles**: anticipation, follow-through, overshoot (from classic animation). *Check:* wind-up before, settle after, visible in frame-step.
- **Squash and stretch**: deforming a shape to show speed and impact while keeping volume. *Check:* volume roughly constant across squash frames.
- **Easing curves**: non-linear interpolation (ease in/out, back, elastic). *Check:* no linear tweens on things the player watches.
- **Root motion**: movement driven by the animation's root bone instead of code. *Check:* feet do not slide relative to ground.
- **Motion matching**: picks animation frames from a database to match desired motion. *Check:* transitions without visible blends or pops.
- **Inverse kinematics (IK) / foot planting**: bones solved to reach targets, feet placed on uneven ground. *Check:* feet on stairs and slopes touch the surface.
- **Procedural animation**: motion generated at runtime (legs, tails, look-at). *Check:* responds to terrain and speed without authored clips.
- **Ragdoll / active ragdoll**: physics-driven body, or physics that tries to hold a pose. *Check:* no explosions, limbs stay inside joint limits.
- **Juice**: lots of small responsive feedback that makes actions satisfying. *Check:* remove it with a switch; the A/B difference should be obvious.
- **Feedback layering**: sound + visual + haptic fired together for one event. *Check:* each important event lists its three channels.
- **Haptics / rumble**: controller vibration matched to events. *Check:* intensity and duration scale with event weight.
- **Adaptive triggers**: trigger resistance that changes with context. *Check:* resistance profiles per weapon or action.
- **Aim assist / magnetism**: slows or bends aim near targets. *Check:* assist strength is tunable and off-able; does not snap through walls.
- **Input dead zones / response curves**: ignore stick drift and shape stick-to-motion mapping. *Check:* radial dead zone, no axis snapping; curve is tunable.
- **Turn rate / sensitivity curves**: how fast the camera turns per stick or mouse input. *Check:* separate x/y, acceleration optional, options menu.
- **Readability / telegraphing**: the player can see what is about to happen. *Check:* every enemy attack has a wind-up the player can react to.
- **Weight / heft**: the sense that things have mass. *Check:* combine accel curves, anticipation, camera and sound; A/B against a weightless version.
- **Momentum preservation**: speed carries through jumps, slides and transitions. *Check:* speed in = speed out across a chain of moves.

## Fun and motivation

- **Core loop**: the action repeated every few seconds. *Check:* can be stated in one sentence and is fun on its own.
- **Meta loop**: the progression wrapping many core loops (upgrades, unlocks). *Check:* each session moves it forward.
- **Flow**: challenge matched to skill so the player is absorbed. *Check:* playtest: no long frustration or boredom stretches.
- **Emergence**: interesting outcomes from simple interacting rules. *Check:* testers do things nobody scripted.
- **Systemic design**: objects follow shared rules (fire burns wood everywhere). *Check:* one rule applies to all matching objects, not special cases.
- **Affordance**: what an object lets you do. *Check:* players try the intended action without being told.
- **Signifiers**: the cue that shows the affordance (handle, paint, glow). *Check:* climbable ledges look climbable, consistently.
- **Discoverability / secrets**: rewards for exploring off the path. *Check:* telemetry shows some but not all players find them.
- **Variable reward**: unpredictable rewards that keep players engaged. *Check:* reward distribution is designed, not accidental; avoid exploitative loops.
- **Intrinsic vs extrinsic motivation**: playing for the activity vs for the reward. *Check:* would the player still do it with rewards removed?
- **Mastery curve**: how skill grows and stays rewarded. *Check:* experts have more to do than novices.
- **Difficulty curve / pacing**: how challenge rises and rests over time. *Check:* plot intensity per minute; peaks have valleys.
- **Rubber-banding (difficulty)**: game quietly helps losers and slows leaders. *Check:* tunable, and not obvious enough to feel unfair.
- **Risk vs reward**: bigger payoff for riskier choices. *Check:* the safe option is never strictly best.
- **Meaningful choice**: options with real trade-offs and visible results. *Check:* players disagree on the best pick.
- **Player agency**: the player's actions change the world. *Check:* list what persists from player action.
- **Player expression**: room for personal style (builds, routes, looks). *Check:* telemetry shows varied strategies.
- **Sandbox / toybox**: open space with tools and no fixed goal. *Check:* fun with no objective active.
- **Environmental storytelling**: the world tells the story through placement and detail. *Check:* a tester can retell what happened in a room.
- **Ambient life**: background people, animals, traffic, weather. *Check:* no empty stretches; ambient actors react to the player.
- **Points of interest density**: how often something interesting is in view or reach. *Check:* time or distance between POIs along the main routes.
- **Weenies / landmarks**: tall, distinctive objects that pull the player toward them. *Check:* visible from most of the area; testers head to them unprompted.
- **Golden path**: the intended main route. *Check:* walkable end to end; most testers find it.
- **Breadcrumbing**: small cues (lights, pickups, colour) leading along a path. *Check:* testers follow without a marker.
- **Onboarding / FTUE**: the first-time user experience. *Check:* time to first fun; drop-off in the first minutes.
- **Teach by doing**: introduce a mechanic in a safe space where using it is required. *Check:* no text wall; failure costs little.
- **Diegetic UI**: information shown inside the world (a watch, a dashboard). *Check:* readable at play distance and in all light.
- **Social presence**: feeling other players are there. *Check:* visible traces of others (ghosts, messages, shared spaces).
- **Collections / completionism**: sets to complete. *Check:* progress is visible; final items are findable.
- **Daily rhythm / day-night routines**: world changes by time of day. *Check:* NPCs, light and traffic differ by hour.
- **Photo mode**: free camera with framing and grading controls. *Check:* pauses sim, hides UI, keeps TAA stable.
- **Replayability**: reasons to play again. *Check:* second-run telemetry and tester intent.

## Responsiveness

- **Perceived latency**: how slow it feels, not how slow it is. *Check:* immediate acknowledgement under 100 ms even if the work takes longer.
- **Optimistic UI**: show the result before the server confirms, roll back on failure. *Check:* rollback path exists and is tested.
- **Graceful degradation**: lower quality instead of failing when resources run short. *Check:* low-end path runs; nothing hard-crashes.
- **Progressive enhancement**: base experience everywhere, extras where supported. *Check:* feature detection, not device lists.
- **Skeleton screens / placeholders**: show the shape of content while it loads. *Check:* no layout jump when the real content arrives.
- **Instant feedback**: every input gets a response the same frame or next. *Check:* frame-step shows a reaction on press.
- **Debounce / throttle**: collapse or rate-limit rapid events. *Check:* rapid input does not flood work or double-fire.
- **Prefetching**: load what is likely needed next before it is asked for. *Check:* hit rate and wasted bytes measured.
- **Loading masking**: hide loads behind corridors, elevators, fades, squeezes. *Check:* no visible loading screen on the main path.

## Interface

- **Progressive disclosure**: show basics first, details on demand. *Check:* first screen has few choices.
- **Information scent**: labels that tell users they are on the right track. *Check:* testers pick the right menu first time.
- **Visual hierarchy**: size, contrast and position show what matters most. *Check:* blur test: the most important item still stands out.
- **Gestalt principles**: proximity, similarity, alignment group things. *Check:* related controls look related.
- **Fitts's law**: big, close targets are faster to hit. *Check:* frequent actions have large targets near the pointer or thumb.
- **Hick's law**: more choices, slower decisions. *Check:* count options per screen; group or hide rare ones.
- **Recognition over recall**: show options instead of making users remember them. *Check:* no hidden commands needed for core tasks.
- **Consistency / standards**: same thing, same look and place everywhere. *Check:* one confirm button style, one back button place.
- **Mental model**: what users believe the system does. *Check:* ask testers to explain it; compare with reality.
- **Wayfinding**: knowing where you are and how to get where you want. *Check:* testers can point toward a goal without the map.
- **Minimap / compass**: small map or bearing strip. *Check:* readable at a glance; does not replace landmarks.
- **Waypoints / markers**: world or screen markers for goals. *Check:* clamp to screen edge, distance shown, occlusion handled.
- **Contextual prompts**: "Press X to open" near the object. *Check:* appear only when actionable; match the current input device.
- **Focus states / controller navigation**: every control reachable and visibly focused without a mouse. *Check:* full UI pass with only a gamepad.
- **Readable text at distance (legibility)**: text size for a TV across a room. *Check:* minimum size at 1080p and 4K at couch distance.
- **Safe area / overscan**: keep UI away from screen edges that TVs crop. *Check:* UI inside a 90 % safe frame.
- **Accessibility**: remapping, subtitles, colour-blind modes, motion comfort, hold-to-toggle. *Check:* each option exists and works.
- **Localization**: translated text, formats and layouts. *Check:* pseudo-localization with long strings; no clipped text.

## Multiplayer

- **Client-side prediction**: client applies its own input immediately. *Check:* own movement feels local at high ping.
- **Server reconciliation**: client replays unacknowledged inputs on top of the server's state. *Check:* corrections are small and smoothed.
- **Rubber-banding (network)**: visible snap back when prediction was wrong. *Check:* rate of corrections above a distance threshold.
- **Entity interpolation**: render others slightly in the past between known snapshots. *Check:* smooth motion at low tick rate.
- **Extrapolation / dead reckoning**: guess others' positions forward from velocity. *Check:* error bound before it snaps.
- **Lag compensation / rewind**: server checks hits against where targets were on the shooter's screen. *Check:* hit registration at high ping; rewind window capped.
- **Rollback netcode**: predict remote input, rewind and resimulate when wrong. *Check:* needs determinism and cheap resim; measure resim frames.
- **Authoritative server**: server decides truth, clients only request. *Check:* client cannot set its own position or score.
- **Tick rate**: simulation and send rate per second. *Check:* stated; bandwidth and CPU measured at that rate.
- **Snapshot compression / delta encoding**: send only changes since an acked state. *Check:* bytes per snapshot vs full state.
- **Interest management / relevancy**: send each client only what concerns it. *Check:* bytes per client stay flat as world grows.
- **Jitter buffer**: small delay that absorbs uneven packet arrival. *Check:* smooth playback under simulated jitter.
- **Clock synchronization**: client and server agree on time. *Check:* offset and drift measured.
- **Input-to-photon latency**: time from button press to pixels changing. *Check:* high-speed camera or latency tester; report ms.
- **Bandwidth budget**: max bytes per second per client. *Check:* worst-case scene stays under it.
- **Cheat resistance**: hiding information and validating actions server-side. *Check:* client never receives what it should not see.

## Systems correctness

- **Liveness**: something good eventually happens. *Check:* every request eventually completes or fails.
- **Deadlock freedom**: no set of tasks waits on each other forever. *Check:* consistent lock order; timeouts.
- **Livelock**: tasks keep running but make no progress. *Check:* progress counters, not just CPU use.
- **Starvation**: one task never gets a turn. *Check:* fairness or max wait time.
- **Race conditions**: result depends on timing between threads. *Check:* thread sanitizer; stress tests.
- **Linearizability**: each operation appears to happen at one instant in real-time order. *Check:* history checker on concurrent ops.
- **Serializability**: concurrent transactions equal some serial order. *Check:* conflict tests.
- **Eventual consistency**: replicas agree once updates stop. *Check:* convergence test after partition.
- **Idempotency**: doing it twice equals doing it once. *Check:* replay every message twice in tests.
- **Atomicity**: all or nothing. *Check:* crash mid-operation leaves no half state.
- **Determinism**: same inputs give the same outputs. *Check:* run twice, hash state each frame, compare.
- **Fixed timestep**: simulation advances in constant steps decoupled from frame rate. *Check:* same result at 30 and 144 fps; render interpolates.
- **Floating-point determinism**: identical float results across machines and builds. *Check:* cross-platform state hashes; strict float flags or fixed point.
- **Large-world coordinates / origin rebasing**: keep numbers near zero far from the origin. *Check:* no jitter at the world's far edge; 64-bit or camera-relative positions.
- **Invariants**: facts that must always hold. *Check:* asserted in code and tests.
- **Vacuously true**: a check that passes because it tested nothing. *Check:* every gate reports how many items it checked; zero is a failure.

## Testing

- **Fuzzing**: random or mutated inputs to find crashes. *Check:* runs in CI with a corpus.
- **Property-based testing**: assert rules over generated inputs. *Check:* properties stated; shrinking finds minimal failures.
- **Golden / snapshot tests**: compare output to a stored known-good result. *Check:* update only with review; tolerance stated.
- **Regression gates**: CI fails when a metric gets worse. *Check:* threshold, baseline and owner named; never loosened to pass.

## Performance

- **Frame budget**: time allowed per frame (16.6 ms at 60 fps, 8.3 at 120). *Check:* per-pass timings sum under it.
- **Frame pacing**: frames delivered at even intervals. *Check:* frame-time graph is flat, not alternating.
- **Percentile frame times (p99 / 1 % lows)**: worst frames, not averages. *Check:* report p50, p99, max.
- **Hitches / stutter**: single long frames. *Check:* count frames over 2x budget per minute.
- **CPU-bound vs GPU-bound**: which side limits the frame. *Check:* GPU timer vs CPU frame time; lower resolution and see if fps changes.
- **Bandwidth-bound / fill-rate-bound**: memory traffic or pixel writes limit the GPU. *Check:* scales with resolution and target formats.
- **Draw calls**: CPU commands to draw. *Check:* count per frame.
- **State changes**: pipeline, material and buffer switches between draws. *Check:* sort by state; count switches.
- **Instancing / batching**: many objects in one draw. *Check:* draws per unique mesh.
- **GPU-driven rendering**: GPU culls and builds its own draw list. *Check:* CPU cost flat as object count grows.
- **Indirect draws**: draw arguments written by the GPU. *Check:* used with GPU culling.
- **LOD (level of detail)**: simpler meshes far away. *Check:* triangle count vs distance; no visible pops.
- **HLOD**: merge groups of far objects into one proxy. *Check:* far draw count; transition seams.
- **Impostors**: billboards or baked cards standing in for far meshes. *Check:* silhouette and lighting match at switch distance.
- **Culling (frustum, occlusion, distance, small-object)**: skip what cannot be seen. *Check:* drawn vs total objects per view.
- **Hierarchical Z-buffer (HZB)**: depth pyramid for fast occlusion tests. *Check:* occluded objects skipped; no popping on camera cuts.
- **Streaming**: load and unload data as the player moves. *Check:* no hitches crossing cells; memory stays bounded.
- **Asset compression (texture, mesh)**: BC/ASTC textures, quantized meshes. *Check:* memory and load time vs quality.
- **Shader precompilation / pipeline cache**: build GPU pipelines before they are needed. *Check:* no first-use hitch.
- **Shader permutations**: variants per feature combination. *Check:* count; prune unused.
- **Register pressure / occupancy**: too many registers per thread means fewer threads in flight. *Check:* GPU profiler occupancy per pass.
- **Async compute**: compute work overlapped with graphics. *Check:* overlap visible in a GPU timeline.
- **Time slicing / amortization**: spread expensive work across frames. *Check:* per-frame cost bounded; latency of the result acceptable.
- **Job system / multithreading**: split CPU work into parallel jobs. *Check:* core utilization; main-thread time.
- **Data-oriented design / cache locality**: lay out data for how it is processed. *Check:* cache misses; struct-of-arrays where hot.
- **Memory pools / allocation-free frames**: no heap allocations during a steady frame. *Check:* allocation counter per frame is zero.
- **Dynamic resolution / upscaling**: lower render resolution under load, upscale. *Check:* holds frame time; quality floor stated.
- **Variable rate shading (VRS)**: shade fewer pixels in low-detail regions. *Check:* savings vs visible blur.
- **Profiling / GPU timers**: measured cost per pass. *Check:* timers around every pass; report per path.
- **Overdraw**: pixels shaded more than once. *Check:* overdraw view; transparent layers counted.
- **Thermal throttling**: device slows down when hot. *Check:* 20+ minute soak test; sustained, not first-minute, numbers.

## Light

- **PBR (physically based rendering)**: lighting and materials that follow physics and conserve energy. *Check:* material values inside real-world ranges.
- **Linear colour space**: lighting maths on linear values, gamma only at output. *Check:* textures tagged sRGB vs linear correctly.
- **HDR rendering**: light values beyond 0-1, tone-mapped at the end. *Check:* float render targets; sun and sky at real ratios.
- **Global illumination (GI)**: light bouncing off surfaces onto others. *Check:* coloured bounce under overhangs and in rooms.
- **Multi-bounce GI**: more than one bounce. *Check:* interiors not black away from openings.
- **Path tracing**: random light paths per pixel, the reference for correct light. *Check:* converges to ground truth; use to judge real-time approximations.
- **Ray tracing (hardware ray queries)**: GPU tests rays against scene geometry. *Check:* feature switch; cost per ray type.
- **BVH / BLAS / TLAS**: bounding-volume trees for ray tracing (per mesh / per scene). *Check:* build and refit cost per frame.
- **Radiance cache / irradiance cache**: stored lighting reused across pixels and frames. *Check:* lag on light changes; leaks.
- **DDGI (dynamic diffuse GI probes)**: grid of probes updated by rays. *Check:* light leaks through thin walls.
- **Surfels**: small surface discs caching lighting. *Check:* coverage and stability.
- **Voxel GI**: lighting traced through a voxel copy of the scene. *Check:* resolution vs leaks.
- **Screen-space GI (SSGI)**: bounce from what is on screen only. *Check:* disappears at screen edges and behind objects.
- **ReSTIR (DI / GI)**: reuses good light samples across pixels and frames. *Check:* many-light scenes converge with low noise.
- **Importance sampling**: shoot more rays where light contributes most. *Check:* noise per sample count.
- **Next-event estimation**: sample lights directly at each bounce. *Check:* small bright lights converge fast.
- **Russian roulette**: randomly end low-value paths, unbiased. *Check:* same mean, less cost.
- **Light probes / reflection probes**: baked or captured lighting at points. *Check:* placement density; blend seams.
- **Image-based lighting (IBL)**: lighting from an environment image. *Check:* pre-filtered by roughness; matches sky.
- **Area lights**: lights with size, giving soft highlights and shadows. *Check:* highlight shape matches emitter.
- **Photometric lights / IES profiles**: real lamp intensity and beam shape. *Check:* lumens/candela, IES pattern on walls.
- **Light clustering / tiled lighting**: bin lights per screen tile or 3D cluster. *Check:* overflow per cluster; cost vs light count.
- **Emissive surfaces**: surfaces that give off light. *Check:* do they light their surroundings or only glow?
- **Caustics**: focused light through or off water and glass. *Check:* present where expected; not noisy.
- **Physically based sun and sky intensity**: real lux values for sun and sky. *Check:* sun:sky ratio at the time and place; exposure in EV.

## Shadows and darkness

- **Shadow maps**: depth from the light's view. *Check:* resolution per metre on screen.
- **Cascaded shadow maps**: several shadow maps at growing distances. *Check:* cascade seams; far shadow quality.
- **Virtual shadow maps**: very large sparse shadow map paged on demand. *Check:* page budget; cache invalidation cost.
- **Ray-traced shadows**: shadows by tracing to the light. *Check:* soft penumbra by light size; denoise stability.
- **PCF / PCSS soft shadows**: filtered and contact-hardening soft shadows. *Check:* sharp at contact, soft far away.
- **Contact shadows**: short screen-space rays for small-scale shadows. *Check:* objects sit on the ground.
- **Shadow bias / acne / peter-panning**: offset to stop self-shadow stripes, too much and shadows detach. *Check:* no stripes, no floating.
- **Ambient occlusion (SSAO / GTAO / RTAO)**: darkening in creases where sky light is blocked. *Check:* subtle, only on indirect light.
- **Specular occlusion**: reflections dimmed in occluded areas. *Check:* no glowing reflections in crevices.
- **Bent normals**: the average unoccluded direction, for better AO and lighting. *Check:* used in indirect lookup.
- **Capsule shadows (characters)**: soft character shadows from capsule proxies. *Check:* characters grounded in indirect light.

## Materials and surfaces

- **BRDF**: how a surface reflects light by direction. *Check:* one model used consistently.
- **GGX / microfacet model**: standard specular model with long highlight tails. *Check:* roughness maps to highlight size sensibly.
- **Multi-scatter / energy compensation**: restores energy lost at high roughness. *Check:* rough metals not too dark.
- **Clear coat**: second specular layer (car paint, varnish). *Check:* two highlights visible.
- **Sheen**: soft rim reflection of cloth and velvet. *Check:* rim brightening at grazing angles.
- **Anisotropy**: stretched highlights (brushed metal, hair). *Check:* highlight follows the tangent direction.
- **Subsurface scattering (SSS)**: light entering and exiting elsewhere (skin, wax, leaves). *Check:* red ears in backlight; soft shadow edges on skin.
- **Translucency / transmission**: light passing through thin or clear surfaces. *Check:* backlit leaves glow.
- **Thin-film interference**: rainbow tints (soap, oil, coated lenses). *Check:* hue shifts with angle.
- **Fresnel**: reflections stronger at grazing angles. *Check:* water and floors mirror-like at low angles.
- **Roughness / metalness workflow**: standard PBR texture set. *Check:* metal is 0 or 1 except at transitions; albedo in valid range.
- **Normal mapping**: per-pixel surface direction from a texture. *Check:* correct tangent space; no inverted green channel.
- **Parallax occlusion mapping (POM)**: fake depth by marching a height map. *Check:* silhouettes stay flat; cost per pixel.
- **Displacement / tessellation**: real geometry moved by a height map. *Check:* silhouettes show the detail.
- **Detail maps**: small tiling textures added up close. *Check:* fade in at near distance.
- **Triplanar mapping**: project textures from three axes, no UVs. *Check:* no stretching on cliffs; blend zones.
- **Texture bombing / anti-tiling**: randomize tiles to hide repetition. *Check:* no visible grid from a distance.
- **Decals**: projected details (stains, cracks, markings). *Check:* sort order; no stretching on edges.
- **Weathering / wear masks**: dirt, rust and wear where they would form. *Check:* driven by curvature, AO, height, exposure.
- **Wetness / puddles**: darker albedo, lower roughness, standing water. *Check:* puddles in low spots only.
- **Snow / dust accumulation**: build-up on upward faces. *Check:* driven by world normal and occlusion.
- **Texel density**: texture pixels per metre. *Check:* consistent across neighbouring assets.
- **Virtual texturing**: page huge textures on demand. *Check:* page-in lag; feedback cost.
- **Scanned / photogrammetry materials**: captured from real surfaces. *Check:* lighting removed from albedo.
- **Material layering / blending**: combine materials by masks. *Check:* blends follow height, not linear fades.

## Reflections

- **Screen-space reflections (SSR)**: reflect what is on screen. *Check:* missing reflections at edges; needs fallback.
- **Ray-traced reflections**: trace reflected rays. *Check:* cost per roughness; denoise stability.
- **Planar reflections**: render the scene mirrored for flat surfaces. *Check:* doubles draw cost; use sparingly.
- **Reflection probes / box projection**: cube maps fitted to rooms. *Check:* reflections line up with walls.
- **Glossy reflections**: blurred by roughness. *Check:* blur grows with roughness and distance.
- **Hybrid reflections**: SSR, then ray trace, then probe fallback. *Check:* no visible seams between tiers.

## Sky, air and water

- **Physically based sky / atmospheric scattering**: sky colour from Rayleigh and Mie scattering. *Check:* matches time of day and sun height.
- **Aerial perspective**: distant objects fade toward sky colour. *Check:* far hills bluer and lighter.
- **Volumetric fog / froxels**: fog in a frustum-aligned 3D grid. *Check:* light shafts and local lights in fog.
- **God rays / light shafts**: visible beams through gaps. *Check:* come from volumetrics, not a post effect, where possible.
- **Volumetric clouds**: raymarched 3D clouds. *Check:* lit from the sun; shadows on ground.
- **Participating media**: anything light scatters through (fog, smoke, water). *Check:* absorption and scattering coefficients stated.
- **Height fog**: fog thicker near the ground. *Check:* falloff with height.
- **Rain / rain streaks / splashes**: particles plus wet surfaces. *Check:* streaks lit by lights; splashes on ground.
- **FFT ocean**: wave spectrum simulated by Fourier transform. *Check:* wind speed and fetch drive the spectrum; no visible tiling.
- **Foam / whitecaps**: white water on crests and shores. *Check:* from wave steepness, decays over time.
- **Shoreline wetness**: darker, glossier sand above the waterline. *Check:* band follows wave reach.
- **Underwater scattering / absorption**: colour shift and murk with depth. *Check:* reds vanish first; visibility in metres.
- **Refraction**: bending of light through water and glass. *Check:* distortion strength matches depth.

## Camera

- **Tone mapping (ACES / AgX)**: maps HDR light to display range. *Check:* highlights roll off without hue shifts.
- **Exposure / eye adaptation**: auto brightness like an eye or camera. *Check:* speed and limits in EV; no pumping.
- **Colour grading / LUT**: final colour look. *Check:* applied after tone mapping; neutral LUT is identity.
- **White balance**: neutral greys under the scene's light. *Check:* grey card reads grey.
- **Physical camera (aperture, shutter, ISO)**: exposure and effects from real camera settings. *Check:* DOF and blur follow the settings.
- **Depth of field / bokeh**: focus falloff and blurred highlight shapes. *Check:* foreground and background handled; no halos.
- **Motion blur**: blur from movement during exposure. *Check:* per-object; shutter-based length.
- **Bloom / glare**: bright light spreading. *Check:* energy-conserving and subtle.
- **Lens flare**: internal lens reflections from bright sources. *Check:* only when a bright source is on screen.
- **Chromatic aberration**: colour fringes at edges. *Check:* subtle, edges only; off switch.
- **Vignetting**: darker corners. *Check:* subtle.
- **Film grain / sensor noise**: fine noise like real cameras. *Check:* luminance-weighted, temporally varying.
- **Lens distortion**: barrel or pincushion. *Check:* matched to the reference lens.
- **Halation**: red glow around bright edges from film. *Check:* only for film looks.
- **Image stability**: no flicker, crawl or swimming. *Check:* static camera capture over seconds is stable.

## Anti-aliasing and temporal

- **TAA (temporal anti-aliasing)**: jitter and accumulate frames. *Check:* stable edges without blur.
- **TAAU / temporal upscaling**: TAA that also raises resolution. *Check:* detail at upscaled output vs native.
- **MSAA / FXAA / SMAA**: multisample and post-process AA. *Check:* cost and quality vs TAA.
- **Ghosting**: trails behind moving objects from stale history. *Check:* capture a moving object on a contrasting background.
- **Disocclusion**: newly revealed pixels have no history. *Check:* noisy or blurry edges behind moving objects.
- **Motion vectors**: per-pixel motion for temporal effects. *Check:* correct for skinned, animated and vertex-moved geometry.
- **Denoising (SVGF / a-trous)**: clean noisy ray-traced results. *Check:* detail preserved; no blotches; history stable.
- **Specular aliasing**: shimmering highlights on bumpy shiny surfaces. *Check:* roughness raised from normal variance (Toksvig / LEAN).
- **Mip mapping**: pre-filtered smaller textures for distance. *Check:* no moiré far away.
- **Anisotropic filtering**: sharp textures at grazing angles. *Check:* 8-16x on ground.
- **Temporal stability / flicker**: frame-to-frame changes on static scenes. *Check:* frame difference on a still camera near zero.
- **Blue noise / dithering**: noise with no low-frequency clumps. *Check:* used for sampling and banding removal.

## Geometry and detail

- **Virtualized geometry / meshlets**: tiny clusters streamed and culled on the GPU. *Check:* triangle density near one per pixel.
- **Mesh shaders**: GPU stage that emits meshlets directly. *Check:* hardware support and fallback.
- **Alpha to coverage**: MSAA-friendly cutout edges. *Check:* soft foliage edges without sorting.
- **Alpha testing vs alpha blending**: cut out vs see-through. *Check:* cutouts for foliage, blend only for glass and particles.
- **Order-independent transparency**: correct layering without sorting. *Check:* overlapping glass and smoke look right.
- **Hair and fur strands**: individual strands or cards. *Check:* shading model and LOD.
- **Cloth simulation**: fabric moved by physics. *Check:* no tunnelling; stable at frame drops.
- **Skinning / blend shapes**: bone and morph deformation. *Check:* volume at joints; corrective shapes.
- **Silhouette detail**: shape against the sky or background. *Check:* no straight lines where real things are irregular.
- **Bevelled edges / edge wear**: rounded edges that catch light. *Check:* highlight on every hard edge.

## Nature

- **Foliage translucency**: light through leaves. *Check:* backlit canopy glows yellow-green.
- **Wind animation (trunk, branch, leaf)**: layered sway at different frequencies. *Check:* gusts propagate; no synchronized swaying.
- **Grass blades**: individual blades or clumps, not flat cards. *Check:* density and LOD vs distance.
- **Procedural scattering**: rules place rocks, plants and debris. *Check:* slope, height, moisture and spacing rules.
- **Biome / ecotope rules**: which plants grow where. *Check:* matches real species distributions for the place.
- **Tree growth models (space colonization, L-systems)**: grow branching structure procedurally. *Check:* branch angles and taper match the species.
- **Leaf litter**: fallen leaves under trees. *Check:* density follows canopy and wind.
- **Terrain blending**: rocks and objects merging into ground. *Check:* no hard line where object meets terrain.
- **Erosion / hydrology**: terrain shaped by water flow. *Check:* valleys drain; rivers run downhill.

## Audio

- **Spatial audio / HRTF**: 3D positioning, head-related transfer for headphones. *Check:* above/below and front/back distinguishable.
- **Occlusion / obstruction**: muffling by walls and objects. *Check:* low-pass through walls.
- **Reverb zones / convolution reverb**: room acoustics. *Check:* street, tunnel and room sound different.
- **Doppler effect**: pitch shift from relative motion. *Check:* passing cars.
- **Ambience beds**: layered background sound per area. *Check:* never silent; smooth crossfades.
- **Randomized variation (pitch, volume)**: avoid machine-gun repetition. *Check:* no identical back-to-back samples.
- **Audio LOD**: cheaper sound far away. *Check:* voice count vs distance.
- **Adaptive / dynamic music**: music follows game state. *Check:* transitions on beat; layers by intensity.
- **Sound priority / voice limiting**: cap simultaneous sounds by importance. *Check:* important sounds never culled.

## Production and quality

- **Kill switches / feature flags**: turn a feature off to get the old output. *Check:* off equals previous output.
- **A/B captures**: matched before and after images. *Check:* same pose, time, settings and build flags.
- **Blind review**: judges pick without knowing which is new. *Check:* randomized, labels hidden, verdict recorded.
- **Reference matching (photo targets)**: compare against real photos. *Check:* side by side at the same view and light.
- **Look development**: tuning materials and light in a controlled scene. *Check:* turntable under neutral and target light.
- **Telemetry / heatmaps**: record where players go and what they do. *Check:* privacy reviewed; question decided before collecting.
- **Playtesting**: watch real players. *Check:* observe silently; note where they stall.
- **Crash reporting**: automatic crash capture with stacks. *Check:* symbolicated; grouped; rate per session.
- **Bisecting regressions**: binary search over commits for the one that broke it. *Check:* reproducible test first.
- **Visual regression testing**: automated image comparison in CI. *Check:* tolerance and masked regions stated.
