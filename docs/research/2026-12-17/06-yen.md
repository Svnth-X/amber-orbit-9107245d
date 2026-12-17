# Worker 06: Yen source behavior audit

Research date: 2026-12-17. Requested baseline: `ff46c7b`, loader 1.6.0 / converter 1.8.10. Scope: 17 Yen songs / 25 built difficulties. This report reads original text and JSON as data, compares converter/runtime source and `build/rehearsal-packs/YenImport`, and proposes fixes and validation. No original program or script was executed, no live client or Studio was used, and no source, test, config, key or git files were written. Only this report was created. Proposed checks below have **not** been run.

Original-path prefix `Y/` means `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/yen/assets/shared/`. Built-path prefix `B/` means `build/rehearsal-packs/YenImport/`. Original JSON citations identify literal text lines; every built chart is one compact JSON line, so selectors and timestamps accompany `:1`. Hashes are SHA-256 of the inspected bytes, not a claim that every working file equals a committed baseline.

## Findings

### YEN-01: exported centered layouts have no live consumer; Asylum is missing the export too

**Severity: High, gameplay/layout defect.** Four difficulties: `17-tax/Buck`, `furdevil/Buck`, `sebone-conditioning/Buck`, `asylum/Buck`. Three export `gameplay.centered=true`; Asylum exports neither centered nor hidden-opponent behavior. Furdevil additionally fails to export its unconditional opponent-strum hiding. This is a concrete subset of the general gameplay-layout TODO, with an additional Asylum omission.

**Evidence.** `Y/data/17-tax/Middle.hx:3` and `Y/data/sebone-conditioning/scripts/Middle.hx:3` share hash `1ec628c30fd01c316af7416964dbfa94cd0d13eb3ec3fbbb12122e862d00c4bf`: set middleScroll true and restore it on destroy. `Y/data/furdevil/Middle.hx:7` (F-MIDDLE below) does the same and adds four pixels to player receptors at line 35. `Y/data/furdevil/script.lua:47` (F-LUA) forces opponent strums alpha zero every update. `Y/data/asylum/scripts/ui.hx:11` (A-UI) forces middleScroll and lines 178-182 hide both opponent receptors and unspawned opponent notes. Adapter `converters/stage_scenes.py:36` (SC) exports centered for the first three hashes only, and its hideOpponent set does not include A-UI or F-LUA. Runtime `runtime/fnfmodtest_loader.luau:4378` and `:4412` (RT) handle health and note callbacks but never read `centered` or `hideOpponent`; a whole-file search finds neither property. `B/manifest.json` has the three centered flags and Asylum's drain-only rule. Chart and manifest hashes are in the evidence ledger.

**Source versus actual.** Source forces the player bank into the center regardless of preferences and hides the opponent in Furdevil/Asylum. Current live loader leaves native lane layout in control; metadata alone cannot implement the effect. Do not conflate this with camera `fixedCenter`, which selects camera targets, not receptor layout.

**Exact proposed method.** Add hash-gated Asylum `centered` and `hideOpponent` plus Furdevil `hideOpponent`. Add a loader-owned layout adapter that saves both banks' positions and visibility/alpha, centers the active player bank, applies Furdevil's optional four-source-pixel nudge, hides both opponent receptors and moving notes, reapplies after native note-bank replacement, and restores on every teardown. Keep source custom UFO/time-bar/rating art separately reported as presentation omissions; do not hide the entire HUD to simulate a lane layout.

**Meaningful proof.** For all four difficulties, compare bank bounds and each opponent note/receptor before zero, during play and after Stop at 16:9 and portrait, with native centered preference initially both on and off and each playable side. Replay, then switch to a normal two-bank song. Assert player notes remain visible, no stale transforms persist, and the adapter is actually called, rather than testing only the manifest flags.

### YEN-02: Asylum's head-only drain is applied to sustain ticks and uses an unrelated animation gate

