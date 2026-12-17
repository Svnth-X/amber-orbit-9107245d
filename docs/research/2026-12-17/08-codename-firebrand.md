# Codename / Gumballs audit, worker 08

Audit target: baseline supplied as `ff46c7b`, converter 1.8.10, loader 1.6.0. Findings below describe the files read on 2026-12-17. The working loader and archived deployed loader have identical SHA-256 values. This report changes no implementation, assets, charts, tests, configuration or deployment.

The two highest priorities are the Memory Card chart/recording mismatch and Firebrand kiln cues being rejected because their converted event name changed. A second kiln defect reverses the selected group in mode 2. The existing Firebrand sprite crowd, burst sheets, gun sound and opponent displacement/return are implemented; this audit does not report their earlier absence as a new bug.

## Scope and evidence conventions

`S/` means `FNFModTest (Uses Codename Engine)/`; `B/` means `build/rehearsal-packs/ImportedMod/`; `L` means `runtime/fnfmodtest_loader.luau`; `C` means `converters/codename_to_afn.py`; `SS` means `converters/stage_scenes.py`. Line references are 1-based. Most original chart JSON is one physical line, so JSON field names and cue times disambiguate references to line 1. File hashes in the inventory below qualify every reference using these aliases.

Read `HANDOFF.md:5-17,85-108,139-145` and `TODO.md:3-5,13-17,23,42-44` before classifying gaps. The newer map geometry, authored lighting, 3D Ena motion and Philly responses are intentional adaptations. Original tank `die`/`walk`/`idle` clips are explicitly unavailable on the chosen avatar. Neither is classified as an implementation regression.

Method: read source and generated data, compare source/built note rows and hashes using an inline standard-library Python reader, read Ogg/Vorbis headers and final granules, and inspect previously saved observations. No original HScript/Lua, importer, game executable, test suite, live client, Frost or Studio was run. Proposed regression/live checks below have **not** been performed in this audit. Existing observation files are attributed to their recorded versions and intervals.

The separate reference directory `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/gumball/` contains a different Psych-style Gumball release under `gumball/assets`, with unrelated event handlers. Its tree contains no path with `memory` in its name. It cannot establish the intended replacement recording for the supplied Codename Memory Card chart. No behavior from its Lua events was substituted into this pack.

## Findings

### CODE-01: Memory Card has 180 note heads after both supplied recordings end

**Severity: High / P1. Classification: supplied-data defect plus missing import validation; not evidence of audio truncation by this converter.** Affects `memory-card.normal`, particularly 132000-169928.571 ms.

**Source and route:** `S/songs/memory card/charts/normal.json:1`, `strumLines[*].notes`, continues through a head at 169714.285714286 ms and sustain end 169928.571428572 ms. `S/songs/memory card/song/Inst.ogg` and `Voices.ogg` both have final granule 5065200 and Vorbis sample rate 44100, giving 114857.142857143 ms. Their copied `B/Audio/memory-card/` hashes equal the original hashes in the inventory. Exactly 180 heads begin after that endpoint; the first is at 132000 ms. The generated chart preserves them. `B/manifest.json:1030` identifies this song; its difficulty `stats.durationMs` is 171428.57142857142.

`C:1373-1444` selects and copies audio, but does not measure its duration or compare it with the chart. `C:1263-1278,1300-1308` derives chart span from notes/events. `L:7605-7619` publishes that derived span as `AudioLength`. `runtime/StageRehearsal.client.luau:364-383,427-429` instead finishes/clamps at the actual audio length.

**Observable deviation:** the rehearsal endpoint prevents reaching all 180 later heads. The local loader advertises roughly 171.429 seconds against a 114.857-second recording. Whether native playback exits at the sound end or continues silently requires a native observation; either outcome leaves the late chart without its supplied music. The converter faithfully copied incompatible inputs, so changing offsets, dropping notes, or padding silence would conceal the mismatch.

**Exact fix:** measure each selected recording during conversion; export recording duration independently from chart span and last sustain end. Compare instrumental length with the latest playable sustain end, with a documented small encoding/tail tolerance. On this 55.071-second overrun, produce a blocking source-data diagnostic or explicitly mark the difficulty unavailable for normal playback. Bind a verified full-length recording only after obtaining one that matches this chart. Retain the original chart and hashes for provenance. Use measured audio length for duration display, without pretending that it resolves the chart mismatch.

