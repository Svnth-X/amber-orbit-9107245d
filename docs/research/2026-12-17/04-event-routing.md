# Worker 04: event routing inventory

Baseline: `ff46c7b`, converter 1.8.10, loader 1.6.0. The inspected runtime SHA-256 is `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0`, matching HANDOFF's deployed snapshot. Research only: no original script/binary execution, live tools, source changes, test changes, configuration changes or git mutations. Only this report was written.

## Evidence and counts

Read HANDOFF and TODO first; previously fixed Bullshit note hiding, Friedrice opening ordering, Aire sprite animation routing, empty Mesmerized beat-idle disable, camera offsets, cubic/circular aliases and Yuh zoom-completion reset are not new findings here. Their remaining explicitly documented limitations are distinguished below.

Read all event adapter modules, the converter event compiler/post-processing, runtime event extraction/dispatch/scheduling, audit generator and generated JSON. Enumerated every event-report row and decoded every manifest-selected built chart. All 113 current chart bytes match their manifest hashes. Resolved all 725 inventoried original script records to matching SHA-256 files using suffix paths under the external extracted root and local `FNFModTest (Uses Codename Engine)`. This establishes file identity, not semantic review of every callback body. Selected original callback bodies were read as inert text. No claim of exhaustive semantic fidelity across 725 scripts is made.

Paths beginning `EXT/` mean `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`. Paths beginning `SRC/` below identify source-relative paths recorded by the corresponding manifest/import report. Exact source chart hashes are available in every manifest difficulty's `sourceSha256`; source scripts carry `sha256`. These are evidence locators, not execution inputs.

| Inventory | Count |
|---|---:|
| Packs / songs / difficulty charts | 14 / 97 / 113 |
| Case-sensitive source event names, including empty name | 84 |
| Merged source event occurrences across difficulties | 8,856 |
| Event-name/difficulty report rows | 339 |
| Native timestamp groups / contained actions / native action names | 11,967 / 17,334 / 21 |
| Built `song.camEvents` entries | 7,410 |
| Built top-level `bpmChanges` entries | 46 |
| Built top-level `pfnEvents` entries | 159 |

Source report rows classify 5,889 cues native, 2,875 partial, 36 supported, 29 source-noop, 14 unsupported and 13 ignored. These are aggregate row statuses, so mixed ignored/ported cues inherit their row's partial label. Actual delivery counters sum exactly to 8,856: `song.events=6862`, `song.camEvents=1719`, `pfnEvents=159`, `scene.cues=17`, `bpmChanges=2`, `superseded=40`, `coalesced=11`, `ignored=17`, `source-noop=29`. Generated script effects and automatic section/note camera changes explain why built native actions/camera entries exceed source route counts. `sourceEvents` in Psych import reports contains raw embedded plus external copies; it must not be summed as the merged playable cue count.

## Route architecture

`converters/codename_to_afn.py:884` compiles supported effects into `song.events`, target controls into `song.camEvents`, and unknown/local events into top-level `pfnEvents`. Psych collection adapters run first at `:2305`; their consumed indices bypass generic translation at `:928`. Scene/media post-processing at `:2778` removes staged originals from `pfnEvents`, moves their route counters to `scene.cues`, removes the two policy-excluded character cues, and removes 29 calls to the empty Health Bar Transition handler. This removal is deliberate, not silent loss of staged media.

Runtime `:2160` extracts only top-level `pfnEvents`, preserving same-time sequence; it never reschedules native chart effects. Native aliases are resolved to function values once (`evidence/decompiled/Events.lua:907`); instrumenting an alias's canonical table entry is insufficient to trace all callers. Native `Client.addEvent` sorts only timestamps (`evidence/decompiled/Client.lua:5640`), whereas the local timeline uses `(time,seq)` (`runtime:2213`). No global ordering contract exists between local, native camera, native event and scene cue delivery.

The current 159 local entries are exactly: Play Animation 8, Alt Idle Animation 19, Frenemy Song Credit 18, Change Character 94, PFN Stage Call 11, PFN Beat Idle 3, PFN Character Trail 1, zoom out 3 and CamZoom Change 2. The last five cues reach the unsupported fallback at `runtime:5623`. The nine Miku Change Character cues also lack visible replacement support. Other local animation calls remain conditional on compatible assets.