**Severity: High, gameplay defect.** `asylum/Buck`, all three exported drain regimes: `[0, .00425, 0]`, `[173406.452, .05, 0]`, `[174606.452, .007, 0]`. The built chart contains 1,587 opponent heads, including **12 opponent sustain heads totaling 1850.806451612903 ms** of hold duration. Exact generated tick count depends on the native sustain splitter and is not claimed here.

**Evidence.** `Y/data/asylum/script.lua:16` (A-LUA) wraps *all* drain in `if not isSustain`, then selects pre-beat-544, section-136 and section-137+ amounts. Source sections 136/137 begin at steps 2176/2192, so the exported timing itself is correct. `converters/stage_scenes.py:59` (SC) exports amounts/times but no head-only flag. RT `:4492` applies on every `onOpponentNoteHit` where `note.playAnim ~= false`, with no `not note.sustainNote` check. `B/Charts/asylum.buck.json:1` and `B/manifest.json` retain the heads/holds and three regimes.

**Source versus actual.** The source excludes sustain pieces, independently of animation eligibility. Runtime drain can repeat during holds, and excludes animation-disabled notes even though the source drain callback does not. Runtime also clamps health to zero; the source subtracts directly. Native death handling needs observation before treating that last distinction as an independent defect.

**Exact proposed method.** Export a per-song `drainHeadOnly` selector, set it for A-LUA, and gate drain on the native sustain field, not `playAnim`. Preserve Furdevil's different callback semantics. Keep the verified section-to-time mapping.

**Meaningful proof.** Drive one head plus several hold ticks through the actual callback and assert exactly one subtraction. Repeat just before/at/after both regime boundaries and with `playAnim=false`, ordinary notes, and health near zero. Future live proof should record health deltas at one of the 12 opponent holds, disable native drain exactly once, replay, and verify restoration after Stop.

### YEN-03: Furdevil's drain floor changes the rule; normal-phase gain is incorrectly capped at two

**Severity: Medium, gameplay defect.** `furdevil/Buck`; six drain rows and three gain-limit rows. The chart has 461 opponent heads / 59 opponent sustain heads; the source's callback has no sustain exclusion, so YEN-02's selector must not be applied globally.

**Evidence.** F-LUA `:36` subtracts devilpower whenever pre-hit health is **greater than** .1, without clamping the result to .1. Its `onUpdate` at `:52` enables normal health gain unconditionally outside DomainExpansion and disables it only above .2 inside DomainExpansion. SC `:44` represents the predicate floor as the third drain value and emits `gainLimit=[104000,2]` to leave DomainExpansion. RT `:4498` instead computes `max(.1, health - amount)` and RT `:4455` disables gain above every limit, including two. Built manifest has exactly those rows.

**Source versus actual.** At health .101 with power .025, source produces .076; runtime produces .1. At health greater than two in the normal phase beginning step 1040, source healthGain is one while runtime disables per-note gain. The source game may normally cap health elsewhere; this second case is a conditional mismatch, not evidence of an observed over-two gameplay state. DomainExpansion's .2 predicate and its start times are otherwise represented correctly; it is not a hard clamp to .2 in the source either.

**Exact proposed method.** Separate the pre-subtraction predicate (`onlyAbove=.1`) from any post-subtraction clamp; disable clamping for this reviewed source. Represent the step-1040 gain reset as an explicit disabled/no-limit state instead of numeric two. Preserve the domain rows at steps 528/1488 and power changes at 1296/1424.

**Meaningful proof.** Use initial health .1, .101, .124, .2, .201 and 2.01 around all six row boundaries; assert the source arithmetic and threshold strictness. Check a gain crossing .2 is allowed if pre-hit health is .2. Live-check the low-health threshold and restoring gains when leaving domain; record native maximum-health behavior before deciding whether the over-two mismatch is user-reachable.

### YEN-04: angle sampling retains canceled tweens and starts replacements at an unreached endpoint

**Severity: Medium, camera defect.** Three difficulties, **10 interrupted transitions**: Sweet Business Buck 2, Raevejagt Buck 1, Sebone Conditioning Buck 7. This concerns cancellation, not the already fixed 3D roll conversion or cubic easing aliases.

