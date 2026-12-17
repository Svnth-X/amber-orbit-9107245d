# Modcharts and lanes: source-to-player audit

Research worker 03/15. Baseline `ff46c7b1b6ee3674ee8372ef5c197ed8dc6c12c0`, loader 1.6.0, converter 1.8.10. Inspection date: 2026-12-17.

## Scope and evidence standard

This is a static audit of original scripts, exported data, both player implementations, retained native decompiles, tests and named historical observations. No original script or binary was executed. No Studio, Frost or live client was accessed. Only this report was written. Read-only Python snippets parsed JSON, resolved source paths, hashed source text and counted records; they did not import project modules or run conversion/tests.

Paths below use these roots:

- `S/`: `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`.
- `C/`: `C:/Users/Administrator/Desktop/PFN Custom FNF songs/FNFModTest (Uses Codename Engine)/`.
- Repository-relative paths otherwise refer to `C:/Users/Administrator/Desktop/PFN Custom FNF songs/`.
- `A/`: `S/airemuertohotfix/AIREMUERTOHOTFIX/mods/AIRE MUERTO/`.
- `F/`: `S/frenemy update possibly/`.
- `Y/`: `S/yen/assets/shared/`.
- `R/`: `S/yerman/mods/`.
- `T/`: `S/simpgirl/SIMPGIRL STAHEN REDMIX V1/assets/stahenenginegames/sundaynightredemption/`.

Read `HANDOFF.md` and `TODO.md`, especially `TODO.md:17`, `TODO.md:31`, `TODO.md:38` and `HANDOFF.md:23`. Their pending work is consistent with missing consumers; completion labels elsewhere do not supersede the code paths below. `docs/fidelity-audit.json` describes loader 1.5.10, so it was used as a source index and cross-check, not as proof of 1.6.0 behavior. Working loader and archived `build/deployed-fnfmodtest_loader-1.6.0.luau` are distinct artifacts; findings cite the inspected working file at this baseline.

Source coverage: resolved every one of the 725 manifest script records against extracted releases or C/, with SHA-256 matching the manifest. A case-insensitive scan for `strum|receptor|noteTween|middle.?scroll|camNotes|scrollSpeed|hitbox` matched 201 records. These include comments, UI sprite hitboxes, unused events and unselected songs. This is a complete inventory scan, not a claim of complete semantic review of 725 scripts. Focused semantic reads covered all script hashes that generate the requested five visual rules, their active callbacks and the additional findings below. The source-script inventory includes duplicate content at different paths.

All 14 manifests and 113 chart files were considered for routing/counts. There are 97 songs. Independent parent counts agree with the rule counts below. Counts are chart difficulties, not unique songs or event firings.

Intentional policy: retain 3D avatars and maps outside Aire Muerto. Only Aire's four songs use imported character sprites and hide 3D actors. Yerman Angela/Sofia character overlays remain deliberately omitted. Do not “repair” source parity by importing those character overlays or replacing all 3D rooms with 2D stages. Lane position, note visibility, note camera movement and source stage lighting are separate from that policy (`HANDOFF.md:144`, `HANDOFF.md:203`; loader `runtime/fnfmodtest_loader.luau:7065`).

Severity: High means a confirmed missing or contradictory gameplay-visible route; Medium means missing choreography or extraction fidelity; Low means limited evidence or a preview-only interaction defect. Static consequences are identified as static conclusions. No finding below is a new live reproduction.

## Exported rules and actual consumers

`converters/codename_to_afn.py:2365` calls `stage_scenes.gameplay`; `converters/stage_scenes.py:36` builds the rules. Per-song hashes are assembled from the resource directory, its scripts and matching stage (`converters/codename_to_afn.py:2650`). The loader reads `diffEntry.gameplay` at `runtime/fnfmodtest_loader.luau:6916`, but reading a table is not consuming each field.

| Rule | Exported charts | Original source | Rehearsal implementation | Loader 1.6.0 |
| --- | ---: | --- | --- | --- |
| `hideOpponent` | 25 | Forest; selected Yerman song/stage callbacks | `runtime/StageRehearsal.client.luau:681`, `:696`, `:710` | No field reference; startup forces `DisableOpponentStrums=false` at `:7061` |
| `centered` | 3 | `Y/data/17-tax/Middle.hx:5`, `Y/data/furdevil/Middle.hx:9`, `Y/data/sebone-conditioning/scripts/Middle.hx:5` | Converted to `track.single` at `tools/stage_rehearsal.py:553`; X positions at rehearsal `:685` | No field reference or song-specific middle-scroll setting |
| `laneWave` | 1 | `A/stages/delgado.lua:28`, `:54` | Rehearsal `:676`, `:687` | No field reference |
| `laneShake` | 3 | `F/data/Shatan/shatanScript.lua:131`, `:223`; identical Shatanr copy | Rehearsal timeline `:223`, drawing `:680`, `:691` | No field reference |
| `lightPulse` | 5 | `T/scripts/stahenrule.stahen:208` | Rehearsal `:834` | No field reference; separate native zoom events still exist |