All 11 Firebrand HScript callbacks are converted to PFN Stage Call, not the whitelist-only branch: `beatSwitch` nine, `tankShoot` two. Reviewed source gate: `stage_scenes.FIREBRAND_STAGE=801d1675de4e616bd5296b8765798bb98395177f7e1f57a99517af6080b64c5b`. Converter `:1016`, runtime `:5357`; partial because original rig actions are unavailable. Generic HScript Call at runtime `:5434` still counts exact beatSwitch string arguments 0..4 and tankShoot empty argument as no-ops. Zero such generic entries are present in these 113 built charts. Candidate Dead Air MyCamZoom and 77rings reddick adapters are deliberately disconnected (`candidate_effects.py:1`); zero events bearing those names are present in this built corpus.

## Findings

### EVENT-01: High, reverse Camera Flash changes target and sometimes reverses the wrong direction

Affected: Kora Da Pulse Fox / Hard, 81 reverse black cues; Not Triple Times / Hard, 5; Sum Dubstep With Beep / Hard, 2 reverse cues, one black and one white. Total 88 reverse cues. Source chart identities: `songs/Da Pulse Fox/charts/Hard.json`, SHA `5823e51064bf8e861f122b2c8961ee6c939304868c4926aa7d29457315fa69c8`; `songs/Not triple times/charts/hard.json`, SHA `3c8a302635579e777a0485c0578231165f8aeb968535afabdf96b17f1baf6bcd`; `songs/sum dubstep with beep/charts/Hard.json`, SHA `3af2cf697bb5639ac9a568539037bea146ae8cb47973843ef3ba9c87fe1b2b77`. Chart JSON event records are the source references; line-oriented locations depend on the compact source layout.

`codename_to_afn.py:945-960` honors camHUD versus camGame for ordinary flashes, but the reverse-black special case always emits `Afternight Fade Underlay`, ignoring `camera`. Thus all 87 black reverse camHUD cues become underlays that cannot cover the native notes/HUD. The reverse-white cue at 222975 ms becomes a normal Afternight Flash: transparent-to-white is changed into white-to-transparent. The supplied native engine already supports reverse aliases and camera target selection (`evidence/decompiled/Events.lua:354-396`, `:847-858`). The report labels these rows native, understating both losses. The generated reset at the end of black fades also creates ordering collisions; see EVENT-07.

Fix: route through the appropriate native reverse flash alias with color and camera intact, or explicitly classify a chosen persistence approximation. Proving tests: real source cue fixtures for both colors and both cameras, compare opacity direction at start/middle/end; assert camHUD cues cover notes/HUD, and test interruption plus overlapping cues and both playback rates. This finding is static, not a new visual observation.

### EVENT-02: Medium, Psych beat settings multiply the interval by four twice

Affected: 13 native Bop actions generated from 13 Set Property cues across Detrás del Palo / Normal (2), Deadair70L / Buck (1), 12am / Normal (3), Morado / Normal (3), Paint / Normal (1), Pizza Time / Normal (1), Yuh / Normal (2). Two Detrás zero-multiplier cues mask the timing error while disabled; large sentinel intervals also mask visible differences. The important finite restoration examples set default interval 4.

`codename_to_afn.py:382-403` stores Psych `beatsPerZoom` as beats but emits `[beats * 4, multiplier]`. Native `Codename Camera Bop` again multiplies list[1] by 4 at `evidence/decompiled/Events.lua:778-786`; the step consumer is `Client.lua:7338`. Default four-beat setting becomes 64 steps (16 beats), not 16 steps. Example built Deadair70L at 0 ms is `[16,1]`; native state becomes 64. Source chart `assets/shared/data/deadair70L/deadair70l-buck.json`, SHA `4c96dca5a987711e33135b6fa026e75e392878046ba76b001fb964f2c42c3d0a`. 12am source chart SHA `afb01488c574644b38f080231ab8f4240f2766205548987db3e5113da9f9bba5` has false at 19591.837 ms and true at 39183.673/78367.347 ms.

Fix: emit beats to this native handler, preserving the explicit unit conversion already used by Codename Camera Modulo Change. Proving tests must pass output through the actual native multiplication and step modulo, checking pulse beats at 4/8/12, disabling/re-enabling and sentinel intervals. Tests that assert only `[16,1]` preserve the bug. Separately, `EXT/yerman/mods/data/12am/12am.lua:7-9` sets a huge initial interval that this adapter does not reproduce; do not conflate that callback omission with the double multiplication.