**Evidence.** `Y/custom_events/camera angle bro.lua:1`, hash `907e1d5ed8ed8abda0c0be4fa9e4498455b5468e23df6a1f9fa994b36cde76f5`, always uses tween tag `CamTween1`. `Y/custom_events/Tilt Camera.lua:1`, hash `483951e526be2314dab73637c30cb1fb2c87ac8ef4ccb8b968b148116ea23cdc`, sets the new angle immediately and reuses `camTiltBack`. YE `:204` pre-expands every tween to absolute samples and sets `cam_angle=to` immediately; YE `:390` starts the next curve at that endpoint. It never truncates superseded samples. All generated properties survive in the built `song.events` arrays, delivered through native events by RT `:6916` onward and the imported event timeline.

Interrupted source event start -> replacement time, milliseconds:

| Chart | Interrupted transitions |
| --- | --- |
| Sweet Business Buck | 65537.0985603544 -> 66489.4795127354; 116821.559713237 -> 117216.296555342 |
| Raevejagt Buck | 66120.6896551724 -> 66896.551724138 |
| Sebone Conditioning Buck | 58305.0847457627 -> 58813.5593220339; 58813.5593220339 -> 59661.0169491525; 63728.813559322 -> 64237.2881355932; 64237.2881355932 -> 65084.7457627118; 69152.5423728813 -> 69661.0169491525; 69661.0169491525 -> 70508.4745762711; 74576.2711864406 -> 75084.7457627118 |

Source chart locations: Sweet `sweet-business-buck.json:227`, `:235`, `:370`, `:378`; Sebone `sebone-conditioning-buck.json:2552` onward; Raevejagt chart event selector `camera angle bro` at the two times above. Hashes below identify exact charts. The broader angle inventory is Friedrice Buck 2, Raevejagt Buck 2, Real Gold Buck 9, Sweet Buck 5 and Sebone Buck 19; nonoverlapping cues do not all have the cancellation defect.

**Source versus actual.** Reusing the same tween tag replaces the previous curve from the then-current angle (or the new immediate tilt). The export lets old and new streams alternately overwrite the roll, and Sweet/Raevejagt replacements start at the old target even when the old curve has not reached it.

**Exact proposed method.** Maintain one analytical angle segment per source tween tag. At replacement, evaluate its eased value at that song time, truncate future samples, and start the new segment there; Tilt Camera instead starts at its explicit new angle. Include the exact interruption boundary once, then sample only the surviving segment. A loader-owned song-clock interpolator is also suitable if it supports cancel/replay/seek and cleanup.

**Meaningful proof.** For each of the 10 transitions, compare values at replacement-minus-one-ms, exactly replacement, plus one-ms, old end and new end. Assert no old-owner samples survive past replacement. Replay at 1x and 2x and inspect roll traces for sign/angle jumps; keep the 100 pixels/stud and inverted-Y policy unchanged.

### YEN-05: multiplier-only camera-bop changes are consumed without changing the default bop

**Severity: Medium, camera defect.** Demonstrable subset: `furdevil/Buck` **2** blank-name multiplier cues at 78200 and 161400 ms, and `raevejagt/Remix` **4** at 0, 60315.7894736842, 80684.2105263157 and 100894.736842105 ms. Six source events in two difficulties; the last repeated value remains a source event even if visually redundant.

**Evidence.** `Y/scripts/Events.hx:13` and `:34`, hash `ad188df2c981352b57568175abf82af4e9b9ce6ccfd189e2309fe4c85725e9ee`, assign `game.camZoomingMult` independently of modulo. YE `:243` consumes blank-name multiplier changes; YE `:480` keeps the multiplier only in its generated extra-pulse loop and `:500` explicitly excludes modulo four. These two charts have no modulo-changing cues, and their built native arrays contain **zero `Codename Camera Bop` updates**. By contrast converter `converters/codename_to_afn.py:1009` has a native bop-property route, but these already-consumed events never reach it. Furdevil source chart `:2225` / `:2441`, Remix chart `:10`, `:22`, `:46`, `:58`; hashes below.

