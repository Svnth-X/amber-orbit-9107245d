# Worker 15: remaining pack source behavior

Audit date: 2026-12-17. Requested baseline: `ff46c7b`, loader 1.6.0, converter 1.8.10. Read-only inspection of originals, converter/runtime source, built manifests/charts, tests and retained evidence. Only this report was written. No original Lua, Haxe, HScript, stahen or binary was executed; no live client or Studio tools were used; tests were inspected, not run.

`SRC/` below means the exact directory `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`. Repository paths are relative to the workspace. Source line numbers refer to the supplied text files. Hashes are SHA-256. References to native behavior are static readings of recovered source, subject to its decompiler limitations.

The Aire-only imported-character-sprite policy and Yerman omitted-character-art policy are intentional (`HANDOFF.md:144`, `TODO.md:19,38`). Proposals below use the existing 3D avatars or explicitly report missing original character behavior. They do not propose restoring excluded character overlays. Mesmerized's countdown recovery and beat-idle empty-value disable are completed fixes, not new defects.

## Coverage and integrity

| Pack | Songs / difficulties examined | Manifest script inventory | Provenance file hashes independently matched inside the correct external pack |
| --- | ---: | ---: | ---: |
| Miku x Slenderfan | 1 / 1 | 13 | 28 / 28 |
| Vs Kora | 4 / 4 | 35 | 61 / 61 |
| Otherfloor | 6 / 6 | 217 | 277 / 277 |
| Vs bweswees | 1 / 1 | 18 | 32 / 32 |
| FNF x Gameoverse | 1 / 1 | 16 | 48 / 48 |
| Pibby Rescript | 1 / 3 | 16 | 77 / 77 |
| Mesmerized | 1 / 1 | 61 | 85 / 85 |
| Total | 15 / 17 | 376 | 608 / 608 |

All 17 built chart hashes match their manifest `sha256`. All 17 source charts occur in the correctly scoped, hash-matching provenance inventory. All 18 `evidence/manifest.json` source records also match their local recovered-source files. No actual byte/hash mismatch was found in these checks. The 608 checks include assets already named by provenance; they do not establish that provenance lists every externally supplied file, or that every inventoried script runs for an imported song.

All 17 difficulties were inspected for event routes, note-type histograms, gameplay exports, scene changes/cues and countdown declarations. Semantic review focused on the source bodies cited in the findings and the matching adapter/runtime paths. This is not a semantic review of all 376 scripts. Native note handling was cross-checked in `evidence/decompiled/Client.lua:5422-5448`; native fade layering in `Events.lua:465-500`. No live song fidelity was newly established.

## Findings

### PACK-01: Mesmerized custom note movement is retained as labels, without a movement port

Severity: **High** for source gameplay/presentation fidelity. One song/difficulty, `mesmerized/mesmerized`; 185 chart rows: 144 `GoFasttrolled` and 41 `SwicthYtrolled`. Of those, 183 are opponent rows and two are player rows. They span 107368.421–125052.632 ms. Counts are chart heads/rows, not engine-expanded sustain ticks.

Source:

- `SRC/mesmerized/Mesmerized/custom_notetypes/GoFasttrolled.lua:5-43`, hash `36bc91ea08fd84fc3d1824f1c390218368e4a8d569b019906ca2b7764b78bc02`: adds ±4160 Y offset, brings heads back near their hit time, and treats sustains separately.
- `SRC/mesmerized/Mesmerized/custom_notetypes/SwicthYtrolled.lua:5-46`, hash `ad58fe18c5af9ebb31983525515dec68189031a341f0db40face2bd03dd8f068`: adds ±360 Y offset and a -360 angle, then interpolates them back with different head/sustain thresholds.
- Source chart `Mesmerized/data/Mesmerized/mesmerized-mesmerized.json`, hash `c7119ae2f60f9364c33879cd24934e4784c526d770f6ac3c14b1ffee4782b998`.

Adapter/runtime: `converters/codename_to_afn.py:2271-2275` preserves the fourth field as a string. `stage_scenes.py:36-63` has no rules for either type; the manifest exports `gameplay: {}`. `runtime/fnfmodtest_loader.luau:4412-4503` provides sprite/custard/health callbacks without either motion implementation. The native recovered client recognizes `No Animation` and `Alt Animation` at `Client.lua:5422-5423`, then calls registered scripts at 5448; preserving these two custom strings does not install their original callbacks.