### EVENT-03: Medium, Yuh testZoom changes defaults and omits source pulse suppression

Affected: all 34 `['testZoom','']` blank-name cues in Yuh / Normal, from 56888.889 to 68777.778 ms; `killTest` at 69333.333 ms is then counted consumed with no emitted cancellation. Source `EXT/yerman/mods/stages/fuegobg.lua:98-119`, SHA `c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f`; source chart SHA `7d322deb0381541b0973b70594c584e72db34dac10987a1a175bbbca07ef4acf`.

Source cancels current zoom tweens, disables camZooming, tweens current game zoom to 0.6525 for a quarter beat, adds HUD zoom relative to its current value and re-enables pulses on completion. It does not assign defaultCamZoom here. Adapter `yerman_effects.py:513-520` emits Codename Camera Zoom for both cameras and tracks HUD zoom from a hard-coded 1. Native handler at `Events.lua:881-897` writes both defaultZoom and zoom. This pins game default to 0.6525/stageZoom and makes HUD default grow by 0.01305 per cue; native pulses remain enabled. This is separate from the fixed zoomIn completion reset at 28 seconds. HANDOFF's measured HUD default 1.4437 is evidence that the adapter ran, not proof of source semantics.

Fix: scoped current-zoom tween route with cancellation and pulse-enable state, completion ownership and restoration; preserve both defaults, compute HUD delta from current state, and make killTest cancel only relevant pending tweens. Proving tests: seeded non-default current/default zooms, 34 real cue times, pulse coincident with a cue, overlapping tweens, completion/killTest, Stop/replay and 1x/2x. Do not regress the already fixed ninth-parameter zoomIn completion behavior.

### EVENT-04: Medium, HUD targets are partial in known routes

Affected: Yerman HUD bye bye 26 cues, including 25 endpoint cues and Verbalase's one fractional cue; Yuh player-only opening hide plus one fadeHUD reveal at 8333.333 ms. Source `EXT/yerman/mods/custom_events/HUD bye bye.lua:1-4`, SHA `ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b`, tweens the entire source camHUD with quadIn. Source fuegobg hash in EVENT-03, lines 26-30 and 65-72, hides/reveals playerStrums only.

`yerman_effects.py:404-412` routes 0/1 endpoints to native HUD Fade, which calls only HUDApi (`Events.lua:397`), while fractional alpha uses Game Alpha, which also changes all receptors (`:458`). Yuh `:501-503` uses all-receptor plus HUD Game Fade and never exports the initial player-only hide. Consequently targeting changes with alpha value and source-specific sides are lost. These gaps are already in TODO:38; retain them as open confirmed partial behavior rather than a new regression.

Fix: explicit alpha channels for HUD, all notes or player notes, with matching easing and initial state. Proving tests: source-target masks at every endpoint/fractional cue, four player versus four opponent receptors and HUD, seek/replay/Stop, including Verbalase 64000 ms alpha 0.3. Preserve the existing Bullshit fix.

### EVENT-05: Medium, meaningful blank-name Mens callbacks are classified as ignored

Affected: Mens Finale / Buck and Buck-2 each contain `mens event/17` at 155195.531 ms and `mens event/emo` at 155530.726 ms: four merged cues. Both difficulty rows use blank event name, carry `preserved=true`, and have mixed deliveries (Buck 21 native +2 ignored; Buck-2 19 native +2 ignored). Source `EXT/yen/assets/shared/data/mens-finale/script.hx:144`, `:417-435`, SHA `9f80029dedca903b5ef97522572ba5aa5b3cd48f00fb6cb7383e9ee308cf0485`.

`yen_effects.py:306-311` deliberately continues without consuming these events. Generic compiler `codename_to_afn.py:930` then calls them blank/ignored; row-wide partial override at `:1098` replaces the reason with the generic reviewed-adaptation sentence. The source `emo` actively fades time/score over five seconds, opponent notes over 2.5 seconds, video over five seconds, changes character colors and stops rotation. Adapter only truncates fire video when applicable, without those source fades. `17` moves ten stage layers upward over five seconds; this is scenery, not solely intentionally excluded character art.

Fix: classify by blank-event parameters and record unsupported subeffects; port HUD/opponent-note fade channels separately from character/scenery policy. For retained 3D scenery, explicitly declare approximation or implement the selected movement. Proving tests: per-subcommand route records for both real charts, alpha interpolation at start/middle/end and no player-note hiding; assert ignored only for genuinely empty/unhandled source no-ops.