The live scheduler calls `syncGameplay` (`runtime/fnfmodtest_loader.luau:5627`); that function handles only health resets and collection ending (`:4378`). Gameplay callbacks handle health, collection, sprite singing and stage callback dispatch (`:4412`). None implements these five fields. The conclusion is not based solely on a search miss: these complete entry points were read, along with temporary settings and teardown.

### MOD-01 | High | Exported opponent hiding is contradicted by player startup

Affected: 25 charts, 25 songs. Nocturnal Protocol / Hard plus Yerman Normal charts: `1k`, `50cents`, `adspace`, `aura`, `biz4rr3`, `bl3h`, `chromokopia`, `croc64`, `crypwalk`, `fuhgeddaboudit`, `interesting`, `izzy-song`, `kidnplay`, `mono`, `morado`, `neeb`, `nova`, `pizza-time`, `salesday`, `slitherman`, `verbalase`, `wingz`, `yuh`, `yuno`.

Source: `S/nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/stages/Forest.lua:87` hides opponent strums. `R/data/1k/1k.lua:1` moves indices 0-3 offscreen to X=-330; many selected Yerman callbacks have the identical hash. `R/stages/crypbg3.lua:36` and `R/stages/izzybg.lua:150` supply further matches. Converter: `converters/stage_scenes.py:26`, `:38` emits hide-only metadata, not note removal.

Deviation: loader ignores the rule and explicitly enables opponent strums for every imported run (`runtime/fnfmodtest_loader.luau:7059`). Native player code checks `downscrolls.DisableOpponentStrums` for rendering/spawn behavior (`evidence/decompiled/Client.lua:7058`, `:11202`). Source opponent notes must remain available for singing/drain and timing even when their graphics are hidden. Hiding a 3D opponent character would be the wrong fix and would conflict with the avatar policy.

Method/fix: add an owned per-song lane-visibility adapter or derive the temporary native setting from the rule before `loadSong` clones settings. Keep player notes and both actors independent. Inspect whether setting-based hiding also removes unwanted splashes and lane backgrounds.

Tests/live proof: add an integration fixture that observes native opponent receptors, heads, sustains and splashes while opponent callbacks still fire. Observe Nocturnal plus one Yerman chart with both user middle-scroll settings, then switch to an ordinary visible-opponent song. Existing map/collection records do not establish lane hiding. No new live proof.

### MOD-02 | High | Three exported middle-scroll requests never reach native layout

Affected: `17-tax/Buck`, `furdevil/Buck`, `sebone-conditioning/Buck` (3 songs/charts).

Source: the three `Middle.hx` files in the table save `ClientPrefs.data.middleScroll`, force true before receptor construction and restore on destruction. Furdevil additionally shifts player strums +4 px (`Y/data/furdevil/Middle.hx:33`). Converter: `converters/stage_scenes.py:40`. Rehearsal centers and hides opponent via `track.single`; live loader never sets `Middlescroll` from this rule (`runtime/fnfmodtest_loader.luau:7048`). Native middle-scroll layout exists (`evidence/decompiled/Client.lua:9065`, `:9127`), including separate `ShowOpponentOnMiddlescroll` handling and dimmed opponent strums, so “centered” must not automatically mean “delete opponent chart.”

Method/fix: apply the source-requested song-local layout before native setup, preserve the user's preference and distinguish explicit opponent hiding from middle-scroll. Preserve Furdevil's additional offset if exact lane geometry is intended. Do not equate source middle-scroll to the 3D world-camera center flag.

Tests/live proof: fixture with user middle-scroll initially false/true and show-opponent true/false; verify positions, player side, lane keys, note-to-receptor alignment and restoration after Stop/load failure/natural end. No named retained observation establishes these lanes. No new live proof.

### MOD-03 | Medium | Se Busca's wave is exported accurately but absent from the live player

Affected: `se-busca/Normal` (1 chart). Exported interval `[35034.483,44830.401)` ms, amplitude 10 px, lane phase 0.25.