**Regression/evidence plan:** use this exact chart/audio pair as a failing validation fixture; require 180 out-of-recording heads and the measured endpoint in the diagnostic. Add a compatible long-recording fixture and a short encoding-tail fixture. After the recording is resolved, observe natural end and the final sustain in rehearsal and native playback at 1x; record Sound length, song clock, note availability, audio advancement and cleanup. Stop/replay around 114.8 seconds must remain clean. No claim of a newly observed native ending failure is made here.

### CODE-02: Converted Firebrand names never enter the kiln-mode timeline

**Severity: Medium / P2. Classification: confirmed loader/rehearsal adapter defect with saved runtime corroboration.** Affects all nine `beatSwitch` cues in `firebrand.normal`: 12700->1, 19100->2, 25500->1, 31900->2, 38300->0, 44700->3, 63800->1, 76700->3, 92409.756097561->4 ms.

**Source and route:** `S/data/stages/tank.hx:35-92` changes beat mode and resets the cycle. `S/songs/firebrand/charts/normal.json:1` supplies the calls. `C:1016-1018` correctly renames reviewed calls to `PFN Stage Call`; every built Firebrand local cue uses that name. `L:5357-5362` correctly dispatches it to `StageCallbacks.call`, which changes the sprite crowd at `L:4736-4746`.

The separate kiln preparer at `L:2567-2577` checks only `event.name == "HScript Call"`. None of the nine converted switches passes. It retains only the default `{t=0,value=0,beat=0}` from `L:2557`. `tools/stage_rehearsal.py:276-294`, especially line 283, has the same obsolete-name check when constructing `beatLights`.

**Observable deviation:** the crowd changes mode while the eight 3D kiln lights stay in mode 0. Static evaluation of the actual built chart finds nine emitted switches and zero accepted kiln switches. The saved `build/stage-upgrade-1.6.0-playback-verification.json:1`, Firebrand record, contains 87 samples through 20541.905367 ms; every sample after 12700 ms reports `scenery.kilnMode=0`, including after 19100 ms. Its `ok=true` establishes the record's own checks and cleanup, not that the first two modes were adopted. This narrows the broader handoff claim at `HANDOFF.md:14` without invalidating its map-load/cleanup observations.

**Exact fix:** have both preparers consume the canonical converted name `PFN Stage Call`, retaining their reviewed-source hash gate and exact parameter validation. If supporting legacy raw cues, accept the old name only within the same reviewed profile. Do not rename converted cues back globally, which would bypass their working runtime dispatcher. Build the timeline from the same normalized callback data in both consumers.

**Regression/evidence plan:** feed the actual `B/Charts/firebrand.normal.json` into the preparer and require ten timeline entries including the initial default, exact cue times/modes, and the 76800 ms BPM transition. `tests/test_stage_upgrade.py:48-62` currently uses synthetic `HScript Call`, and lines 78-81 manually install a timeline, allowing this integration defect to pass. Assert modes immediately before/at/after all nine cues and on backward seek. In a later authorized live run, record crowd mode and kiln mode together, all eight lamp states, replay and Stop; do not accept event counters alone.

### CODE-03: Firebrand kiln mode 2 selects the opposite four lights

**Severity: Medium / P2. Classification: confirmed dormant arithmetic defect, exposed after CODE-02 is fixed.** Affects mode-2 intervals 19100-25500 and 31900-38300 ms in `firebrand.normal`.

**Source and route:** `S/data/stages/tank.hx:35-38,61-73` starts `beated=0`, increments before selecting, and selects zero-based head indices where `i % 2 == beated`. The first beat after switching therefore selects zero-based 1,3,5,7, or 1-based heads 2,4,6,8. The existing sprite callback implements this correctly at `L:4672-4683`.

The kiln test at `L:2683-2686` uses `(index + i) % 2 == 0` with a **1-based** emitter index. At the first following beat, `index=1`; it selects lights 1,3,5,7. `runtime/StageRehearsal.client.luau:814-820` repeats the same expression. Counting four active lamps cannot detect the wrong identities: `tests/test_stage_upgrade.py:82-91` checks the count, not the selected group.

**Observable deviation:** once routed, the kiln's alternating group is out of phase with the crowd by one group. This is separate from an intentional choice to represent crowd beats using lamps; the two implementations disagree on the selected index set. Current real-chart kiln playback remains blocked by CODE-02, so this is not described as a newly captured live symptom.