**Source versus actual.** Source changes the engine's regular beat multiplier even when the custom extra-pulse loop is inactive at modulo four. The adapter reports the cue handled while leaving the native regular bop multiplier unchanged. Furdevil's source also explicitly disables camZooming during its opening in F-MIDDLE `:76`; this report does not claim all source pulses should run while that flag is false.

**Exact proposed method.** Export multiplier changes to the native bop state separately from custom modulo pulses, preserving enabled/disabled state and native cadence. Gate custom pulses on camZooming as the source `Events.hx:62` does. Decide which system owns the regular modulo-four pulse to avoid doubling it. Account for Set Camera Zoom.lua's separate custom zoomMultiplier behavior where present rather than assigning all songs one generic amplitude.

**Meaningful proof.** Trace native multiplier/enabled/cadence state at all six cue boundaries and beat amplitudes immediately before/after. Verify a default-modulo chart changes magnitude without creating an extra pulse stream, disabled bopping stays disabled, and replay/next song resets state. The recorded Sweet Business decay-speed check is not proof of multiplier handling for these charts.

### YEN-06: Friedrice's later silhouette, background opacity and custom afterimages are absent

**Severity: Medium, omitted presentation callback; separate from the fixed opening blackout.** `friedrice/Buck` and `friedrice/Old`, each reaching all relevant steps (both contain 1280 steps). Five `allAlpha` flicker calls at steps 920/922/924/926/927, one reset at 992, one background restore at 1120, and one afterimage interval 927-1120 **per difficulty**. Buck has partial HUD substitutes; Old lacks this whole song-script export because the callback block is Buck-gated.

**Evidence.** FR-LUA `:42` changes BG alpha and camHUD alpha, and switches both actors between black and white; `:111` invokes it five times. At `:127` it enables `after`, `:136` restores actor color/HUD and sets BG alpha .5, and `:142` disables afterimages and restores BG over one second. FR-LUA `:196` emits both actors' additive, health-color-tinted frozen images every .1 seconds, each fading over .5 seconds. `Y/data/friedrice-old/script.lua:1`, hash `68be4f9060b3e4338376a7af11943fbf1bcab8bd167d3fac40629928cd9a1219`, explicitly loads the shared Lua/HScript. YE `:566` gates the entire block to Buck and `:571` emits only HUD fades. RT trail code `:4563` is only invoked by Toggle Trail events; neither built Friedrice difficulty has such an event. Both have only their alternate-idle event in `pfnEvents`.

**Source versus actual.** Buck's HUD flickers without the black silhouettes, backdrop flicker, .5 opacity hold or afterimages. Old receives none of those callback adaptations, though it loads the shared source scripts and reaches the same steps. Step times for both charts: 920=106153.846, 927=106961.538, 952=109846.154, 992=114461.538, 1120=129230.769 ms. These are not the time-zero / step-one equal-time ordering bug fixed in 1.8.9.

**Exact proposed method.** Separate difficulty-specific opening logic from shared callbacks. Add reviewed timed stage opacity and actor tint state, plus a distinct afterimage profile with .1-second cadence, .5-second life and actor-health colors. Use frozen 3D avatar geometry under the established policy; the existing .05-second blue/cyan Toggle Trail profile cannot silently stand in for this one. Restore original colors, stage alpha and ghosts on Stop/interruption.

**Meaningful proof.** At every named step, assert actor color, backdrop alpha and HUD alpha separately. During 927-1120 verify both sides, cadence, life and tint, including the interval after HUD returns at 952 and after stage .5 begins at 992. Replay Old and Buck and Stop mid-interval. Keep the archived opening-fade natural/replay/Stop checks passing.

### YEN-07: Asylum's intro reveal is a continuous fade instead of four explicit opacity steps

**Severity: Low, presentation fidelity defect.** `asylum/Buck`; four source beat callbacks 60/61/62/63 (steps 240/244/248/252), plus the separate missing text-color callback at beat 54.