Source: `A/stages/delgado.lua:33` enables at step 384, disables at step 512 and restores each lane's default Y. `:58` computes `(songPosition/900)*(bpm/50)` and `:61` applies cosine per lane. Converter `converters/stage_scenes.py:61` preserves those parameters; rehearsal `runtime/StageRehearsal.client.luau:687` matches that formula rather than substituting an ordinary beat sine. Loader entry points `:4378`, `:4412`, `:5627` do not apply it.

Method/fix: move receptor Y offsets on the native note-render path, anchored to saved per-lane defaults; restore at the end boundary and cleanup. Native notes already derive position from receptor coordinates (`evidence/decompiled/Client.lua:7714`), so do not independently add the wave to both note and receptor and double the amplitude. Suppress optional motion under reduced motion without hiding the lane.

Tests/live proof: exact start/end samples, lane phase samples, holds spanning both boundaries, rate 0.5/1/2x, replay and interrupted Stop. Aire's historical sprite animation checks (`HANDOFF.md:120`) cover sprite animation/readiness, not receptor motion. No new live proof.

### MOD-04 | Medium | Shatan shake loses its probability, asymmetry and final section before runtime is involved

Affected: `shatan/normal`, `shatan/raffi`, `shatanr/raffi` (2 song IDs, 3 charts).

Source: `F/data/Shatan/shatanScript.lua:131` uses `minshake/maxshake` 1/2, 2/3, 3/5 and finally 1/5 after step 1535. Chances are 1/5, 1/4, 1/2 and 1/6 per update respectively (`:134`, `:141`, `:148`, `:155`). Active lane logic affects player indices 4-7 only, randomly chooses integer offsets in `[-minshake,maxshake]`, and otherwise returns to the saved anchor (`:223`). The opponent implementation at `:211` is commented out.

Extraction defect: `converters/stage_scenes.py:51` exports only maximum amounts 2/3/5 and then **zero at step 1536**, falsely ending source shake at 139792.519 ms. Rehearsal substitutes continuously sampled smooth noise, every approximately 32 ms, symmetrically scaled by that one amount (`runtime/StageRehearsal.client.luau:680`, `:691`). This differs from source random-frame impulses even before considering the absent loader consumer. Separately, loader has no `laneShake` route (MOD-01 table). These are two defects, not a timing correction alone.

Method/fix: export an explicit random-jitter model with asymmetric bounds, probability and anchoring, including the continuing final phase. Decide and document how frame-dependent randomness is normalized at different frame rates; use a seed in fixtures, not a false claim of identical random frames. Apply only player lanes and gate optional movement for reduced motion.

Tests/live proof: deterministic seeded distribution/bounds tests, step 1/1024/1296/1536 boundaries, source stationary frames, final-section continuation and cleanup. No existing direct rule tests were found in `tests/`; no new live proof.

### MOD-05 | Medium | Simpgirl's white stage pulse is not supplied by its exported zoom events

Affected: `bullshit`, `deathstruck`, `iwannahangmyslf`, `painless`, `shrimpfatuated`, all Stx (5 charts).

Source: `T/scripts/stahenrule.stahen:19` creates a white, world/game-stage overlay. `:208` handles `Stahen0` by changing the zoom and setting that overlay alpha to `isikalfasi`, then fading to zero over 0.2 s linearly. Base alpha is 0.05 (`:7`), and `gaz` changes it to 0.1/0.3/0.05 (`:140`). Normal-play notes do not disappear; CPU/showcase-only hiding is separately guarded at `:507`.

Extraction/consumer split: `converters/stage_scenes.py:54` exports `lightPulse=true`, but no loader consumer exists. `converters/stahen_effects.py:57` still exports `Add Camera Zoom`, so it is incorrect to say all Stahen0 behavior is absent. Rehearsal `:834` replaces the source stage-local white/linear/200ms pulse with a full-screen flare at 0.08 times exponential zoom strength, gated by any last pulse. This boolean does not encode the source `gaz` intensity changes or target layer.

Method/fix: export a separately targeted light-pulse cue with source-dependent alpha, duration and easing, keeping notes/HUD readable and 3D avatars intact. A 3D-compatible owned stage grade/highlight or stage-only compositing treatment needs visual comparison; do not restore the removed Bullshit Game Fade surrogate.

Tests/live proof: verify zoom still works, stage-only pulse intensity across gaz changes, 200ms decay and no receptor alpha writes; reduced motion and Stop must clear the owned effect. `build/note-visibility-1.5.10-summary.json` establishes the earlier Bullshit note-visibility correction, not this missing stage pulse. No new live proof.

## Unexported source lane behavior

### MOD-06 | High | Additional active middle-scroll and opponent-hide callbacks are not extracted