Loss: the late-song false approaches/spins do not follow the source. Histogram equality in the fidelity audit proves label retention only. `tests/test_codename_import.py:655-663` verifies arbitrary string/lane preservation, not these movement semantics. The Mesmerized natural-end event observations in HANDOFF concern local events/sounds/idle, not this note motion.

Method and proof: introduce explicit reviewed note-motion metadata and a bounded native-note offset adapter, or mark these 185 rows unsupported in the generated report. Test head/sustain, both sides and scroll directions, and samples just outside/inside each approach threshold. The source contains a suspicious multiplication by the `math.cos` function in sustain paths (GoFast line 43, Swicth line 46); preserve that as a source uncertainty rather than claiming a faithful executable reconstruction. Live proof must capture these notes during 107–125 s, including misses, seek/replay and Stop cleanup, with the loader/chart hashes recorded.

### PACK-02: Game Guardians omits its unconditional health-drain callback

Severity: **High**. `game-guardians/normal`, 1108 total chart rows. The export has `gameplay: {}`.

Source: `SRC/FNF x Gameoverse/bin/mods/GameOverse/data/game-guardians/health drain.lua:1-5`, hash `5a2f0d77f08a6f4a736203cb810510a44c98ca04eb727bfbe3c385c81a4168c7`, subtracts 0.01 for every opponent callback while health is above 0.2. The separate `script.lua:1-42`, hash `9734c8476405eeb4d7d75055e84576f278870a4a1fcba652de4bf4ab32d9e568`, changes its own callback at steps 2/328/392/584, gated on `difficulty == 2`. Do not apply that hard-only schedule automatically to the exported Normal difficulty.

Adapter/runtime: `converters/stage_scenes.py:36-63` has no matching Gameoverse drain hash. `runtime/fnfmodtest_loader.luau:4423-4427,4492-4500` installs/replaces native drain only when an exported rule exists. Source chart hash: `48a12b9be8c57aaa2b9f16eb2405afe783100825d7764775bbbbd54b2a4328d4`.

Loss: the imported Normal chart lacks the source's unconditional pressure. An engine-default drain setting, if enabled separately, would not prove 0.01/0.2 equivalence. Existing generic drain fixtures (`tests/test_loader_runtime.py:203-244`) never derive a rule from this supplied callback and cannot catch the missing export.

Method and proof: add a source-hash-gated Normal rule with source threshold semantics, after checking how this release assigns difficulty numbers and invokes callbacks across scripts. Fixture: recognized/unrecognized source, Normal versus hard-only schedule, health immediately above/below 0.2, sustain callback frequency, replay and native-setting restoration. Live proof: recorded opponent hits with health before/after and a follow-up song showing restoration. The hard-only callback's real applicability remains unknown without an original-engine observation or matching engine source evidence.

### PACK-03: Game Guardians maps an all-screen source blackout to an underlay

Severity: **Medium**. Two scripted transitions in `game-guardians/normal`: opening 0–9000 ms and ending at 199542.857 ms with a 100 ms fade.

Source: `SRC/FNF x Gameoverse/bin/mods/GameOverse/data/game-guardians/effects.lua:1-5,14-22`, hash `354e862275ceb765216e2b6667ee919eb862b97b7f8d931d641214622c823d56`, creates an opaque black `n` on camera `other`, reveals it over nine seconds with `sineInOut`, then blackens the same camera at step 2256.

Adapter/runtime: `converters/codename_to_afn.py:2090-2092` emits `Afternight Fade Underlay` for both. Native `evidence/decompiled/Events.lua:469-474` explicitly selects Underlay versus Overlay; 495-497 uses its default tween easing. `tests/test_codename_import.py:758-765` asserts the underlay event, thereby locking in the adapter's target rather than proving source camera equivalence.

Loss: source camOther blackout includes the game/HUD stack; the selected underlay does not establish blackout of notes/HUD. The nine-second easing is also approximate. This is distinct from the completed Friedrice equal-time ordering correction.

Method and proof: map the reviewed source layer to the appropriate full-screen fade and retain source easing if supported, without changing receptor alpha. Fixture: source target selection and at/before/after both fade intervals; prove HUD/notes are occluded by the overlay rather than disabled. Live proof: opening and final blackout with overlay transparency, note/HUD visibility, interrupted fade, replay and teardown. No new full-song observation was performed here.

### PACK-04: Scream's loading screen changes countdown overlap into an opaque pre-roll

Severity: **Medium**. `scream/hard`, one opening scene.