**Evidence.** A-INTRO `:57` turns the intro text red over .5 seconds at beat 54. At `:61` it assigns introBG alpha .75, .5, .25, zero on successive beats, while adding .025 game zoom each time. YE `:534` instead emits one .968-second fade-to-zero at 19354.839 ms and four zoom additions; it does not export the text-color tween. Built Asylum events at `:1` contain exactly one reveal fade at 19354.839 and zoom cues at 19354.839, 19677.420, 20000 and 20322.581 ms.

**Source versus actual.** At the first reveal beat source jumps immediately to .75, then holds; the imported layer starts opaque and interpolates continuously until the last beat. The zoom beat positions and last reveal time are correct.

**Exact proposed method.** Replace the single reveal tween with four zero-duration alpha assignments at the existing beat times. Add a bounded text-color property/tween on the intro subtitle if source-style text is supported, otherwise expose the color omission explicitly. Do not move all reveals to zero or modify note visibility.

**Meaningful proof.** Sample at each boundary and halfway between successive reveal beats: alpha must be a plateau at .75/.5/.25/0. Check subtitle color from beat 54 to its hide at beat 56 and preserve all four .025 zoom pulses. A final transparent sample alone cannot distinguish the wrong continuous curve.

### YEN-08: Asylum's multi-singer callbacks survive only as note-type strings

**Severity: Medium, omitted character/camera callback, with a platform art constraint.** `asylum/Buck`; **917 special note rows**: GF Sing 342, GRIM Sing 220, Kokorate Sing 355. Four staged actor joins at beats 60-63 and the Grim death at beat 412 are also omitted. Counts are source and built note-row counts, not generated sustain ticks or successful hits.

**Evidence.** A-HX `:39` creates two additional characters. `:332` routes these note types to GF/Grim/Kokorate and updates last-singer/camera state, while `:274` applies directional follow offsets. `:96` plays Grim's death/flicker. A-UI `:229` reveals the four actors and appends their join messages. `converters/codename_to_afn.py:2271` preserves the note type, but RT `:4428` only derives an animation name for imported sprites and `:4450` invokes that generic path. Yen is not a sprite-only presentation, and no Asylum callback state is constructed. Built Asylum `pfnEvents` is empty; SC `:445` exports endgame images but no multi-singer actors/callback definitions.

**Source versus actual.** Retaining the strings does not produce the original singer assignments or camera behavior. Source art cannot be assumed compatible with chosen 3D avatars. The omitted choreography and follow-state logic are distinct from the already fixed explicit 550/100 chart camera-offset cue.

**Exact proposed method.** Define three reviewed singer roles and either map them to available 3D actors with compatible directional animations or report each unavailable role explicitly. Route successful heads/holds by raw note type, carry last-singer offsets through the existing pixel-to-3D transform, and add the four join/death state transitions. Do not import character sprites contrary to the current character policy. If extra 3D roles remain out of scope, keep the omission visible in per-chart diagnostics rather than treating retained types as completed behavior.

**Meaningful proof.** Exercise one head and one hold per special role plus a default player note, asserting exactly the intended actor animates and camera returns correctly. Observe the four join beats and beat-412 death using 3D substitutes; then Stop/replay and confirm no extra actor survives. Full parity still requires compatible animation assets.

### YEN-09: source custom HUD/cinematic callbacks are largely unreported partial omissions

**Severity: Medium for source coverage reporting; presentation omissions, not failures of native note play.** Named scope: Asylum Buck, Furdevil Buck, Sweet Business Buck/Old, and 17-tax Buck. This groups unported callback surfaces rather than claiming a fixed count of frames or generated images.

