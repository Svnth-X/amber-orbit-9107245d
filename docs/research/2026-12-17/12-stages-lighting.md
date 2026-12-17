# Worker 12: stages, scenery and lighting

Audit target: ff46c7b, loader 1.6.0 / converter 1.8.10. Read-only review of current files, original pack text and saved XML data. Only this report was intentionally written. No Studio, Frost, live client, original script, binary, test runner, exporter or generator was executed. Small standard-library Python readers parsed XML/JSON and computed hashes in memory.

The polished 3D maps and 3D avatars outside Aire are the accepted direction. Different meshes, palettes and scenery composition are not defects by themselves. Findings below concern lost event meaning, adapter behavior and evidence gaps; every proposed correction retains that direction.

## Evidence identity

Paths below are relative to the repository unless prefixed `SRC/`. `SRC/` means `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`.

| Evidence | SHA-256 |
| --- | --- |
| `runtime/fnfmodtest_loader.luau` and `build/deployed-fnfmodtest_loader-1.6.0.luau` (identical) | `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` |
| `build/StageRehearsalFull.rbxlx` | `3518cbc0322391958fe26d15f169ebf0fbc7301b711168747f0107b1c81010c3` |
| `build/map-upgrade-1.6.0/StageMaps/StageLook.studio.luau` | `608caeacc5964a3f6f52969b6c1d620648e7da26f6675645ec56faaa8e99f164` |
| `tools/export_studio_maps.py` | `4bccbcbbb9763246a2d9e6003d74c2a00ce55d27cbef75661eeead1e00abd794` |
| `tools/stage_rooms.py` | `a5a0ab9819d9bf7615d2869d57b830a442c797cde2ef5e663a36e7c9a3aadee0` |
| `converters/stage_scenes.py` | `40016647e314de7be43cbfba61b19fdf71137bbbc21fbf68e8c65c1ad3271878` |
| `build/StageMaps/index.json` | `f1b1c32df8f0423803acd3ca3610a13be6e5866350710001bf75f03f60167ba1` |
| `build/map-upgrade-1.6.0/StageMaps/export-report.json` | `2a145f16a527c488a2fb64d5856caeaef57d474b19f46e8b0baf01fea9503425` |
| `build/stage-upgrade-1.6.0-transition-verification.json` | `661b93d9884ba3f3d6cc2de38bfc919983bebfbd8c14a17158d928ca09ee5ac0` |

Original source identities used below:

| Alias | Original path under SRC | SHA-256 |
| --- | --- | --- |
| Forest | `nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/stages/Forest.lua` | `0df560baab849f9678978ae7818aa4957f0eb6daf5942f5c33dcfbedd199e56f` |
| Blue events | `Pibby Rescript (PC)/mods/Pibby Rescript/data/blueballed/events.lua` | `733cc927454892e05fb953e3abd2b460218336dcdaa97d3d87de773b854bc551` |
| Blue stage | `Pibby Rescript (PC)/mods/Pibby Rescript/stages/bfbg.lua` | `eaa27f41c7539ca49831f0ff96426aa88ab008d08c38a1da2fad678bc31dbf93` |
| Guardian cue | `FNF x Gameoverse/bin/mods/GameOverse/data/game-guardians/fondo.lua` | `4a2f7372e61e8c29f4a52f22fa7b14248a4e89df9e736130f555f858810ac907` |
| Guardian stage | `FNF x Gameoverse/bin/mods/GameOverse/stages/stage2.json` | `4065eaea2a9197ec7542c63204a9a433a994622b3c62c67a3153f0f0b6a698c2` |
| Izzy | `yerman/mods/stages/izzybg.lua` | `9d30087e6a523049a541e0bdafeebb83bf6519f5e8bcd1180f009d19bfaec746` |

The saved place's `PFNStagePlayer` source was decoded as text only: normalized UTF-8 source SHA-256 `4f9ffaf23cc1462d3d44d65da19f459ef07a56fd0c5bf39c363252d04c2974a0`. References to its line numbers refer to that embedded source, not XML line positions.