Confirmed affected additions: `shh/normal`, `shh/raffi`, `shhr/raffi`, `asylum/Buck` (3 song IDs, 4 charts). These are outside the 25/3 exported counts.

Source: `F/data/Shh/Middlescroll.lua:1` hides opponent lanes offscreen and shifts player lanes -320 when not already middle-scroll; Shhr has the identical file. `F/data/Shh/cam.lua:10` repeatedly moves opponent strums offscreen. `Y/data/asylum/scripts/ui.hx:11` forces middle-scroll and saves the preference; `:133` restores it; `:178` hides opponent strums and opponent unspawned notes. These callbacks belong to the selected chart directories. The manifests for Shh/Shhr have no gameplay rules, and Asylum has only drain. Converter's finite hash allowlists at `converters/stage_scenes.py:26` and `:40` omit these sources; loader has no alternate source execution route.

Further confirmed omission examples, without claiming this is an exhaustive affected total: `R/data/12am/12am.lua:1`, `R/data/contrast/contrast.lua:1`, `R/data/paint/paint.lua:4` and `R/data/dogshi/dogshi.lua:22` hide opponent indices 0-3, but these four Normal manifests lack `hideOpponent`. `12am` and `contrast` differ in file hash because they also contain camera callbacks; a content hash allowlist of a few short scripts misses the same lane action inside longer scripts. Furdevil / Buck has a related omission: `Y/data/furdevil/script.lua:47` forces opponent indices 0-3 alpha to zero every update, while its manifest exports centered/drain/gainLimit without hideOpponent. This is an additional reason that a generic middle-scroll implementation must preserve explicit source-side hiding.

Method/fix: add reviewed source-specific extraction for active selected song/stage callbacks; retain original source identity and chart-directory selection. Emit explicit unported-callback warnings when a script is known but not translated. Do not globally enable every matching handler found anywhere in a pack.

Tests/live proof: fixtures with each selected source directory and a different unused sibling directory; verify effects apply only to selected songs and restore after a song with no rule. All affected layouts remain without new live proof.

### MOD-07 | Medium | Shatan's source swaps the two lane banks, but neither renderer receives that transform

Affected: Shatan's same 3 charts as MOD-04. Source `F/data/Shatan/fliparrows.lua:1` sets player X to `[90,205,315,428]` and opponent X to `[730,845,954,1070]`; Shatanr has an identical file. `F/data/Shatan/test.lua:1` also places opponent strums on the game camera and sets scroll factor (1,1), so source opponent movement is not simply HUD movement.

Converter `converters/stage_scenes.py:48` emits health and shake only; no lane-bank permutation/position or receptor-camera target field. Rehearsal `runtime/StageRehearsal.client.luau:682` always uses its standard bank positions; live loader has no counterpart in `syncGameplay` or startup. Avatar left/right selection is not evidence of lane-bank swapping.

Method/fix: encode per-side receptor layout and camera target separately from input lane identities. Preserve left/down/up/right key mapping after moving banks. Coordinate opponent game-camera behavior with the existing 3D presentation policy rather than attaching notes to an avatar.

Tests/live proof: compare all eight X coordinates, head/tail alignment and keyboard/touch direction after swap; verify player jitter affects the now-left bank. No new live proof.

### MOD-08 | Medium | Aire's shared centered hidden-opponent layout and Detrás entrance are not ported

Affected: all 4 Aire Normal charts for the shared layout; `detras-del-palo/Normal` additionally for the entrance.

Source: `A/scripts/camGameWhite.lua:15` hides opponent receptor alpha and moves player X -315. This is separate from its sprite/background policy at `:23`. No `hideOpponent` or `centered` rule is emitted for these 4 charts by `converters/stage_scenes.py:38`. Rehearsal gets a hard-coded Aire single layout (`tools/stage_rehearsal.py:553`); loader's sprite-black setup retains native notes/HUD and only temporarily sets HideCharacters (`runtime/fnfmodtest_loader.luau:7065`). Sprite mode does not imply the native note layout has been translated.

Detrás source `A/stages/palo.lua:23` places player receptors offscreen at Y=-150, or 750 for downscroll. At step 67 it brings them to 50/570 with lane-specific 0.7/0.8/0.9/1.0-second `backinout` tweens (`:41`). Neither gameplay metadata nor a corresponding lane cue is present; rehearsal uses its fixed base Y (`runtime/StageRehearsal.client.luau:690`). The source file's visible block structure was inspected as supplied, not executed to resolve engine parser quirks.

Method/fix: implement shared Aire lanes independently from sprites and emit the four entrance tracks with a downscroll-aware target. Reduced motion should reveal functional lanes at the relevant beat without the overshoot.