**Exact fix:** compare zero-based light index with the cycle, for example `(index + i - 1) % 2 == 0`, in both renderers. Keep mode-1 first-beat selection at head/light 2 and mode-3 first-beat baseline behavior unchanged. Define one-based/zero-based conversion explicitly when constructing the normalized pattern.

**Regression/evidence plan:** assert exact light-ID sets on the first three beats following 19100 and 31900 ms: even IDs, odd IDs, even IDs. Compare with `StageCallbacks` selected heads and include a seek into each interval. Extend assertions across the 150->123 BPM change for later modes. Future live evidence should include per-light brightness/identity alongside crowd mode/cycle, not just a count of four.

### CODE-04: Reduced motion steadies kiln lights but leaves the Firebrand crowd moving

**Severity: Medium / P2. Classification: inconsistent application of the loader's new reduced-motion behavior.** Affects Firebrand crowd motion throughout modes 0-3; the two scripted shots require an explicit reduced-motion policy as well.

**Source and route:** `S/data/stages/tank.hx:41-101` supplies the ordinary crowd squash/bob. The runtime implements that at `L:4661-4687,4697-4709`, called unconditionally from `L:4443-4449`. Those methods do not read `ctx.reducedMotion`, `GuiService.ReducedMotionEnabled`, or the reduced flag used by the scenery renderer. `L:2643,2687-2689` explicitly steadies the kiln response for reduced motion. The same callback synchronizer still displaces the opponent during shots at `L:4724-4730`.

**Observable deviation:** enabling the preference gives steady kiln geometry/light levels while the billboard crowd continues changing scale and height on beats. The source default has no reduced-motion branch; this finding concerns the loader feature described at `HANDOFF.md:10,13`, not a source authoring error. Existing seven-scenario scenery evidence does not demonstrate that these separately owned callbacks stop moving.

**Exact fix:** resolve reduced motion through one shared predicate. In the callback renderer, retain mode/cue counters but render heads at scale 0.8/0.8 and top 301 when reduced; reset once when toggling the preference. Keep sounds and cue timing. Define a steady representation for the shot while reduced, preventing the displacement tween and repeated burst motion if the feature is intended to cover those effects. Restore any already displaced actor when the preference becomes active. Do not remove timing data or interfere with Stop cleanup.

**Regression/evidence plan:** sample actual head GUI size/offset and actor position across consecutive beats, every mode, preference toggling during return, replay and Stop. Check at 1x and 2x with reduced motion on/off. Keep the existing normal-motion port checks. A later live record must measure `PFNStageCallbacks` descendants as well as `StageScenery`; the latter alone cannot close this finding.

### CODE-05: Funk101's scripted player camera offset is not adapted

**Severity: Medium / P2. Classification: fixable source callback omission independent of sprite/art policy.** Affects every player-target camera shot in `funk101.normal`.

**Source and route:** `S/data/stages/highschool.hx:9-12` adds 100 source pixels to `boyfriend.cameraOffset.x`. Its stage import is selected by `S/songs/funk101/charts/normal.json:1`, `stage="highschool"`. `C:3092-3098` only passes the tank stage script hash into Codename conversion. `C:455-477` adapts camera event parameters but does not merge this known character offset. `SS:236-256` reads only whitelisted scenery sprites. No generated Funk101 camera cue has that added source offset. `L:5370-5377` is the fallback camera-event route, not a source-script importer; runtime playback consumes the converter's native camera turns.

**Observable deviation:** the scripted bias toward the player is absent from otherwise one-second linear camera movement. This does not request restoring the original perspective-skewed floor, pixel shader, crowd sprites or 2D stage proportions.

**Exact fix:** recognize this exact stage-script hash as a data-only camera profile, attach the player target's +100 X offset to the normalized source camera anchor, then apply the existing source-pixel-to-3D camera conversion once. Preserve event-provided offsets by addition rather than overwriting them. Gate the behavior by source profile, not the song/stage name alone. The intended adapter scale documented in the handoff is 100 source pixels per stud, giving a +1-stud X bias before any map-relative framing transform.