## Findings

### STAGE-01 | High | Nocturnal chase/approach phases collapse to a black room

**Affected:** Nocturnal Protocol / Hard, opening approach from 10 s; steps 608–735 (96000–116210.526 ms), 992–1119 (156631.579–176842.105 ms), and 1120–1247 (176842.105–197052.632 ms).

**Source:** Forest:33–73 creates two independently animated pursuers and the custard object; 133–160 reveals the first pursuer while removing the forest, then restores the opponent; 191–234 grows the custard and reveals the second pursuer; 237–334 drives opening growth, health-dependent pursuit scale and custard fall; 338–375 responds to opponent notes and beats. These are time/health/visibility semantics, not a requirement to retain sprite art.

**Runtime:** `converters/stage_scenes.py:361–363` emits only seven room replacements; `runtime/fnfmodtest_loader.luau:2615–2635,2692–2705` has motion adapters for Ena, Fracture and GuardianRed, none for Forest/DeadLight; `StageCallbacks` at 4661–4856 implements Firebrand. The Nocturnal custard code at 4341–4392 and 4469–4479 supplies collection/ending gameplay, not the staged pursuers or falling custard. The scene cue export at `converters/stage_scenes.py:419–425` retains the screen effect and ending images but not these actors.

**Behavior:** correctly timed `DeadLight` swaps remove the environment, but do not reproduce the health-sensitive threat replacing it. Forest5 is present during the custard approach without that animated prop. This is a substantial incomplete port even though map-name boundary checks pass.

**Fix within 3D policy:** author 3D chase actors/prop, with named source-relative pivots, phase visibility, note animation and health-distance/scale response; preserve the selected 3D avatars and adapt their visibility/growth separately. Keep missing actions explicitly reported until implemented.

**Required proof:** sample steps 607/608/735/736/991/992/1119/1120/1247/1248 at low/high health, including forward play, seek, replay and Stop; verify threat visibility and scale respond to health and notes. Capture both chase phases with notes visible. Existing transition JSON only establishes selected map/palette, not this behavior.

### STAGE-02 | High | Blueballed pre-transition fades and late finale motion are missing

**Affected:** all three Blueballed difficulties; Curtains, Motorway, RailYard and Attic exits, fracture evolution and FinalSignal.

**Source:** Blue events:274–277 fades stage scenery for 1.36 s at step 1680; 333–346 does the same at 1936; 402–410 at 2192. The replacement scenes appear at 1696, 1952 and 2208. Lines 493–538 distinguish crack introduction from subsequent loop states at steps 2540, 2612 and 2666. Lines 565–566 move `Ffg1` over 11 seconds at step 2848. Blue stage:338–363 pulses rail windows and triggers attic lightning within their specific stage intervals.

**Runtime:** `converters/stage_scenes.py:354–358` retains scene-entry boundaries and four fracture stages; `runtime/fnfmodtest_loader.luau:2924–2950` mounts the replacement and destroys the old room in one switch. `StageScenery.transition` at 2593–2604 only assigns a post-entry lighting blend (usually 210 ms, fracture 115 ms). `StageScenery.mount/draw` at 2615–2705 has no Motorway/RailYard/Attic/FinalSignal handlers, and only the separately named `Philly` gets window cycles. The scripted export at `converters/codename_to_afn.py:2100–2116` provides zoom/shake/end fade but not these scenery actions.

**Behavior:** a room-ID-correct sequence still hard-replaces opaque scenery after the original fade should have begun. The last stage is static where the source foreground rises; rail/attic responses and crack introduction-to-loop phases are absent. Mesh redesign does not require losing these timing beats.

**Fix within 3D policy:** export semantic scenery tracks for outgoing-room opacity, crack activation/settling, rail lights, lightning and finale prop motion. Fade the owned 3D scenery, independently of notes/HUD. Retain existing polished meshes.