Tests/live proof: all four Aire songs need note-layout captures, not just sprite-sheet observations. For Detrás, sample before/at/after step 67 on both scroll directions and verify keys/holds. Historical Aire records in `HANDOFF.md:116` through `:122` do not measure this choreography. No new live proof.

### MOD-09 | Medium | Mesmerized's retained custom type labels do not reproduce per-note approach transforms

Affected: `mesmerized/Mesmerized`, with 144 `GoFasttrolled` and 41 `SwicthYtrolled` source/built note rows, as counted in `docs/fidelity-audit.json` under that difficulty. Counts are rows, not separately expanded sustain segments.

Source: `S/mesmerized/Mesmerized/custom_notetypes/GoFasttrolled.lua:5` offsets by 4160 px depending on downscroll, then interpolates toward the baseline near hit time (`:25`). `SwicthYtrolled.lua:5` offsets by 360 px and -360 degrees, then restores approach position/angle (`:27`). These callbacks distinguish sustain and head thresholds. They also contain suspicious original expressions such as multiplying a number by `math.cos` without calling it (`GoFasttrolled.lua:43`, `SwicthYtrolled.lua:46`), so literal “perfect source playback” should not be promised without original-engine observation.

Deviation: converter preserves the strings and never imports the Lua; loader has no GoFast/Swicth dispatch, and native Client's movement uses receptor position and note `posOffset` (`evidence/decompiled/Client.lua:7717`), with no supplied custom behavior for these type names found in the retained code. Rehearsal treats only Custard specially and otherwise follows ordinary linear distance (`runtime/StageRehearsal.client.luau:706`). This is a confirmed absent project adapter, while exact original behavior under the suspicious source code remains uncertain.

Method/fix: create reviewed declarative per-note offset/angle curves, or explicitly flag these types as visual behavior unsupported; do not treat string preservation as implementation. Keep judgment time unchanged unless source judgment logic explicitly changes it.

Tests/live proof: head/sustain approach at both scroll directions, first-seen-to-hit positions, angles and rate scaling; obtain original-engine reference for the suspicious branches before choosing their semantics. Historical Mesmerized sound/beat-idle natural-end evidence does not test these 185 note rows. No new live proof.

## Alpha, cameras, scrolling and interaction

### MOD-10 | High | Verbalase's restore changes only HUD, leaving the preceding note alpha at 0.3

Affected: `verbalase/Normal` (1 chart), specifically 64000 -> 66800 ms.

Source: `R/custom_events/HUD bye bye.lua:1` tweens the entire source camHUD to arbitrary alpha with quadIn. Converter `converters/yerman_effects.py:404` maps fractional values to Game Alpha, but 0/1 endpoints to HUD Fade. Built `build/rehearsal-packs/YermanImport/Charts/verbalase.normal.json` has `Afternight Game Alpha 0.3,0.3` at 64000 and `Afternight HUD Fade true,0.4` at 66800. Native Game Alpha calls both HUD Alpha and Strums Alpha (`evidence/decompiled/Events.lua:458`); Strums Alpha writes every receptor alpha (`:439`). HUD Fade calls only HUDApi ShowHUD (`:397`). There is no receptor-alpha reset in that restore event.

Static consequence: absent an unrelated later alpha mutation, receptors remain at 30% after the source HUD restore should return them to full opacity. This extends the known partial mapping into a concrete state-recovery defect. It is not contradicted by the historical check: `HANDOFF.md:29` reports samples at 64.7-66.5 s and ends at 68.029 s without reporting post-66.8 receptor-alpha samples. `tests/test_event_adapters.py:33` currently asserts this exact mixed-target translation, including the HUD-only restore at line 43; that fixture protects the incorrect state sequence.

Method/fix: translate all values of the same source camera-alpha control through the same target set, with compatible transitions and proper side/base alpha composition. Do not force every receptor to alpha 1 if it has an independent hide/dim rule. Revise the fixture to apply the emitted events to state and assert recovery.

Tests/live proof: observe receptor alpha after 67.2 s, plus full note head/tail appearance, Stop and replay. Preserve both the earlier correct fractional interval result and the newly required recovery check. No new live proof.

### MOD-11 | Medium | HUD camera endpoints omit notes, while Yuh's player-only reveal affects all notes/HUD

Affected endpoint routes: 26 `HUD bye bye` occurrences across 12 Yerman Normal charts: `12am`, `adspace`, `chromokopia`, `contrast`, `crypwalk`, `devilkid`, `dogshi`, `kidnplay`, `mono`, `nova`, `verbalase`, `yuno`. Of those, Verbalase has 4 occurrences including the fractional cue; the other 11 charts have 2 each. Yuh / Normal has the separate source `fadeHUD` route.