**Regression/evidence plan:** compare all 16 built camera turns with source target ownership and expected per-target offsets; opponent cues receive no new offset. Require one-second durations and unchanged note rows/audio. A later native check must sample camera target/anchor on both sides and after Stop/replay using fresh native camera tables. Acceptance is the relative +1-stud bias under the existing 3D framing contract, not matching a 2D screenshot.

### CODE-06: Retromode's zero camera-bop strength is absent from the Codename profile

**Severity: Medium / P2. Classification: confirmed missing source setting; visible native default behavior remains to be measured.** Affects `ena.normal` and `funk101.normal` from song setup onward.

**Source and route:** `S/data/stages/ena.hx:1-5` and `S/data/stages/highschool.hx:1-2,9-12` import retromode. `S/data/scripts/retromode.hx:8-19` sets `camZoomingStrength=0`. `S/songs/camera.hx:52-67` multiplies both game/HUD beat kicks by that strength. The source consequently suppresses those kicks after initialization. `C:3050-3052` recognizes the common camera script only for linear pans; `C:3092-3098` does not pass the retromode profile; `C:1264-1273` emits no initial disable/zero-strength effect for either chart. Both generated `song.events` arrays are empty. `L:2558-2565` extracts explicit pulse events for scenery but does not restore this omitted camera initialization.

**Observable deviation:** the converted data cannot reproduce this source rule and leaves any native default bop untouched. This audit does not infer a particular native default strength or claim to have measured unwanted camera motion. The missing setting is independent of intentional omission of pixel rendering/shaders and the 3D Ena animation adaptation.

**Exact fix:** export a reviewed retromode camera profile that sets both game/HUD beat strength to zero before the first playing beat. Use an already verified native camera-bop setting or a narrowly owned adapter after inspecting its actual parameter contract; do not guess at a new native API. Restore ordinary behavior on teardown and song changes. Avoid an extra time-zero race with native initialization by applying the profile at the appropriate setup boundary.

**Regression/evidence plan:** assert that only matching imported stage/retromode hashes receive zero-strength initialization. Verify camera kick/additional-zoom traces across beats in Ena/Funk101 and then a normal Firebrand/Paco song, including replay and Stop. The live check must inspect game and HUD cameras independently; a scenery-only motion trace cannot establish camera-bop fidelity.

### CODE-07: Pack-wide policy still labels working Firebrand ports as counted no-ops

**Severity: Low / P3. Classification: confirmed metadata/report inconsistency.** Affects pack-level interpretation of all eleven Firebrand calls, not their working sprite callback dispatch.

**Source and route:** reviewed source `S/data/stages/tank.hx:35-129`; active adapter `C:1016-1018`, callback report `C:330-349`, runtime `L:5357-5362,4736-4759`. Nevertheless `C:3044` emits the warning that stage callbacks are counted, and `C:3151-3154` writes `supportedPorts=[]`, `supportedScriptCalls={}`, and both callbacks under `countedNoops`. `B/manifest.json:2140-2149` retains the counted-no-op policy while its Firebrand difficulty event report at `B/manifest.json:469-484` declares the reviewed calls partial ports. `stageImported` also describes converted scene data, not complete authored-map/source fidelity.

**Observable deviation:** a consumer relying on pack-wide policy incorrectly concludes that the crowd/shot effects do nothing; a consumer relying only on event counts can instead infer too much support. This also makes generic no-asset fixtures indistinguishable at the policy level from the reviewed, asset-backed Firebrand route.

**Exact fix:** derive policy from resolved difficulty routes. Record reviewed hash, adapted features, asset requirements and remaining rig-clip limitation for Firebrand; retain counted-no-op classification for generic fixtures without the reviewed profile/assets. Replace the stale blanket warning with explicit route-specific outcomes. Do not upgrade all HScript calls to supported.

**Regression/evidence plan:** compare manifest policy against per-difficulty reports and local event names for all eight charts. Include reviewed Firebrand, no-asset known-callback and arbitrary-callback fixtures; ensure none claim arbitrary script execution. Existing live evidence already demonstrates the old sprite port, but metadata closure requires a regenerated candidate manifest comparison, followed by no runtime change if routes remain identical.

## Known gaps and intentional adaptations, separate from new defects