Source: `SRC/Vs bweswees/data/Scream/Loading Screen.lua:7-30,35-37`, hash `f646fc893160192cdf3008b16ae50d1beb0735a42adf28b4426be65461a6af72`: block countdown; after 3.0 s start a 0.5 s `backIn` alpha fade and call `startCountdown()` immediately; remove the image when that tween completes.

Adapter/runtime: `converters/psych_shortpacks.py:94-95` exports a flat `[0,3500]` image with `preRoll: true` and no fade metadata. `runtime/fnfmodtest_loader.luau:2994-2995` shifts that cue into the negative pre-roll interval. `build/rehearsal-packs/BwesweesImport/manifest.json`, `scream/hard.scene.cues[0]`, confirms those exact fields.

Loss: the original last 0.5 s overlaps the countdown and becomes transparent; the export is an opaque hold until pre-roll ends. Treat any countdown-start shift as dependent on the loader's actual countdown scheduling, not as a measured half-second runtime error.

Method and proof: model the source hold, fade and countdown-release as separate boundaries (3.0 and 3.5 s), rather than inferring them from image duration. Fixture the overlap and cancellation. Live proof: timestamped countdown beats, image alpha and song zero, plus Stop during the hold/fade and replay. Do not call this a countdown skip: unlike Miku, Game Guardians, Pibby and Chickensandwich, this source releases a normal countdown.

### PACK-05: Pibby's `alt2` note callback and its extra glitch reaction are absent

Severity: **Medium**. `blueballed`: Normal 92, Easy 85, Hard 99 opponent `alt2` chart rows, 276 across the three exports, all in 102658.960–234710.983 ms.

Source:

- `SRC/Pibby Rescript (PC)/mods/Pibby Rescript/custom_notetypes/alt2.lua:1-4`, hash `407d8e3ee58e4ca18d0bc3ea149af9a9a144f514b3d143f5eb5dbd7b90264b3b`: plays the direction's `-alt2` dad animation.
- `.../data/blueballed/shader.lua:148-170`, hash `199bbfa103d1c9d9cab5a616c328cd78ca5280d403b80750f2c4df24c2606aa1`: `Alt Animation` or `alt2` opponent hit adds a short randomized glitch while shaders are enabled, with additional source-character conditions.

Adapter/runtime: `converters/codename_to_afn.py:2271-2275` preserves the strings; `evidence/decompiled/Client.lua:5423` recognizes only `Alt Animation` for its built-in alternate flag. `runtime/fnfmodtest_loader.luau:4492-4501` has no `alt2` or hit-glitch adapter. No extra note callback is installed by hashing the source inventory.

Loss: the second alternate animation identity and conditional hit response disappear. Full source rigs/shaders are already declared omitted, so exact art is an intentional limitation; failure to classify these particular used custom-note semantics is the actionable reporting gap. Native `Alt Animation` support should not be extended as a claim to `alt2`. The lane-normalization test at `tests/test_codename_import.py:655-663` preserves an `alt2` string without exercising an animation callback.

Method and proof: emit per-note-type capability records; implement only an approved 3D alternate animation/effect when available, otherwise explicitly report the missing behavior and 276 rows. Fixture successful opponent hits, sustain policy, character changes, shader/reduced-motion settings and timer cancellation. Live proof: sample both an `Alt Animation` and `alt2` note before/after relevant character switches, and record actual avatar track selection/effect cleanup.

### PACK-06: Source hit-dependent camera movement is precompiled from all charted heads

Severity: **Medium**. Otherfloor's six imported difficulties and `scream/hard` (seven difficulties). Exported camera-cue totals respectively: Bubble 228, Chickensandwich 336, Kiwi 219, N3ru 386, Pepe 199, Romitoaethos 1353, Scream 587. These are total cue counts, not counts of proven incorrect cues.

Source: `SRC/otherfloor/bin/mods/otropiso april fools/scripts/movecam.lua:38-57,61-79,84-99`, hash `e242a8416c1d073c5ad7356cfb67ccdc7622c207330e857362a7ed2b3e4810a0`, moves/locks the camera on successful player/opponent callbacks and resets after one second. `SRC/Vs bweswees/data/Scream/cameraMovement.lua:25-50`, hash `722f8bedd508f5ea4f84846ea2e6367048ea7fe32d44c6797399c1ff0057b9c7`, similarly depends on actual directional callbacks.

Adapter: `converters/psych_shortpacks.py:18-57` traverses every `sectionNotes` row, selects the focused side, and exports a deterministic timestamped camera track. It correctly includes a source-specific approximation already; this is not an entirely missing camera port.