Source and converter for endpoints: MOD-10. Source camHUD includes note presentation, whereas native HUDApi is a distinct target from receptors (`evidence/decompiled/Events.lua:397`, `:439`). These 0/1 endpoint routes therefore lack the note-camera alpha part even if the health/score HUD correctly hides. Rehearsal has additional divergence: `Afternight Game Fade` changes the stage-fade overlay, while HUD Fade hides the entire lanes frame only at a 0.95 threshold (`runtime/StageRehearsal.client.luau:199`, `:827`); it is not a fractional camera-alpha renderer.

Yuh source: `R/stages/fuegobg.lua:26` initially hides **player** strums, and `:65` fades those player strums to 1 over two beats, sineOut. Converter `converters/yerman_effects.py:501` exports an all-receptor/native-HUD Game Fade reveal, omits the initial player-only hide, and loses side targeting. The sprite/video policy does not justify either note-target change.

Method/fix: model target identity (HUD-only, all note lanes, player lanes, opponent lanes, stage overlay) independently from alpha and tween. Use separate side alpha/base state rather than inconsistent endpoint substitutions.

Tests/live proof: assert at opening/mid-tween/end which exact objects are affected and which remain unchanged. Include independent hidden-opponent and middle-scroll dimming states; replay and Stop must restore owned state. Existing Yuh zoom/video observations do not prove note alpha. No new live proof.

### MOD-12 | Low | Centered rehearsal lanes keep touch targets at the original right bank

Affected: 7 centered rehearsal charts: 4 Aire plus the 3 exported centered Yen charts. This finding concerns `runtime/StageRehearsal.client.luau`, not native Afternight input.

Source context: source player lane shifts in MOD-02/MOD-08. Rehearsal visually centers lane X at `0.362 + lane%4*0.092` (`:685`) but creates touch pads once at `0.637 + (i-1)*0.092`, width 0.091 (`:878`). Pads are InputBinding UIButton targets (`:863`, `:883`) and are not repositioned when track.single changes. Thus the tappable columns do not follow the centered arrows; keyboard bindings remain directional.

Method/fix: update touch pads from the same resolved player-lane positions used to draw receptors; keep a usable hit area as lanes move and define whether moving decorative jitter moves the touch target. Do not change timing judgment to “fix” a spatial touch target.

Tests/live proof: measure pad/receptor center overlap at each centered lane and tap all four directions on a touch device or simulated touch. No new live proof. `updateHitbox` calls on title cards do not test this input geometry.

### MOD-13 | Medium | Reduced-motion coverage is scoped to scenery, not the exported note/HUD motion routes

Affected: potentially every chart with camera/HUD motion; exact affected chart count is not inferred from the 39 gameplay-bearing charts. Concrete candidates: Mesmerized HUD Bounce/NewBounceHUD, Miku Kaboom and the five missing visual rules once implemented.

Source/converter: `S/mesmerized/Mesmerized/custom_events/NewBounceHUD.lua:8` moves source camHUD vertically; converter samples it at `converters/codename_to_afn.py:842`. `_hud_offset` deliberately writes both native camGame and camHUD (`:766`). This is appropriate for the native division: note Game position reads camGame.x/y, note Game rotation reads camHUD.angle, and native HUD position reads camHUD.x/y (`evidence/decompiled/Client.lua:7938`). Do not label every camGame property a 3D world-camera transform or blindly retarget it to camHUD.

Confirmed scope gap: loader's only `ReducedMotionEnabled`/`ctx.reducedMotion` references are in `StageScenery.draw` and its related scenery handling (`runtime/fnfmodtest_loader.luau:2643`, `:2708`, `:2717`). Native timeline/event dispatch (`:5292`, `:5467`) has no corresponding project-level gate for sampled HUD movement or camera zoom. Rehearsal explicitly suppresses wave, jitter, roll and flash under reduced motion (`:680`, `:687`, `:800`, `:835`). Existing scenery tests (`tests/test_stage_upgrade.py:72`) and seven historical steady-map scenarios establish scenery behavior only.

Uncertainty: native user settings such as modchart/camera-flash preferences may suppress some effects. The retained code does not establish that enabling the OS/GuiService reduced-motion preference propagates to each native event or existing tween, so full runtime accessibility suppression remains unproved. Do not infer an absence of all native accessibility controls.