**Evidence.** A-UI `:47` builds REC/menu/time/health/chat UI, `:194` retains a scrolling markup-colored chat log, and `:294` adds probabilistic successful-hit chat. YE `:318` replaces seven chart `Asylum Chat` calls with plain three-second subtitles; five deterministic messages (initial help plus four joins) and probabilistic hit messages are absent. A-LUA `:30` animates the ending title through six text states at steps 3728/3730/3731/3732/3734, while YE `:554` emits only static `ASYLUM` at 3728. F-MIDDLE `:15` onward supplies side mattes, rating labels and UFO/time-bar behavior; YE `:585` exports only HUD fade. F-LUA `:61` onward animates the collab card's opacity/scale and camera view over the intro; YE `:580` holds an unanimated image from step 1 to 45. `Y/data/17-tax/script.hx:5` (hash `34bf2c38bcd2f221b8f98be0d191e467c53c4bb42cd580da40a1a4f3a0da63bd`) plus `:71` builds a numeric REPO-style health/score/timer UI; no such HUD definition is generated. Sweet-LUA `:4`, `:30`, `:45` supplies health-following icon-hider motion in both difficulties and a four-second Nullbg1 fade/cancel in Buck, replaced by an instantaneous nullshadow scene change at step 571 (SC `:364`). Sweet-HX `:7` / `:22` adds viewZoom/blur intro and `:33` a one-step delayed inversion; YE `:657` supplies only two opening fades. Sweet-KAWAII `:52` spawns animated additive cyn art on 28 even beats from 64 through 118 and decays a gradient; neither is exported. The Old wrapper only loads Sweet-LUA, so do not assume Old executes KAWAII's self-removing/dead Old branches.

**Source versus actual.** The adapter preserves some text/media endpoints while losing animation, placement, layering and whole callback families. Native HUD is a functional substitute, but source fidelity is partial. Sweet's time-zero blackout/reveal collision is already in TODO and remains an ordering candidate, not a newly observed black-screen failure.

**Exact proposed method.** Add a hash-gated callback inventory with an explicit status/reason per family, not just literal callback-name presence. Port deterministic UI timelines as declarative overlay profiles that read current health/time and song clock. Represent chat as a bounded colored log; seed optional random flourishes for reproducible testing. Treat source exact UI skin/font availability separately. Add per-actor offset/camera-speed state for Furdevil's creation and steps 112/528/1040/1296/1424/1488 (F-LUA `:9`, `:74` onward): the current YE `:581` eight target/release cues do not export those offsets or speed toggles. Reuse the established 100-pixels/stud transform rather than requesting source-pixel coordinates be used literally in 3D.

**Meaningful proof.** Compare source-defined state tables to the built callback inventory for all five chart IDs. Later capture health endpoints, chat accumulation, all six Asylum title states, collab opacity/scale at elapsed 0/3/7 seconds, UFO beat alternation, and Sweet step 551/571 plus beats 64/118/120. For Furdevil, assert all six camera-position revisions and eight forced-target/release cues independently; check camera speed and Stop restoration. Test reduced motion and chart seeks without counting repeated random spawns as new source events.

## Established fixes and platform limits, not new defects

- Friedrice opening blackout at zero / reveal at step 1 is correct in this build. HANDOFF records the original equal-time native sort cancellation, correction and natural/replay/Stop evidence. Its fade still approximates source cubeOut; no regression is asserted here.
- Native cubic/circular aliases were already corrected. Source pixels -> 3D uses 100 pixels/stud and inverted Y; Asylum's 550/100 and Sweet's +/-75/75 cues already have focused observations. No literal pixel-to-stud parity is demanded.
- Sweet Business's `Set Camera Target` duration .9 is **steps**, correctly preserved as native `Duration=.9`; the source event uses stepCrochet. Converter `:505` documents the reciprocal conversion for other seconds-based pan events. The empty target release ignores its second parameter in the original too. Neither is a unit/reset defect.
- Four alternate-idle cues remain avatar-dependent: Friedrice Buck 60923.0769230769 ms, Friedrice Old 59769.2307692308, Sweet Buck 50656.146179402 and Sweet Old 41004.6728971963, all `dad,-alt`. RT `:4534` only applies a suffix when a matching native idle track exists, increments unsupported on failure (`:5337`), and restores saved names (`:4650`). The already recorded Sweet unsupported cue is not newly discovered. Future proof must exercise all four on an avatar with the track and one without; do not call a missing track a converter-drop defect.
- Sweet's one Toggle Trail at 116821.559713237 ms is preserved. Original `custom_events/Toggle Trail.lua:7` and `:93` (hash `8ed090027e624f8910ecf18a0cc4ce61e83bd47a8f0a6756d2b26833a4559b44`) uses five slots, .05-second cadence, dark-blue/cyan tint and additive sprites. RT `:4563` / `:4629` uses frozen 3D geometry and opacity fading; additive sprite blending and original silhouette are platform approximations. Existing live trail/cleanup evidence remains valid. This does not cover Friedrice's different unexported trail in YEN-06.
- Friedrice HScript `Y/data/friedrice/script.hx:12` (hash `792bafa13b64c375b75845cbfcbe70f1f6702821dd5fc4d91806dabc7e2af1ae`) freezes a captured desktop/window view, marks the window Not Responding, overlays white, then slides the capture off at beat 15. YE `:564` substitutes one white flash at beat 13, Buck-only. OS window resizing/title/pause manipulation should remain omitted; any future visual simulation should stay inside the game and preserve Stop. The flash is a declared approximation, not full implementation of the capture/slide. Old explicitly loads the same HScript but currently has no visual substitute. Record that difficulty distinction rather than operating on the user's window.
- Asylum window-title changes, disabled pause, source shaders and exact extra character art are also platform/policy limits. Its endgame sheet frames are exported by SC `:445`. Retain that implementation while reporting missing inversion/opacity and choreography separately. An asset being present is not proof its animated runtime path was observed.