### EVENT-06: Medium, Image Flash is marked complete despite camera/placement loss

Affected: four Frenemy Image Flash cues, classified supported-port after scene promotion. Source `EXT/frenemy update possibly/custom_events/Image Flash.lua:1-5`, SHA `d43d47a37215e47bbce54e699ec90df6966945ca7ad600b6aff3ee5864676436`, creates the chosen image at (0,0), foreground, camera other. `stage_scenes.py:414-418` stages cricket/shwardeath until chart duration with no rect, source camera or source-sized placement. Converter `:2830-2834` reports supported-port because Image Flash is absent from PSYCH_APPROXIMATIONS, overriding the earlier white-flash partial explanation. Runtime generic Image Flash at `:5514` is not the actual route for these four built cues.

Fix: carry source placement/camera/lifetime semantics into scene cues, or report a partial port with omitted details. Proving tests: actual four source params mapped to scene cues, label placement/size/layer versus source, repeated event replaces prior sprite, and cleanup. Current code proves asset staging, not full presentation equivalence. Otherfloor has a different same-named handler (SHA `ad0d9baafa6b0703f0b3c9e696de6f5adc8ed3648443df091cbb75c879d42236`); never generalize the Frenemy route to it.

### EVENT-07: Medium, native same-time effect order remains unsafe outside Friedrice

Confirmed emitted hazard: Sweet Business / Buck opening has `[Fade Underlay,0,1]` then `[Fade Underlay,10,0]` at exactly 0 ms (`yen_effects.py:657-658`). Source `EXT/yen/assets/shared/data/sweet-business/scripts/script.hx:22-27`, SHA `bf6d082226b99b58a522f0b8b9f44edea642d75602fc6959db34ad8d171471fa`, performs one black flash on song start. Native insertion sorts only timestamp (`Client.lua:5640-5648`); Fade shares/cancels its tween (`Events.lua:465-480`). Reversal leaves black active instead of revealing. This is a static reachable ordering risk, not a newly observed black screen. Source chart SHA `e5717a09320e73e341dc7887cf69e537359a27b0a8f925ce0f2cf6b81d311f30`.

HANDOFF/TODO already identify 34 Da Pulse Fox reset/fade pairs, two same-target Nocturnal fades and identical Simpgirl duplicates. EVENT-01's generated reverse resets contribute to this issue. Local `(time,seq)` stability does not fix native sorting.

Fix: one semantic native flash for Sweet Business, remove synthetic reset dependencies where a native reverse flash suffices, or a stable native-compatible delivery mechanism. Proving tests: native insertion/sort/cancellation model under both equal-time orders and longer interleaved queues, 1x/2x, Stop during transition; preserve the fixed Friedrice separation at 0 and 115.385 ms. Identical duplicates alone do not establish visible loss.

### EVENT-08: Medium, source-route audits hide coalesced/superseded samples and callback detail

Affected: 40 superseded cues and 11 coalesced cues across ImportedMod Ena (6 coalesced), Memory Card (39 superseded,1 coalesced), Oh Brother (1 coalesced), Kora Sum Dubstep (1 superseded), Blueballed three difficulties (1 coalesced each). These are explicit converter delivery counters, not all bugs: simultaneous target last-wins is intentional. However rows remain native and `fidelity_audit.py:278-279` discards all sourceSamples for native rows, including these lossy/combined rows. `event_inventory:280-292` also drops the HScript `calls` breakdown and `preserved` metadata rather than retaining it. The callback marker list `:23-39` has only 15 names and excludes onSongStart/onCreatePost equivalents in other engines, onEventPost, onSectionHit, etc.; this is disclosed as literal scanning, but 725 resolved/hash-verified files are not 725 reviewed callback implementations.

Fix: preserve source samples for any row with superseded/coalesced/ignored/unsupported counters, retain per-call detail, and add explicit unknown/unevaluated callback coverage. Proving tests: generated audit fixture with a native row containing superseded delivery, mixed blank row and HScript calls; assert original source cue identities/parameters remain inspectable. `_camera_turns` at converter `:435` ignores easing/duration when coalescing repeated target/position; existing `tests/test_event_coverage.py:140` deliberately expects repeated tweens to disappear. A restarted tween can matter while the prior pan is still in flight. No affected real Psych camera-tween cue is established by this inventory, so this last point is a general latent issue, not a counted corpus regression.