**Required proof:** verify outgoing geometry alpha from steps 1680→1696, 1936→1952 and 2192→2208; inspect 2540/2612/2666 and step 2848+0/5.5/11 s; prove rail/attic effects obey interval and motion settings. Compare actual rendered clips, not just map/palette samples.

### STAGE-03 | Medium | Lighting transitions cannot be reconstructed by seeking within the current map

**Affected:** any nonzero transition, including Forest2/3/4/5, GuardianRed and longer Blueballed entries.

**Source/reference:** Studio StageLook:131–151 evaluates the transition at every draw from song time and template attributes. Its saved player calls `StageLook.draw(...get("transition",ms,nil)...)` at embedded lines 814–815.

**Runtime:** loader:2733 clears `ctx.stageLightingTransition` permanently at completion; 2965–2972 computes the desired transition but passes it to `switchStageMap` only if the map name changes. Seeking from Forest4 at `136421.053+1000` back to `136421.053+210` keeps the same map and the completed target lighting. Expected halfway smoothstep is 0.5; the actual control flow retains 1.0. A seek earlier within a still-active transition can recompute, but a completed transition cannot.

**Fix:** derive lighting state from the selected boundary and song time on every synchronization, or restore the descriptor when time re-enters its interval even if the map remains unchanged.

**Required proof:** complete a 420 ms blend, seek back to +210 ms without crossing a map boundary, and assert all blended values against midpoint; repeat with GuardianRed +105 ms and forward again. `tests/test_stage_upgrade.py:48–70` selects cues but does not test this completed/same-map path. The saved boundary check crosses map boundaries and records map/palette only.

### STAGE-04 | Medium | The workspace adapter discards authored fog opacity and changes its distance scale

**Affected:** profiled maps, especially Forest/Forest2 and Ena; potentially foreground/avatars as well as distant scenery.

**Source/reference:** Studio StageLook:54–67 uses a capped per-surface blend: depth from the stage camera, smoothstep, multiplied by `FogOpacity`; excludes Floor/SkyVault/Horizon and Neon, and excludes signal-stage material grading. Forest profile has `FogStart=22`, `FogEnd=54`, `FogOpacity=.88`; Forest2 has 19/51/.91; Ena 31/64/.38. These values are preserved in the export report/model attributes.

**Runtime:** loader:2537–2539 includes FogStart/End/Color but omits FogOpacity; 2755–2758 copies the raw distances into global lighting. Geometry is rescaled by `clone:ScaleTo(1.5)` at 2902, without corresponding conversion of those distances. No scoped scenery fog equivalent is applied. The original depth/color operation is therefore replaced by a different global operation and `.38` and `.91` are indistinguishable if other fog fields match.

**Behavior proven:** the authored cap and surface exclusions are lost; distances are not scaled with geometry. Exact resulting visual severity is unmeasured. This is an adapter contract mismatch, not proof that every new room looks bad.

**Fix:** define explicit workspace profile semantics and convert distances for the actual stage/camera scale; retain a capped scenery fog mechanism where required, or author/review separate workspace fog values. Do not silently equate the viewport fields with an identical world-space look.

**Required proof:** compare near/middle/far patches and avatar/floor visibility in Forest, Forest2 and Ena at the real camera position and 1.5 scale. Test two otherwise identical profiles with different FogOpacity. Render proof is necessary beyond attribute equality.

### STAGE-05 | Medium | Void profiles lack the rehearsal's explicit black presentation rule

**Affected:** DeadLight intervals in Nocturnal and any Black room route.

**Source/reference:** saved player embedded lines 365–368 sets the viewport background and explicitly hides the rendered room when `Grade=="void"`; StageLook:44 also refuses a void look. Forest:118/135/212 removes the forest at those phases.

**Runtime:** loader:2608 only checks ProfileVersion, not void; 2755–2774 applies the profile; 2855–2866 preserves authored black material but mounts all geometry. DeadLight contains Floor, 16 Sweep parts, Cyclorama, Canopy and two Wings. Its profile still carries environment diffuse/specular .19/.14. `prepareStageSurroundings` at 3430–3487 hides a named subset of booth meshes and parks Map/Shop, rather than establishing a scene-wide black presentation contract. This does not prove a visible leak in the current client, but it removes the reference's explicit guarantee.