Evidence clarification for YEN-09: Asylum has five ending-title states at steps 3728/3730/3731/3732/3734. The 17-tax custom-HUD HScript SHA-256 is `a84011430310ff56fd64737208ee2f2a52156035da32dc918c6efd424477cff2`; hash `34bf2c38bcd2f221b8f98be0d191e467c53c4bb42cd580da40a1a4f3a0da63bd` identifies the separate Lua script. Use these corrected count/hash values when implementing YEN-09.

## Evidence ledger

All adapter/runtime references above use these exact inspected hashes:

| Alias | File | SHA-256 |
| --- | --- | --- |
| YE | converters/yen_effects.py | 9885ab3499b66247ed8655647f7a80b0c6183921e80593bfdbf1f39bf97ad1d8 |
| CC | converters/codename_to_afn.py | d1d9b181bd4a5f2dba6397f9378cd544fc5a703ff014dcac118a8c5c1e9b9ce8 |
| SC | converters/stage_scenes.py | 40016647e314de7be43cbfba61b19fdf71137bbbc21fbf68e8c65c1ad3271878 |
| RT | runtime/fnfmodtest_loader.luau | 3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0 |
| manifest | B/manifest.json | 564c023e68f75eabfa190cbd1aaa690f55c52fb925f5ca67480da6c71e9d5468 |
| report | B/import-report.json | 92fe1789a292e6e8d0d5235db9d7696ccde45387aaf2169d5d9780d4ce266cab |

| Source alias | Path under Y/ | SHA-256 |
| --- | --- | --- |
| F-LUA | data/furdevil/script.lua | 722cf445ae5eae9377eebbd426a82f9253ff2af9a227b7d4214e43bafddcb878 |
| F-MIDDLE | data/furdevil/Middle.hx | 492ed95b37481a622f3af675385e784fbd254f49e1cdd06c3d231f841f80baa9 |
| A-LUA | data/asylum/script.lua | 15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287 |
| A-HX | data/asylum/script.hx | 2801dedc4576ee7a1b1734c3587ee693023bacc61fdbd991ef1e1ac3c245ccf9 |
| A-UI | data/asylum/scripts/ui.hx | 21c05d60b6ccf99c528c47e1e8ee67d3d49cf383626fb426615ae0368ed3f3e1 |
| A-INTRO | data/asylum/scripts/intro.hx | 81ee01bdd1d143345f27f9d384e6e5e82d8537705f88f03ab2b9996139656456 |
| FR-LUA | data/friedrice/script.lua | 5b9b8d9b2e4d3477b508fe00bc7e7e489d5eb129c0016dc2354c578df5986ac6 |
| Sweet-LUA | data/sweet-business/script.lua | d861868b313a5cf939a691216e20adde45371a97bdc693530c352a6c8e2fb8cf |
| Sweet-HX | data/sweet-business/scripts/script.hx | bf6d082226b99b58a522f0b8b9f44edea642d75602fc6959db34ad8d171471fa |
| Sweet-KAWAII | data/sweet-business/kawaii.lua | ca4600ecfa50a12fddbba7d3e8b7179cf758da5e52899167cdc26b18516c9703 |