Loss: a missed player note still moves the camera as if hit. Otherfloor's one-second timer also becomes chart-derived. Its additional global `CamMove.lua:5-26` (hash `31c864ad6fc6f3e0b9ae62ed92ba93806a82d1045aba6fbfac3705090c128017`) writes `camFollowPos` based on current singing animation and is not equivalent to precompiling note timestamps. Multiple source camera scripts make their exact combined output an unresolved ordering question.

Method and proof: either label this explicitly as chart-driven approximation or move the reviewed directional behavior to runtime hit callbacks. Fixtures must compare hit versus miss on the same focused player note, simultaneous heads, sustain callbacks, turn changes and timer reset. Original-engine capture is needed before reproducing multiple competing global scripts. Live imported proof should record position after a hit and miss, then replay and Stop restoration. Static cue-count assertions cannot establish this distinction.

### PACK-07: Miku's double-note ghost callback is inventoried but never adapted

Severity: **Medium**. `stalker-a-idol-miku-mix/hard`. Source chart has 141 same-side timestamp groups with two heads: 49 opponent and 92 player extra heads when grouped by section ownership. The source also forwards GF Sing/gfSection paths, so 141 is a chart opportunity count, not a measured number of ghost instances.

Source: `SRC/Miku x Slenderfan/scripts/doublenoteghost.lua:9-43,46-59,62-71`, hash `dbaa34a0207e29aab0fa369bf0982070c72fba60f20127616df47c73d665339b`: repeated non-sustain strum time creates a tinted afterimage of the previously recorded character frame and fades it for 0.4 s. Chart source hash `41a59e0027d74ecf0d36123b558b3a01d61f223788bcfab131599df0c40c8ece`.

Adapter/runtime: the built `pfnEvents` contains only nine Change Character cues; `converters/stage_scenes.py:36-63` exports no Miku callback rule. `runtime/fnfmodtest_loader.luau:4450-4501` has no same-time-hit ghost behavior. The existing source-reviewed Yen trail route (`codename_to_afn.py:991-998`) is a different, explicitly gated system.

Loss: the chord accent is gone and has no dedicated warning/capability row. Keeping `scripts-not-executed` is accurate but does not quantify this used callback loss.

Method and proof: retain the original sprite omission policy; if desired, adapt the chord accent to a temporary 3D avatar afterimage with a reviewed source gate. Fixture same-side chords, two distinct times, sustain heads, missed player heads, GF routing and repeated Stop/replay. Prove no accumulated clones/tweens and show a representative chord live. Otherwise report this callback as unported with the opportunity count, rather than enabling the unrelated trail for the whole song.

### PACK-08: Miku's transparent source icon is still reported as missing/unsupported at runtime

Severity: **Medium** for evidence/diagnostics; the original character identity changes remain unported by policy. Nine Change Character cues: six player/opponent cues and three GF cues, at 48000, 71272.727 and 82909.091 ms.

Source: all six files `SRC/Miku x Slenderfan/characters/{jeff,miku-1,miku-2,no,slender-1,slender-2}.json` declare `healthicon: "no"`; source `images/icons/no.png` is the transparent 68-byte image with hash `c740138699c3ed8df4012bbff838cb8e5ea6c6a0fb5b03944a76ab781687c3ed`. This is supplied invisible icon art, not four missing visible Miku/Slender icons.

Adapter/runtime: `converters/codename_to_afn.py:2549-2552` deliberately drops the invisible frame; 2723-2733 keeps declared mapping without `iconPath`; 2735-2739 marks the event unsupported with the transparent-icon reason. `runtime/fnfmodtest_loader.luau:5564-5619` skips the three GF swaps, then treats the six non-GF swaps with no content as unsupported. It has no explicit intentional-invisible-icon route to clear a pre-existing native icon.

Data mismatch: `TODO.md:41` still groups `miku-1`, `miku-2`, `slender-1`, `slender-2` with genuinely missing swaps; `TODO.md:43` and `HANDOFF.md:110` explain the newer transparent source evidence. Thus the older "11 missing icon swaps" wording must not be carried into a current loss total. The other packs' `dadq`/`raffismallfrenemyplayer` missing-art cases are outside this worker's pack scope. The separate global 11 GF skips are not 11 missing visible icons.

Tests: `tests/test_psych_icon_swaps.py:89-112` verifies declaration retention without `iconPath`, using a fixture with no icon file. It does not test a supplied fully transparent image or hiding a previously visible native icon.