**Fix:** define a dedicated void presentation mode that guarantees the intended black environment around the 3D actors while retaining the chase sequence from STAGE-01, preserving notes/HUD and restoring the prior state on exit. Verify native stage leftovers, sky and reflective avatar accessories rather than assuming black parts establish black output.

**Required proof:** capture both normal camera extremes during each DeadLight interval with bright native environment and reflective accessories; assert retained notes and intended 3D actors. Geometry counts and ProfileVersion cannot establish black pixels or absence of occlusion/leaks.

### STAGE-06 | Medium | OpenField loses the Studio's light-cue tint response

**Affected:** Shelixir / OpenField from its 37600 ms Blammed Lights cue.

**Source/reference:** Studio StageLook:153–155 sets the room image tint to `look.tint:Lerp(colors[id],.43)` while a light is active, restoring the authored tint otherwise. It separately updates lantern emitters at 156. The runtime preserves those emitter equations at loader:2667–2677.

**Runtime:** loader:2765 fixes PFNStageGrade TintColor to the authored profile, and `StageScenery.draw` never updates that grade. `applyStageGlow` at 2344–2394 adds another global color effect with the full cue color and a black map Highlight. That pre-existing glow adapter is not the .43 room-only blend; it also affects the avatars/world. Thus the copied lantern response exists, but the authored room tint response is not carried over as specified.

**Fix:** compose the source glow and authored room grade deliberately in the 3D renderer, avoiding accidental double tint. Establish expected scenery/avatar colors for the enabled state and reduced-motion state rather than describing both implementations as equivalent.

**Required proof:** compare OpenField before/after 37.6 s, after on/off/on and in reduced motion; measure grade/highlight/lantern state and capture scenery plus avatars. The recorded user-approved older glow establishes approval of that earlier effect, not pixel or semantic equivalence to the newer Studio tint.

### STAGE-07 | Medium | Legacy map regeneration can overwrite the promoted 3D library with older backdrop rooms

**Affected:** future regeneration through `tools/stage_rooms.py`, including Forest variants, Guardian maps and generic rooms.

**Source/runtime:** `tools/export_studio_maps.py:56–126` deliberately exports the saved authoritative models; `tools/stage_rooms.py:369–395` still creates sampled floor/walls plus a Decal-backed plane for generic scenes. Its `export_map` at 415–428 writes directly to `build/StageMaps/<name>.rbxmx`. It contains none of the current profiled XML preservation path. Loader:2855–2865 then treats regenerated unprofiled rooms as legacy and changes shadows/black colors; 2776–2789 falls back to day/night lighting.

**Behavior:** current promoted files are correct copies, but running the legacy generator against the same destination can undo the user-selected full 3D maps and profile semantics. This is a reproducibility hazard, not a current deployed-model mismatch.

**Fix:** protect the promoted output from legacy generation or make the authoritative saved-model export an explicit promotion step with hash/profile checks. Retain the chosen 3D assets; do not restore backdrop generation as the final art path.

**Required proof:** exercise rebuild/promotion into a disposable location in a separately authorized task; assert 93 expected models, 89 profiles, no backdrop Decals/scripts, expected source hash and unchanged 113 routes/62 changes. Do not run that writer over this checkout during audit.

## Confirmed preservation and non-findings