### EVENT-09: Low, aggregate unsupported count obscures known runtime gaps

`docs/fidelity-audit.json:31-40` reports 9 difficulties with unsupported/ignored/no-op routes because `fidelity_audit.py:391` filters only top-level row status. The 11 source-noop rows are intentionally excluded, but the four ignored Mens subcommands inside partial rows are also excluded. Nineteen alternate-idle cues and 85 partial Character Change cues can fail or only change icons at runtime while retaining partial row status. Miku's nine additional Character Change cues are already unsupported; missing visible swaps are separately tracked in TODO:41. Do not count 11 GF skips as failed visible character swaps.

Fix: retain separate counts for missing runtime implementation, policy omission, source-noop, approximation and asset-dependent failure, and count mixed delivery subroutes. Report route completeness and observations separately. Proving tests: a partial row with ignored count, a source-noop row, GF-only skip and unavailable animation; verify independent totals, no inferred full fidelity. The audit explicitly names archived loader 1.5.10 (`scope.runtimeSource`), so its staleness is disclosed rather than a false version claim. Regenerate against 1.6.0 only after labeling the evidence scope, without replacing old live evidence.

### EVENT-10: Low, broad converter warnings contradict enabled event/media ports

`codename_to_afn.py:2512-2515` still starts Psych pack conversion with a warning that countdown presentation and stages are omitted; `:3042-3044` similarly says stage/character names are provenance only and stage callbacks are counted. Some pack conditions replace stage warnings, but these strings cannot accurately summarize every currently enabled scene, imported countdown and Firebrand PFN Stage Call route. Per-event statuses are more accurate. `runtime-events-required` also suggests a local-event dependency while most effects are already native and all 11 Firebrand callbacks have an asset-backed partial route.

Fix: derive warnings from actual enabled outputs and distinguish arbitrary source execution (never enabled) from data adapters (enabled). Proving tests: manifest warnings for one asset-enabled Firebrand pack, one scene-enabled Psych pack, one imported-countdown pack and generic unsupported fixture. Preserve the important scripts-not-executed warning. No unsupported source code should be evaluated to silence these warnings.

### EVENT-11: Medium, consumed-event delivery counts guess the route from timestamp equality

`codename_to_afn.py:928-929` labels every adapter-consumed event `song.camEvents` if any control shares its exact timestamp, otherwise `song.events`. This does not inspect which outputs that input generated. Adapter controls commonly round times to three decimals (`yen_effects.py:138,372`), while source event times retain more precision. All three Sweet Business Set Camera Target cues consequently report song.events even though `yen_effects.py:359-389` emits camera controls, not event effects. Conversely unrelated zoom/brightness/pulse inputs are credited to camEvents when a camera control coincides. Aggregating routes from manifests is therefore an accounting inventory, not an exact input-to-output graph.

Affected identities/cue count: three Set Camera Target cues in Sweet Business / Buck are directly confirmed (33837.2093023256, 116821.559713237, 117216.296555342 ms; source chart hash in EVENT-07). Additional affected names include Add Default Camera Zoom, cameraZoomIn, gaz, HUD bye bye and Stahen0; the inventory contains mixed camera/event routes for these, but exact misattributed cue counts require tracking adapter output provenance. Actual camera playback loss is not implied by this reporting defect.

Fix: adapters return explicit per-input route/output references, including multiple outputs and deliberate omissions; count each input once while retaining its output references. Proving tests: controls rounded from non-integer-millisecond inputs, a zoom sharing a target timestamp, a target plus native side effect, and a scene-only consumed cue. Assert route attribution from provenance rather than equality. The 8,856 source-occurrence reconciliation remains valid, but its 1,719/6,862 camera/event subdivision must carry this limitation.

## Complete source-name delivery grouping

This is the current manifest delivery union across difficulties. It deliberately exposes EVENT-11's inaccurate attribution rather than correcting counts by assumption. Runtime-renamed PFN events are described above; source HScript Call is PFN Stage Call in these builds. Scene rows can also retain native surrogates, so this table describes source report accounting, not exclusive output behavior.