| Song/stage | Supplied behavior | Current disposition and audit conclusion |
| --- | --- | --- |
| Backrooms | `S/data/stages/backrooms.hx:3-19` constructs the animated `boy`, applies shadow, restarts/flips/repositions on each beat. | `SS:224-232` includes only `bg`; no Backrooms callback profile is built. `L:2607-2635` has no Backrooms moving-sprite branch. The 1.6.0 record reports moving=0. This is an omitted performer/art callback under the 3D policy, not evidence that the new corridor geometry failed. Any restoration needs a separately agreed 3D extra or an explicit exception to sprite policy. |
| Ena | `S/data/stages/ena.hx:9-18` cosine/sine offsets, half-degree angle, pixel snapping. | `L:2698-2704` implements authored 3D motion with its own amplitudes and no source pixel quantization. The saved run reports 145 moving parts. Treat it as the intended 3D adaptation. Retromode camera strength is the independent logic gap CODE-06. |
| Paco / Philly | `S/data/stages/philly.hx:10-30` starts cyan, chooses a random different color every fourth beat, and cubic-fades opacity from 1 toward 0.15; hidden before song zero. | `L:2651-2653` preserves the palette/fade family using a deterministic color sequence and 24 opacity steps; the new map has responsive 3D windows. The saved Paco record observes 100 responsive windows. Randomness and quantization are declared adaptation differences, not absent callbacks or evidence of a broken stage. |
| Funk101 / highschool | `S/data/stages/highschool.xml:8-10` crowd/leaves/petals; `highschool.hx:4-12` camera-dependent floor skew/scale, crowd shadow and player camera bias. | `SS:228` excludes crowd and exports leaves/petals as still PNG layers, without a stage animation callback. Floor perspective and pixel art belong to the deliberate 3D transformation; the player camera bias is independently portable (CODE-05). |
| Oh Brother / bro | `S/songs/oh brother/scripts/yea.hx:1-12` sets GF dance divisor 2, then 1 at beat 287, then 2 at beat 415. | No generated local cue/profile exists for these GF changes. The chosen chart's third strumline is empty and hidden; stage performers/extra GF art are not imported here. Treat this as a declared character-animation/presentation gap unless a compatible visible GF actor is selected. The scroll-speed cues at those same beats are separate and do exist. |
| Tank / Firebrand | `tank.hx:9-13` moving clouds; `tank.xml:9,18-21` box and hidden burst; original tank character animation calls at `tank.hx:114,121,126`. | `SS:232` excludes clouds/box from the old layer list. The authored map and separate callback art are intentional 3D composition choices. No request to replace the finished map follows from this omission. Missing tank rig clips remain explicitly unavailable, as required by the handoff. |
| Room / Memory Card; bro / Oh Brother | `room.xml:10` front layer; `bro.xml:17` chair. | `SS:226,230` excludes these foreground entries. Preserve as scene-inventory differences if layered export is still used; do not label the new 3D furniture/layout wrong solely from that whitelist. |

Funk101's per-strum speed remains a **known, explicitly reported open gap**: source opponent speed 2 versus chart speed 2.6 (`S/songs/funk101/charts/normal.json:1`), flattened by `C:1234-1239,1269`. The built warning `per-strum-scroll-speed` is present. This audit neither calls it newly fixed nor silently upgrades it to parity. A future implementation needs separate side velocity support, preserving note hit times; test opponent velocity at 2 and player at 2.6, including sustain spacing and cleanup.

## Event APIs, timing and shots reviewed without a new defect claim

The supplied pack uses six explicit chart event families: Camera Movement, Camera Modulo Change, Play Animation, Scroll Speed Change, BPM Change and HScript Call. `C:151-155,721-753,932-968,1016-1018` contains the relevant translations. These are source-reviewed translations and parameter shapes, not execution of a Codename event API.