Method/fix: classify optional motion separately from functional layout/visibility; gate or settle note/HUD motion on the current reduced-motion preference without deleting readable notes or chart-timed map changes. Cancel/settle an already running owned tween when the preference changes.

Tests/live proof: reduced motion on before load and toggled mid-effect; compare notes, HUD, stage and 3D camera separately; test Stop during each tween. No new live proof.

## Confirmed routes and limits that should not be reported as new defects

### MOD-14 | Informational | Scroll speed is routed; source-specific balance/easing remains a fidelity question

Counts: 21 Psych `Change Scroll Speed` occurrences across 9 charts, plus 2 Codename `Scroll Speed Change` occurrences in `oh-brother/Normal` (10 total chart routes). Psych charts: Lágrimas Normal (1), Shaubergine normal (1), Mesmerized (5), Nocturnal Hard (6), Asylum Buck (1), Deadair70l Buck (3), Sweet Business Buck/Old (1 each), Yuh Normal (2).

Converter routes Codename event names via `converters/codename_to_afn.py:153`; loader `runtime/fnfmodtest_loader.luau:5423` invokes native Codename Scroll Speed Change and `:5467` forwards Psych Change Scroll Speed. Startup temporarily enables SVChanges (`:7064`). Native handlers exist and are gated by that setting (`evidence/decompiled/Events.lua:205`, `:221`, `:811`), derive speed from base/user settings, and use `balanceSpeedMult`; duration is divided by playbackRate. Cleanup restores SVChanges (`runtime/fnfmodtest_loader.luau:5676`). This is stronger static evidence than a converter “native” label, but not measured note travel.

Rehearsal instead computes `track.speed * scroll * 0.45/720` and fixes upscroll (`runtime/StageRehearsal.client.luau:678`, `:713`); it does not reproduce native user scroll preferences/balancing. Native Psych changes use sineInOut, and Codename honors its own easing list. Rehearsal Psych scroll uses its timeline's default linear interpolation (`:192`). Therefore one preview's distance or easing is not proof of live parity.

Method/tests/live proof: record source cue/base speed/user speed/ForceScrollSpeed/rate and head/tail travel at boundaries. Use source fixtures for the balancing semantics before changing them. No new live proof and no confirmed blanket scroll-speed failure.

### MOD-15 | Informational | Hitbox mentions mostly describe graphics, not timing judgment

`A/stages/delgado.lua:10`, `A/stages/palo.lua:9` and C/'s note-skin construction use updateHitbox after graphic sizing. Those are not evidence of a changed hit timing window. Native player judgment multiplies timing windows by note.hitbox (`evidence/decompiled/Client.lua:7699`, `:10452`) and moves rendered heads/tails relative to receptors (`:7714`). Source type/alpha/position changes must not casually alter judgment.

Rehearsal implements its own 145ms miss cutoff (`runtime/StageRehearsal.client.luau:658`) and independent lane input; this is a separate player, not native timing validation. Exact original timing-window parity was not established here. Test note/sustain judgments separately from receptor positions and touch geometry. No new live proof.

### MOD-16 | Informational | Cleanup is present for current ownership, but cannot prove cleanup for missing lane features

Loader removes gameplay callbacks/input connections, restores pending health mutations, solo-board state, stage callbacks/glow and camera completion hooks (`runtime/fnfmodtest_loader.luau:5708`). Temporary settings restore includes DisableOpponentStrums, FakeOpponentInput, SVChanges and HideCharacters (`:5663`). Native Client replaces camera state on song teardown (`evidence/decompiled/Client.lua:8678`); observers must reacquire camera tables, as documented in `HANDOFF.md:92`.

There is no owned lane-transform/base-alpha cleanup ledger for the five unimplemented rules. This is not evidence of a current leak from code that never runs. It is an implementation requirement for the future adapter. Rehearsal Stop hides viewport and clears media (`runtime/StageRehearsal.client.luau:899`), and each draw recomputes receptor positions; those facts do not prove native lane restoration.

Required tests/live proof: feature song -> plain song, reduced-motion song -> ordinary song, side-swapped song -> ordinary song, Stop during tween, natural ending, error during setup, replay twice, and preserving a later handler replacement. Historical Stops in the handoff establish their named prior features only. No new live proof.

## Dormant handlers, additional candidates and explicit unknowns