- Read `HANDOFF.md` and `TODO.md`. Their caveats about full-song lighting and Nocturnal endings remain justified.
- Independently parsed all 93 live-build model XML trees and compared them with the saved place's StageMaps models, normalizing only whitespace. All 93 matched, including properties, attributes, nested folders and reference values. All 93 `build/StageMaps` file hashes also matched the candidate export report. Counts are 26,805 Parts, 136 PointLights and 89 ProfileVersion 3 models across 113 routes/62 changes. This establishes data transfer, not rendered fidelity.
- `tools/export_studio_maps.py:81–106` restricts exported classes, validates anchored parts/internal references and preserves used SharedStrings. No evidence here of the exporter inventing geometry or dropping StageLook attributes.
- The map-time selection for all three Blueballed charts matches the reviewed source scene entries: steps 416/672/800/1184/1568/1696/1952/2208/2464/2528/2600/2656/2722/2724. Nocturnal's seven boundaries match steps 318/335/608/736/864/992/1120. Guardian's red reveal at beat 532 maps to 188571.429 ms. Correct map entry timing does not discharge STAGE-01/02.
- Guardian stage JSON:95–202 defines the red sky/city and two animated laser layers; Guardian cue:1–6 reveals those four layers at beat 532. Its 3D GuardianRed replacement and animated Rift interpretation preserve the broad cue meaning. The lack of literal sprite sheets is intentional art translation, not a defect. Rifts use source time `ms*.0048-phase`, matching saved player embedded lines 808–810.
- Ena and Fracture home transforms are made relative to the mounted frame; stored source-space pivots are converted through the source pivot and scale at loader:2629–2632. Draw applies translation in mounted axes and scaled displacement at 2692–2704. For the current identity-oriented source anchor basis, this is the appropriate translation/rotation structure. No pivot/scale defect is established by this review. Arbitrarily rotated future source bases would need explicit vector-basis conversion coverage.
- Firebrand's eight kiln-light patterns at loader:2681–2689 match saved player embedded lines 817–829. Reduced motion becomes a steady .53 glow. Existing tests cover the five modes; no new execution was performed here.
- Authored models retain black colors, lamps and CastShadow because SceneVersion 2 bypasses legacy alterations. Lighting capture/restoration includes fog/global shadows and prior post-effect flags; atmosphere density/haze/glare restoration is present at loader:2742–2749,2792–2808. That is useful cleanup coverage and does not establish viewport/world lighting equivalence.
- Izzy:172–178 removes dark/cloud overlays and reveals additional scenery at step 128. Both new Izzy profiles are midday (Izzybg ClockTime 13.35, Izzyday 11.1). The older night/day screenshot evidence does not validate them. Because the user accepted redesigned art, this alone is recorded as a source-mood comparison still needed, not an instruction to revert the maps or a demonstrated runtime bug.

## Proof limits and follow-up

`build/stage-upgrade-1.6.0-transition-verification.json` contains 248 boundary samples with map and palette strings, plus seven reduced-motion stability records. It does not measure blended Lighting/grade values at intermediate transition times, source-relative appearance, native camera framing, black output, occlusion, shadows or complete original callback semantics. `tests/test_stage_upgrade.py:104–157` checks midpoint interpolation and restoration on mocked data, but does not cover same-map re-entry after completion, real world rendering, fog opacity or light direction.

Viewport `LightColor`, `LightDirection`, `ViewportAmbient` and `SkyColor` are consumed directly by the saved player at embedded lines 358–367; the runtime instead applies global Ambient/ClockTime/OutdoorAmbient and a ColorCorrectionEffect. Their numerical equivalence should not be presumed. The report does not label different global sun rendering as an automatic art defect; comparison captures at real camera angles are the remaining proof.

Stage wrappers and native occlusion need rendered verification: the runtime disables collision/query/touch for cloned geometry and preserves authored shadows, but neither that nor the legacy builder's central-volume assertions (`tools/stage_rooms.py:73–80`) proves visibility through the native camera's complete movement/zoom envelope. In particular, those old assertions were not run on the new authored geometry. No claim of a current blocked camera is made.

Recommended next verification order: Nocturnal semantic actors, Blueballed outgoing fades/finale motion, same-map lighting seek regression, then controlled workspace captures for fog/void/OpenField and remaining source mood. All fixes should retain the polished 3D maps and avatars. No full visual pass or fresh runtime test result is claimed by this audit.