Method and proof: encode an explicit invisible-source icon state and report icon visibility separately from character/rig replacement. Fixture transparent supplied image, absent image, visible supplied image, visible-to-invisible transition, GF skip and cleanup. Live proof: inspect the initial icons and each of the six eligible cues, confirming intentional hiding/restoration. Do not invent visible Miku icons to resolve this report discrepancy.

### PACK-09: Romitoaethos drain threshold is implemented as a hard clamp

Severity: **Low** numerical source fidelity. `romitoaethos/old`, exported `drain: [[0,0.016,0.15]]`.

Source: `SRC/otherfloor/bin/mods/otropiso april fools/data/romitoaethos/healthdrain.lua:1-4`, hash `395bab4405c14971d1912907ec030d9a9287d0d9d36c818130d12faf91920797`, tests health > 0.15 and then subtracts 0.016. At 0.151 the source requests 0.135; it does not clamp that subtraction back to 0.15.

Adapter/runtime: `converters/stage_scenes.py:52-53` records the threshold as the third field; `runtime/fnfmodtest_loader.luau:4498-4499` uses both the threshold check and `math.max(threshold, health-amount)`. This changes the boundary, although most hits far above the threshold agree. Runtime also gates drain on `note.playAnim ~= false`, which the source callback does not request; this chart has no observed custom note types, so that gate is a broader limitation rather than an established affected row here.

Test gap: `tests/test_loader_runtime.py:242-244` labels a 1.23 -> 1.03 subtraction as respecting the floor, but never crosses it. That assertion proves the amount, not the threshold boundary.

Method and proof: distinguish stop-draining threshold from minimum resulting health, or explicitly document the safety clamp as a deliberate adaptation. Fixtures: health 0.149, 0.15, 0.151 and 0.166, plus sustain invocation and replay. Live proof: one opponent callback just above threshold and teardown restoration. No claim is made here about how the original engine may clamp health globally.

## Correctly disclosed limitations, negative results and unknowns

- **Kora:** all four source difficulties are Hard. All 7688 source/export note rows are default type; Da Pulse Fox's declared `mi pene` definition is unused, and its existing `unused-note-types` warning is appropriate. The 35 inventoried scripts include base-game song/stage/dialogue helpers; inventory presence alone must not turn them into active custom Kora song behavior. No new Kora-specific active custom-note loss was demonstrated. Countdown art/sounds were already checked in prior live records. Equal-time fade candidates remain the separately documented TODO, not a new observed failure.
- **Mesmerized case mismatch:** five chart events are exactly `CInematics (with HUD)`. The supplied file `Mesmerized/custom_events/CInematics (with HUD).lua:23-25`, hash `4a8ee2b7a1354ec776685b2d20a140961cc077d4761864ecde3892791bce8dbb`, responds to the different literal `Cinematics (With HUD)`. Ignoring the five differently cased events at `codename_to_afn.py:989-990` preserves the supplied handler's behavior; do not count all five as working source bars lost by the importer. The four correctly cased cues remain partial ports. `charDance.lua:8-82` contains commented-out hit callbacks; the inventory's literal callback markers do not establish that those bodies execute.
- **Source versus scene boundaries:** Pibby's 14 exported stage changes per difficulty correspond to source steps 416,672,800,1184,1568,1696,1952,2208,2464,2528,2600,2656,2722,2724 (`stage_scenes.py:354-358`). The matching source is `data/blueballed/events.lua`, hash `733cc927454892e05fb953e3abd2b460218336dcdaa97d3d87de773b854bc551`. This is 42 change records across three difficulties, not proof of every callback within each room. Game Guardians' beat 532 maps to step 2128 and the exported 188571.429 ms change (`stage_scenes.py:359-360`); companion sprite animations at steps 2128/2132 (`personajes.lua:14-23`, hash `1996d43dc828678b8bddc97bcb8954aa29af1feac5d5d632b25a700ff8e81dde`) remain outside simple room selection. Global map fidelity is owned elsewhere.
- **Chickensandwich:** source `cutscene.lua:7-10`, hash `df6bb33345a2791422f5530ba9e22b71578b5e160be7458232f6341fcf953a79`, starts Galo at step 1. Export begins at 84.27 ms and lasts 28208 ms (`psych_shortpacks.py:71,92-93`), preserving the song-step placement rather than calling it an intro before zero. Source pause/resume callbacks are separate; no pause/resume parity was established here.
- **Pibby intro:** the existing 3200 ms Retry pre-roll is verified media behavior from prior work. It does not validate `Intro.lua:54-119`'s separate death/timer/character movement, countdown-release and note/HUD reveal sequence. Source hash `181051ed487492456fa7ef08816c04ad73815f6e62c579bc5abd4624c9f58d24`. Original character art/shaders are intentionally omitted; whether the converted clip sufficiently substitutes the full source sequence needs an original-engine timing observation. Do not close that callback question merely because the clip loaded.
- **Miku foto:** source `custom_events/foto.lua:3-7,11-20`, hash `6272778568e20300bfbae1f9de59ceacc27fa1986a9d7d9ac7b397538513cabc`, places at (300,150), holds ten seconds for the supplied cue, then fades out for 0.1 s. `_media_cues` at `codename_to_afn.py:2160-2161` ends the exported cue after exactly ten seconds. The extra fade tail is not represented there. Full image framing/media review belongs to the media worker; record this 100 ms callback-tail approximation with that review. Miku playVideo is song-time, not a reason to skip a second countdown at its event.