| Reported delivery union | Source names |
|---|---|
| bpmChanges | BPM Change |
| coalesced + song.camEvents | camera_target |
| coalesced + song.camEvents + superseded | Camera Movement |
| ignored | angela; CInematics (with HUD); unangela |
| ignored + song.camEvents + song.events | empty name |
| pfnEvents | Alt Idle Animation; Change Character; Frenemy Song Credit; HScript Call; onBeat; Toggle Trail; zoom out |
| pfnEvents + song.events | CamZoom Change; Play Animation |
| scene.cues | ahha; foto; Image Flash; Play Sound; playVideo |
| song.camEvents | Camera Follow Pos; camera tween; ortasikis |
| song.camEvents + song.events | Add Default Camera Zoom; cameraZoomIn; gaz; HUD bye bye; Stahen0 |
| song.camEvents + superseded | Camera Position |
| song.events | Add Camera Zoom; Asylum Chat; Black Screen; BlackScreen; Blammed Lights; Cam Boom Speed; Cam Speed; Cam Zoom Tween; CamBoomSpeed; camera angle bro; Camera Flash; Camera Modulo Change; Camera Switch; Camera Zoom; Camera zoom with tween; CamSwing; Change Camera Zooming Mult; Change Scroll Speed; CharSwing; Cinematics; Cinematics (With HUD); Custom Flash; Dame Tu Cosita; flash; Flash Camera; Hey!; hide hud; Hide_HealthBar; HUD Bounce; IntroMusic; izzybgcamera; Kaboom; ModchartBounce; NEW Add Camera Zoom; NewBounceHUD; Philly Glow; PopUp; Screamers; Screen Shake; Scroll Speed Change; Set Cam Zoom; Set Camera Target; Set Camera Zoom; Set Property; sub; Tilt Camera; Tinky; TinkyScreamer; TooSlowFlashinShit; Usefull Add Camera Zoom; uwu; WARNING; Zoom Camera |
| source-noop | Health Bar Transition |

## Hash gates, aliases and deliberate non-support

Every literal 64-character gate in yen_effects, yerman_effects, psych_shortpacks and stahen_effects matches at least one current manifest source chart or script hash. No malformed hash literal was found. This rules out dead constants from missing inventory files, not per-difficulty scope mistakes. Hashes are gathered by shared custom_events/scripts plus the declared resource directory/scripts, chart, optional external events and stage (`codename_to_afn.py:2650-2663`). Scripts included indirectly through addLuaScript/addHScript are not generally traversed. Therefore file presence in the 725 inventory does not guarantee inclusion in a specific difficulty's hash set.

Sweet Business Old is a useful non-bug caution: its declared song is `Sweet Business Old`, and its reviewed kawaii source explicitly removes itself for Old at `EXT/yen/assets/shared/data/sweet-business/kawaii.lua:9-10` (SHA `ca4600ecfa50a12fddbba7d3e8b7179cf758da5e52899167cdc26b18516c9703`). Its dormant Old branch at lines 24-46 cannot be declared missing runtime support merely because adapter `yen_effects.py:659` fails to emit those zooms. Built Old has no Set Camera Zoom actions; establishing original load/unload order is necessary before treating that as a gate defect. No additional known-asset hash-gate regression is confirmed in this report.