- Camera turns: the hash-matched `S/songs/camera.hx:25-36` changes target with a one-second linear tween. `C:455-477` emits duration `bpm/15` in native steps and uses the current BPM while compiling sorted events. Firebrand's 150->123 change at 76800 ms is present in both `bpmChanges` and section timing. Oh Brother's metadata 92.5 is overridden by its time-zero 185 BPM event. These are already implemented; see `tests/test_codename_import.py:1028-1047` for existing expectations. This audit read those tests and did not run them.
- Scroll: Oh Brother exports `[true,2.8,4,"linear","In"]` at 93081.0810810811 ms (beat 287 at 185 BPM), and `[true,2,4,"linear","In"]` at 134594.594594595 ms (beat 415). The chart cues are present. Native tween-duration/easing semantics and per-frame receptor movement were not re-observed.
- Play Animation: Firebrand's two `ugh` cues at 18800 and 70000 ms route through `Codename Play Animation`, with side mapping from the first strumline type. `C:353-354` already states that a matching animation is required. Native routing alone is not evidence that the selected avatar owns an `ugh` clip.
- HScript calls: only exact string argument forms for `beatSwitch` 0-4 and `tankShoot` empty are accepted (`C:375-379`), and real ports require the reviewed tank script hash. Generic known calls remain counted no-ops without that profile; arbitrary functions remain unsupported. Do not extend this into a generic evaluator.
- Shot timing and motion: source `tank.hx:109-129` triggers burst/sound immediately, waits 400 ms, moves dad 700 pixels left, returns linearly for 1000 ms, then requests idle. `L:4710-4732,4747-4759` implements a 24 fps burst and 7-stud return path starting 400 ms after the dispatched call; teardown restores captured actor positions at `L:4690-4695,4851-4856`. Both source shot times, 32000 and 49900 ms, have sound cues in `SS:279-282` and the built manifest. This is established partial support, not missing shot logic.
- Frame evidence: `SS:269-284` creates a ten-frame burst sequence from the supplied atlas, and runtime selects those frames by song time. `tank.xml:18-20` declares a non-looping animation without an explicit FPS. Source engine default FPS and final-frame hold behavior were not established from an engine implementation in this audit. Runtime hides all burst pages once its frame number exceeds ten (`L:4714-4723`); whether that differs visibly from the source's terminal frame remains an open question, not a confirmed bug. A later comparison should inspect frames at shot+0/41.667/375/416.667 ms and the terminal frame's actual alpha.
- Saved shot proof: `build/event-ports-firebrand-1.5.7-verification.json:1` records both shots, nine switches, modes 0-4, ten observed frames, 11/11 callback images ready, nonzero gun-sound loudness, maximum displacement 6.92880249 studs and completed return, through 95009.568844 ms at 2x. That sampling does not establish every-frame frame timing, exact 7-stud peak, or native animation-clip fidelity. It predates the 1.6.0 kiln addition.

Suggested focused shot regression after any related change: use the two actual cue times, require no displacement before +400 ms, expected half-return at +900 ms and restored position by +1400 ms, sound cue ownership and all ten frame IDs. Exercise Stop during death wait, return and burst, and replay into a second shot. Preserve unavailable-animation reporting rather than claiming substituted avatar clips are originals. Dispatch currently uses `nowMs(ctx)` for `state.shot` (`L:4749`); exact phase under delayed event delivery should be measured before claiming clock-perfect shot alignment.

## Hash inventory

SHA-256, computed read-only during this audit:

| File | SHA-256 |
| --- | --- |
| `C` | `d1d9b181bd4a5f2dba6397f9378cd544fc5a703ff014dcac118a8c5c1e9b9ce8` |
| `SS` | `40016647e314de7be43cbfba61b19fdf71137bbbc21fbf68e8c65c1ad3271878` |
| `L` and `build/deployed-fnfmodtest_loader-1.6.0.luau` | `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` |
| `runtime/StageRehearsal.client.luau` | `7fd89e06b0494d304f2e4340eda0b5d2d206e6ef8de0192efe1f6402a04a1c3e` |
| `tools/stage_rehearsal.py` | `8dcb722ce5dba817eb41a2fe9ca6404486b78b92017fce3f35296dd227b47f41` |
| `tests/test_stage_upgrade.py` | `09b64b7f959675f18e2b1afe203f3513d6ad068dc4f59c7f04010cea0bb99aec` |
| `B/manifest.json` | `7d7d22cf9a1bb912782e9eb8fbd2ba571adfd9f44002d1fa5f33daf869df8101` |
| `S/data/stages/tank.hx` | `801d1675de4e616bd5296b8765798bb98395177f7e1f57a99517af6080b64c5b` |
| `S/data/stages/tank.xml` | `043fb18134397aef0bc286ce6717e631ac70780babcee107308c1562e0a8d00b` |
| `S/data/stages/backrooms.hx` | `8f8d4c8c9ffa25194de4bc4772091aef85092b8fad8e78c0f7db9a66df21aa24` |
| `S/data/stages/ena.hx` | `ccc6b8a6b0ab5f6427930606629710562368d9dad33aacd8d532b80c3eba875c` |
| `S/data/stages/highschool.hx` | `1ca57456bf7d95bc9c8665c9201bb661f0167fb63f35863d807e6365f19330d0` |
| `S/data/stages/philly.hx` | `8cd0bdc7fe0659eb4dd54a4d46f3b9e2137e973ea1d8d959094e19decccf31ef` |
| `S/data/scripts/retromode.hx` | `6c58b24ed39f0a4aa86009fbe707982191e4e254fc72ab0eaccf4bf1aa396e62` |
| `S/songs/camera.hx` | `c064bd6326746c7777a66e1b3dc2c31358f82413933da3e3b39f25a34b0c2378` |
| `S/songs/oh brother/scripts/yea.hx` | `33dce3b65cc3d46c4a135c68b9e7fa74fd73bc4fc016fc5379ef41392a5d3419` |
| `S/songs/memory card/song/Inst.ogg` and its built copy | `37b5ed15340d184e51c20ed9c6a05169574b6e99435e42c53b2ca40643887fb0` |
| `S/songs/memory card/song/Voices.ogg` and its built copy | `cf9b82ef0fe9be224dc43796b7015591f36870041ea5227e7803f161cade566a` |
| `build/stage-upgrade-1.6.0-playback-verification.json` | `503955e6abe7ff7ea9c99fa2ee71e23af97a4a9bfdcec452b9e7c9ab683067af` |
| `build/event-ports-firebrand-1.5.7-verification.json` | `25fc9dde5464d8273830bb963c14340cc1f6a5bf6088d49261cfd26e51380d57` |