- Miku `scripts/events.lua:83` defines Reverse Notes, Reset Notes, Middlescrollin, Bounce Notes, Arrow Speen and Speed Bounce, with concrete lane operations at `:133`, `:144`, `:153`, `:161`, `:188`. The imported Stalker-a-Idol Miku Mix / Hard event inventory calls none of these six names. Do not count their unported definitions as six active-song defects. Its five Kaboom cues do run: `custom_events/Kaboom.lua:23` distinguishes source camHUD vertical movement from camGame.scroll. The converter's shared sampled HUD offsets (`converters/codename_to_afn.py:858`) and 3D source-camera adaptation are partial; exact source stage-scroll parity needs an original-engine reference and a separate camera audit.
- Mesmerized's MoveArrowsSwap, MoveArrowsToMiddle, Change Scrolltype, note dance and Note Fade handlers exist in its custom_events directory. They are not named in the imported Mesmerized event inventory. Its active custom note types are counted in MOD-09; handler presence alone must not inflate the affected chart count.
- Otherfloor includes extensive unused Middle, Note Scroll Type, Swap Strums, arrowswap, pow, sruare, updownupdownevent and shakey arrows handlers. These cannot be enabled globally merely because inventoried. Its global `scripts/NoteBump.lua:18`, `:44` does contain note-hit Y/scale movement and merits source-loading/option review across the six imported Otherfloor difficulties. No exact live activation or count of triggered hits was established here.
- Yerman `R/stages/slitherbg.hx:72` hides all strums, then reveals them at step 66 with a 1.2s quadOut fade (`:120`). `R/stages/chromabg.lua:85` also changes strum visibility. These are additional callback-level visibility candidates, not encoded by a permanent hideOpponent boolean. Their complete source stage/event sequencing should be reviewed before deciding which imported alpha cue should replace them.
- Pibby `S/Pibby Rescript (PC)/mods/Pibby Rescript/data/blueballed/Intro.lua:40` moves all receptors offscreen and later has a showNotes timer returning them with backOut (`:102`). The source begins through a death/intro/countdown timer chain. The imported cutscene's compressed pre-roll is not enough to infer equivalent song-time receptor choreography. Candidate impact is all three Blueballed difficulties; exact intended song-time placement remains unknown pending source timeline reconstruction.
- Nocturnal's `scripts/letterbox.lua:18` shifts player X -70 and opponent X -1000 and repeats note offsets on spawn (`:28`). The exported hideOpponent captures only one aspect. A permanent independent player X offset is not present in the requested rule schema. Apply once in a receptor-following native renderer, not both on receptor and spawned note. Original Forest's out-of-range loop over opponent indices 0-7 is retained source behavior, not a reason to hide player lanes.
- Yen Am2-00 / Buck has 60 GF Sing and 57 No Animation rows. `Y/data/am2-00/script.lua:1` dims those note types to alpha 0.3. No source-specific loader alpha route was found. This is independent of the intentionally unported imported character art. Per-note alpha needs a focused adapter review and measurement, including native shareAlpha/multAlpha composition (`evidence/decompiled/Client.lua:7754`).
- The original scripts that export health-only rules were located and hash-matched as part of the rule-source mapping: `Y/data/asylum/script.lua`, `Y/data/furdevil/script.lua`, `T/stages/sexALT.stahen`, `S/otherfloor/bin/mods/otropiso april fools/data/romitoaethos/healthdrain.lua`, and Nocturnal CustardNote. Their health arithmetic is outside this lane worker's primary audit; do not interpret this report as closing the parent health-rule review.

## Verification handoff

Strongest confirmed repairs to prioritize: MOD-01/MOD-02 missing runtime consumers, MOD-10's mixed-target alpha recovery, MOD-04's incorrect extracted final phase, then MOD-06/MOD-08 missing active layout callbacks. Implement each as an explicit source-reviewed adapter, preserving the 3D/Aire policy. Converter fixtures should assert translated data; runtime fixtures should apply it and assert visible native state. Neither substitutes for live captures and input checks.

For every adapter, capture source reference, built chart/difficulty, loader version, current receptor objects, heads/tails, player/opponent identity, position/rotation/base alpha, user layout/scroll settings, reduced-motion state and song clock at each boundary. Include holds spanning the boundary, replay, interrupted Stop and a plain following song. Reacquire camera objects after every native teardown. Record rendering evidence separately from property samples.

No tests were run in this worker, and no fresh live proof was acquired, as required. Existing fixtures were inspected; `tests/test_event_adapters.py:33` notably asserts MOD-10's problematic mapping. The 174-test historical pass and map reduced-motion/playback records in `HANDOFF.md:12` do not cover these newly identified lane gaps.

Documentation delivery check: PASS for source-backed counts and explicit uncertainty (R-17/R-36/R-38); PASS for plain technical wording (R-02/R-15/R-16); static verification only, with no claim of live execution (R-35). No interface, asset, source, configuration, key, git state or original pack was changed by this worker.