## Evidence and coverage-report limits

The stored `docs/fidelity-audit.json` explicitly identifies archived loader **1.5.10**, hash `cf98edfa117a6018f4eaa4b6f66115d11e0143233a3fe3d91db9b1e1c053c570`; the current loader and archived 1.6.0 both hash to `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0`. This is a disclosed evidence-version boundary (`TODO.md:3-5`), not a newly found corrupt artifact. Do not present the prior audit's static code-reference flags as evidence for the new scenery adapter.

`tools/fidelity_audit.py:90-119` resolves by suffix across all configured source roots, preferring a matching hash; `198-218` reports hash equality and literal callback names. It does not serialize the chosen absolute path or source-pack identity. My independent 608-file check was confined to each external pack and found no mismatches, so cross-pack resolver ambiguity did not establish an actual current mismatch. A stronger future provenance fixture should include two packs with the same relative path, record the resolved pack/path, and keep exact bytes, source applicability and semantic port status separate.

`tools/fidelity_audit.py:319-349,409-416` can report matching chart hashes and note histograms plus loader key references without reviewing the note-type behavior or deriving omitted gameplay rules. `391,456-459` only summarizes event-route gaps. Consequently PACK-01/02/05/07 can coexist with all source/build hash checks passing. That is a coverage limitation, not evidence that the generator promised full fidelity. Add a source-callback/custom-note capability matrix with active/inactive/unknown applicability, supported/partial/unported semantics, fixtures and named live evidence. Preserve its existing warning that converter labels are not live proof.

## Audit file identities

| File | SHA-256 read during this audit |
| --- | --- |
| `converters/codename_to_afn.py` | `d1d9b181bd4a5f2dba6397f9378cd544fc5a703ff014dcac118a8c5c1e9b9ce8` |
| `converters/stage_scenes.py` | `40016647e314de7be43cbfba61b19fdf71137bbbc21fbf68e8c65c1ad3271878` |
| `converters/psych_shortpacks.py` | `1742a8c8681ef51f31f6f3e6d4022e71d46592a6eea5936d52a8c08e32e026f6` |
| `runtime/fnfmodtest_loader.luau` | `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` |
| `evidence/decompiled/Client.lua` | `66cd47dd0ec8eb20e3df9a507820995af1aceeed1bd995ac7d749516e9baa1ff` |
| `evidence/decompiled/Events.lua` | `a961b3881bdc34c75722ff6fae743629bc4cbbdb25bc6ad982e4000f21d49f4b` |
| `tools/fidelity_audit.py` | `779799b9cf632dcc8deb19dc3e381cbee856519b7afb453e2be54cdd74436021` |
| `docs/fidelity-audit.json` | `dd0f9aa6b17e122d75a5df104646ceb357b283c8cb49f72e4270bb17e58566b8` |
| `tests/test_codename_import.py` | `8ee3b9c97a9263bbb5becf2ff6b6e66498497a5701ac0b8984cd7057f5e35423` |
| `tests/test_loader_runtime.py` | `8b88a94b25c290cc4b2e5974f0c162c718c48a5f823102d8e3eecf9a9f25889a` |
| `tests/test_psych_icon_swaps.py` | `c9b31ef3af58cdb57977ec0fe4e9fd3ac8a250b33fa69afd23423c500e5fd766` |

No fixes are claimed. Proposed fixtures and live proofs remain future work. Missing original-engine observations, multi-script ordering, custom sustain behavior and full-song comparison are explicit unknowns.