All eight source chart hashes and built chart hashes matched their manifest values. A separate comparison flattened built sections, sorted notes by time/lane, and matched every `[time,lane,sustain,type]` row against the supplied first two strumlines, including side-to-lane mapping. This establishes data preservation, not playable compatibility with the chosen recordings or native per-strum speed.

| Song, Normal difficulty | Supplied `S/songs/<source>/charts/normal.json` SHA-256 | Built `B/Charts/<id>.normal.json` SHA-256 |
| --- | --- | --- |
| backrooms | `c78cbcd5dc9a332a008b23b14b4b1996cbed3d4632465f5ab5919f36139d6772` | `6a733cbd6cbf3f21e95e180461971f140bce36525886f6b2a02ffcbc43cd0b6e` |
| ena | `77e76b02a2d95aa592c615643ca7fb53e1dd59ed23e206a08aec22ef87c06fce` | `d39982152b3e67c37cdf6288d5c37b03db5a80c469ce7b09bba3924caeb34c37` |
| firebrand | `d923c8717012a6612c5ab9bdfde51f240543b0a65ada96376391a6fc92fe2324` | `bb4090b0d06c8281a843518ecd0ae20a4a913a83b5eeec41e38c4f948d2c2283` |
| funk101 | `14a255075e7d6a983b6a53bbc15ed2505ec8e21149fe5460a25a04f1d4b7dead` | `7898703ad8b4036c72f3a178c59d1805c4cf38d49bad1d8f69ff8955c10fcd14` |
| memory card / memory-card | `f4004ac0896847c60f7d26dd03f4afed77038396e2c3b674054b053ce7b4dfb6` | `78c5b94e848fb117b2542bfe980f743b3123b34ad27d6013880df518a6a3083a` |
| oh brother / oh-brother | `6c5a832b0d2b3eb18b14376c302b34f16e78a6c7291b09b6897c2515a7917647` | `d63dd3759d8c09a4682c42e6bfcca5d49598298160bdd8c8844fc1e5c53b5181` |
| paco | `b59e25e07fb919361038fd1634c930aa608e75b9900690a71cf6c0192b71f89f` | `6794347729b976c91c198f048623c86f8bb0e8dd9828148946592067789fa5ab` |
| snowed in / snowed-in | `f74ff803018319ad8cb31719969ee00940bea6ea54eb498993f422b0787d2fc4` | `97457dcf8d916da923540a41dce609c19d1d39b1280a478d88ad2705d6e5d62f` |

Report checks: each CODE finding includes severity, source and adapter/runtime locations qualified by hashes, affected cues, observable scope, a proposed fix and a regression/live plan. Static deductions, pre-existing live records and unperformed checks are distinguished. Only this requested report was authored.