| Chart | Original SHA-256 (Y/data/song/song-difficulty.json) | Built SHA-256 (B/Charts/song.difficulty.json:1) |
| --- | --- | --- |
| 17-tax Buck | fbb61f2dc958e224848164bd910fd63fbc48f3e5881b583c0d7f68df716bf188 | 83ec7a4a807901760d622cca632a07dcb0259cd3cc325009725b3cdc2f9a9229 |
| Asylum Buck | 30ded999fa318bd7d4ecd945a89b7cff1028f9a91afc1d7a0cc099118fa68f22 | 765957ee477b4d0eeb1df54089d26c1d24f3f0dea3ad41f7f24221cf618d52e7 |
| Friedrice Buck | e29c8b3ecc1421cd9fa934c5e5f10d542d8dba6b5cf437e4a2dc5b8f432166cf | f5c5a44aa26ce7b513152a22c80039f7a0fc8f33b37168a6aa8b7e97443b0705 |
| Friedrice Old | 87485910797d182d3ce02b1eec1b7b6ddb1f157a99ee71278a6f05d83c422157 | 6615132ebea6ac46f70071c58847363a6d18ee49585a6949468421ec107009a8 |
| Furdevil Buck | 539d50f35d6849a7df52d3c48f7325af70273815e30e3e4fcef748fdb804c164 | cbeae9b38e4a1a6c491d7b56d9767304dee7971079b827c0d8e2891249998776 |
| Raevejagt Buck | 1a2bb5197e0e091106a9978f08054f2906845e67e66c58e26f8daa603e93a803 | 32bc7da0dd0da482d0eef56f0a740b5f1f863ba040ee451e2bf697acbb5964ab |
| Raevejagt Remix | 13c3268dd015256acd9342c2472d08518d759cbc712883f9452a43ae348e76a7 | a6131dabefaefd1709257965228baa1cf6bd4b5ac852ae921aa00c86977c5ea6 |
| Real Gold Buck | 6503642703a0018fb0071e5f5a62ccd1100004281dea99a88bcde4c086860419 | a37b939f3e0b34230e47f09cd4165968018b00e7652477979a737428ba21f222 |
| Sebone Conditioning Buck | 4c22bc09a1cb02aa1b6735339eaed0bae7be99eeca2dd7ded8c784b45cb70acd | dd770851396e678d1ac725f79c23fac1e52c6efdb03160151afbce8365d54102 |
| Sweet Business Buck | e5717a09320e73e341dc7887cf69e537359a27b0a8f925ce0f2cf6b81d311f30 | 8b5de930911b51634315f4c7881964360327bfc3149fc3ddc1dd4501c0212c65 |
| Sweet Business Old | 8dd9686ef35085db68550412c573ca989bac7b10dc21c318e64630a073cc0e2d | 2de8509e579e8879b714510035595c68e0113d16e16e25e27009ff8547487476 |

## Coverage and limits

Read HANDOFF/TODO before classifying findings. Inspected the 25-difficulty manifest and selected built native/local event arrays; reviewed shared target/zoom/angle/trail/pulse handlers and the Furdevil, Asylum, Sweet Business and Friedrice callback bodies in detail. Source JSON was parsed directly for event inventories, cancellation overlaps and special-note counts; opponent hold counts were calculated from the converted section-relative lanes, avoiding the original Psych 1.x absolute-lane ownership difference.

This is not an exhaustive semantic review of every Yen script: Mens Finale, REPO's full intro/gameplay, all stage shaders and every note-type handler still need focused passes. New checks should prioritize YEN-01/02, then cancellation and missed callbacks. No static source comparison here establishes actual native callback ordering, rendered every-frame fidelity or complete song playback. Existing focused live camera/trail/fade observations remain evidence only for their named intervals and properties.