Known exclusions: 29 Health Bar Transition cues across 11 Yerman difficulties refer to a zero-byte source file, SHA `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. Five `CInematics (with HUD)` Mesmerized cues differ from the source's case-sensitive `Cinematics (With HUD)` check and correctly remain ignored. Six entirely empty-name/empty-parameter source cues are harmless ignored placeholders. Angela/unangela in Crypwalk are two intentional policy omissions, not missing arbitrary event handling. The four meaningful Mens ignored cues are different (EVENT-05). Aura's three zoom out cues lack a matching supplied handler; their unsupported label is appropriate, with original behavior unresolved. Contrast's two CamZoom Change cues include a transient overwritten delta and an empty amount that errors in source; preserving them as unsupported is more honest than a sustained zoom surrogate.

No remaining unsupported cubic/circular native zoom token was found among the current built Codename Camera Zoom actions. Current built count is 859, including instant actions; HANDOFF's earlier 821 tween count is a different scope, not an inconsistency by itself.

## Complete case-sensitive event-name inventory

N=native row status, P=partial-port, S=supported-port, U=unsupported, I=ignored, O=source-noop. Counts include all difficulties; mixed statuses are explicitly split. Route class names refer to conversion, not observed success. Blank name has 153 P and 6 I; the 153 P includes the four ignored Mens subcommands.

| Source name | Cues | Status |
|---|---:|---|
| empty name | 159 | P153 I6 |
| Add Camera Zoom | 2915 | N |
| Add Default Camera Zoom | 122 | P |
| ahha | 7 | P |
| Alt Idle Animation | 19 | P |
| angela | 1 | I |
| Asylum Chat | 7 | P |
| Black Screen | 11 | P |
| BlackScreen | 30 | N |
| Blammed Lights | 1 | N |
| BPM Change | 2 | N |
| Cam Boom Speed | 21 | P |
| Cam Speed | 5 | N |
| Cam Zoom Tween | 4 | N |
| CamBoomSpeed | 7 | N |
| camera angle bro | 18 | P |
| Camera Flash | 225 | N217 P8 |
| Camera Follow Pos | 2 | P |
| Camera Modulo Change | 5 | N |
| Camera Movement | 233 | N |
| Camera Position | 1273 | N |
| Camera Switch | 4 | P |
| camera tween | 18 | P |
| Camera Zoom | 195 | N |
| Camera zoom with tween | 333 | N |
| camera_target | 111 | N |
| cameraZoomIn | 71 | P |
| CamSwing | 2 | P |
| CamZoom Change | 42 | P40 U2 |
| Change Camera Zooming Mult | 4 | P |
| Change Character | 94 | P85 U9 |
| Change Scroll Speed | 21 | N |
| CharSwing | 2 | P |
| Cinematics | 4 | P |
| CInematics (with HUD) | 5 | I |
| Cinematics (With HUD) | 23 | P |
| Custom Flash | 3 | N |
| Dame Tu Cosita | 6 | P |
| flash | 33 | N |
| Flash Camera | 10 | N |
| foto | 1 | S |
| Frenemy Song Credit | 18 | S |
| gaz | 73 | P |
| Health Bar Transition | 29 | O |
| Hey! | 2 | N |
| hide hud | 14 | P |
| Hide_HealthBar | 1 | P |
| HScript Call | 11 | P |
| HUD Bounce | 4 | P |
| HUD bye bye | 26 | P |
| Image Flash | 4 | S |
| IntroMusic | 2 | P |
| izzybgcamera | 50 | P |
| Kaboom | 5 | P |
| ModchartBounce | 2 | P |
| NEW Add Camera Zoom | 81 | P |
| NewBounceHUD | 4 | P |
| onBeat | 3 | P |
| ortasikis | 72 | P |
| Philly Glow | 1 | P |
| Play Animation | 347 | N336 S8 P3 |
| Play Sound | 4 | S |
| playVideo | 1 | S |
| PopUp | 8 | P |
| Screamers | 4 | P |
| Screen Shake | 9 | N |
| Scroll Speed Change | 2 | N |
| Set Cam Zoom | 142 | N |
| Set Camera Target | 3 | P |
| Set Camera Zoom | 1 | P |
| Set Property | 40 | P |
| Stahen0 | 1547 | P |
| sub | 11 | P |
| Tilt Camera | 19 | P |
| Tinky | 1 | P |
| TinkyScreamer | 17 | P |
| Toggle Trail | 1 | P |
| TooSlowFlashinShit | 169 | P |
| unangela | 1 | I |
| Usefull Add Camera Zoom | 7 | P |
| uwu | 5 | P |
| WARNING | 12 | P |
| Zoom Camera | 51 | P |
| zoom out | 3 | U |

## Verification limits and next tests

Executed only inert Python standard-library readers/counts/hashes, plus file reads/searches. No converter rebuild, audit regeneration, unit-test suite or original runtime was run, since those can write outputs or fixtures outside the assigned report. All proving tests above are proposals, not claimed passes. A first counting pass looked for pfnEvents under song and returned zero; corrected top-level inspection produced the verified 159-entry inventory above. One inert inspection script initially assumed nested Psych `song`; corrected it for the flat Sweet Business Old chart. Neither attempt changed files.

Prioritize EVENT-01, EVENT-02 and EVENT-03 as concrete parameter/target semantic defects, then EVENT-05's concealed meaningful omissions. EVENT-04 and EVENT-07 were already tracked; this report supplies routing/count evidence. EVENT-06 needs presentation assertions before it can be called faithful. Audit and warning changes should retain old snapshot/live evidence and expose the missing distinctions rather than inflating a fidelity score.
