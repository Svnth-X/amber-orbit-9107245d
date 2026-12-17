# Alpha and native event parity, worker 2

The offline fixes cover Psych Bop timing, Codename reverse flashes, YERMAN-13 icons and Yuh's player-only opacity. The loader now prepares and clears the Yuh effect. Full source `camHUD` opacity remains open. The [temporary Frost run](../PARITY_WAVE2.md#frost-playback) recorded two events and zero receptor samples. Only the rehearsal measured the reveal. The sections below retain the investigation history.

## Implemented corrections

`converters/codename_to_afn.py`, `_psych_beat_property`: pass the source beat interval directly to `Codename Camera Bop`. Retained `Events.lua:778` multiplies that value by four to produce steps; retained `Client.lua:7337` tests the step modulo and `Client.lua:7281` applies the configured pulse multiplier. Four source beats now produce pulses at steps 16, 32 and 48. Disable/re-enable, strength changes, sentinel intervals and invalid-value rejection retain their prior behavior.

`converters/codename_to_afn.py`, `_compile_events`: Codename `Camera Flash` preserves the existing non-Psych route and validated camera/color/duration parameters. It selects `Afternight Flash Reverse` for source camHUD and `Afternight Flash Underlay Reverse` for source camGame when reverse is truthy, following retained `Events.lua:847`. Ordinary flashes keep their existing aliases. Synthetic black underlay fades and their synthetic resets are removed. Native flash replacement and the CameraFlash preference remain native responsibilities; the patch does not change native same-time event sorting.

`Events.lua:354` establishes initial transparency 1 and final transparency 0 for reverse aliases, with color intact and duration divided by playback rate. `Events.lua:392` defines the exact aliases. Native cleanup schedules frame destruction at duration plus one wall-clock second, which remains a native adaptation boundary. Tests assert the native goals and replacement behavior; they do not prove Roblox interpolation curves or a rendered midpoint.

## Evidence used

Retained native evidence hashes:

- `evidence/decompiled/Events.lua`: `a961b3881bdc34c75722ff6fae743629bc4cbbdb25bc6ad982e4000f21d49f4b`.
- `evidence/decompiled/Client.lua`: `66cd47dd0ec8eb20e3df9a507820995af1aceeed1bd995ac7d749516e9baa1ff`.

Original root: `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`. Original scripts are read as inert text only. Tests verify the original chart/script SHA-256 before using its data:

- Deadair70L `yen/assets/shared/data/deadair70L/deadair70l-buck.json`, `4c96dca5a987711e33135b6fa026e75e392878046ba76b001fb964f2c42c3d0a`: its creation-time chart cue enables camZooming with the default four-beat interval.
- 12am `yerman/mods/data/12am/12am.json`, `afb01488c574644b38f080231ab8f4240f2766205548987db3e5113da9f9bba5`: actual false/true/true camZooming chart sequence.
- Kora `Vs Kora/assets/songs/Da Pulse Fox/charts/Hard.json`, `5823e51064bf8e861f122b2c8961ee6c939304868c4926aa7d29457315fa69c8`; `Not triple times/charts/hard.json`, `3c8a302635579e777a0485c0578231165f8aeb968535afabdf96b17f1baf6bcd`; `sum dubstep with beep/charts/Hard.json`, `3af2cf697bb5639ac9a568539037bea146ae8cb47973843ef3ba9c87fe1b2b77`. All 88 actual reverse cues are converted and run through the extracted native flash handler and alias resolution. The fixture uses a fixed 120 BPM to isolate conversion units, rather than claiming full source tempo-map validation.
- `yerman/mods/custom_events/HUD bye bye.lua`, `ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b`: source camHUD alpha, quadIn, numeric alpha and duration.
- `yerman/mods/stages/fuegobg.lua`, `c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f`: initial player-only alpha zero and two-current-beat player-only sineOut reveal.

## Initial alpha blocker, historical assessment before wave-two captures

The retained public getters establish useful access: `Client.lua:1600` returns receptors, `:1612` resolves the player bank independently of L/R, and `:1597` returns active notes. Those accessors alone do not establish safe camera-wide alpha composition.

`Events.lua:439` writes receptor alpha absolutely and `:450` writes side alpha absolutely. Running the actual extracted Strums Alpha handler over hidden/dim/ordinary receptors demonstrates that a 0.3-to-1 restore overwrites all independent base values. Native middle-scroll deliberately sets opponent receptor alpha to 0.25 (`Client.lua:9085`, `:9100`), so using either setter for a camera multiplier would erase real native state.

`Client.lua:7754` applies `note.alpha = strum.alpha * note.multAlpha` only when `shareAlpha` is true. The executed extracted fragment demonstrates that a note with `shareAlpha=false` stays visible even when its receptor is zero. The retained directory has no Note, Strum, Strumline or HUDClass implementation. In particular, `Client.lua:733` initializes HUDClass, but its HideHUD/ShowHUD bodies, property ownership, transparency composition and tween cancellation are absent. `Events.lua:433` exposes a HUD alpha call through HideHUD, not a proven multiplicative camera-alpha channel.

Before adding an owned local alpha track, the parent needs retained read-only captures of the current native HUDClass/active HUD implementation, Note, Strum and Strumline, plus the relevant varTweener cancellation/completion contract. Establish which notes can bypass shareAlpha, how render order handles an independent post-composition multiplier, how lane recalculation changes base alpha during an active fade, and how new notes/receptors inherit the channel. Do not infer these contracts from API names or existence.

Then implement one run-owned source camHUD multiplier with quadIn easing for every HUD bye bye value, preserving separate HUD/base/player/opponent/note multipliers. Verify Verbalase at 64.0 s target 0.3 and 66.8 s target 1, including 67.2 s completion. Yuh needs a separate player-only initial multiplier and sineOut reveal at 8333.333 ms over two current beats, leaving HUD/opponent channels unchanged. A native absolute Game Alpha/Game Fade substitute cannot provide these guarantees. This worker leaves the existing partial Yerman routes unchanged under the assignment's bounded-evidence fallback; their known target/easing defects remain open.

Any future helper must cancel only its owned update/completion work, preserve later native writes, and restore only its own channel on Stop/replay/startup failure. No cleanup helper was introduced here, so no parent doTeardown insertion is requested by this patch.

## Validation and integration notes

Focused command: `python -B -m unittest discover -s tests -p test_alpha_event_parity.py -v`. Seven tests pass. They execute extracted native handlers and Client pulse/alpha fragments with controlled dependencies; imported original scripts are never executed. Flash coverage includes both cameras, both colors and both directions, playback rates 0.5/1/2, same-layer replacement and the native CameraFlash preference. Alpha coverage characterizes the unsafe absolute setter and conditional inheritance, rather than claiming alpha parity is repaired. Original-dependent tests explicitly skip when the external original tree is unavailable.

At the worker checkpoint, the parent still needed to update the array-only Bop expectation in `tests/test_event_runtime_ports.py:90`. The parent has since updated it to expect `[111111,1]`, `[111111,0]`, `[111111,0]`, `[4,0]`, `[4,2]`, `[4,0]` at the existing timestamps. The Codename Camera Modulo expectations in `tests/test_codename_import.py` remain unchanged.

The worker did not run the full suite or live playback. The parent later integrated the change into the rebuilt 14-pack candidate and the **260-test** suite. Bullshit visibility, Friedrice ordering, Aire-only sprites, Yuh zoomIn completion, media, health and stage/lifecycle/version regions were outside this worker's code assignment.

Scoped delivery checks: source reference and native behavior evidence retained; no new visual assets, APIs or easing registries; comments/copy remain direct; unrelated UI layout and controls untouched. Live rendering and the unresolved alpha behavior remain explicitly unverified.

## Follow-up: YERMAN-13 icon metadata

Worker 2's next bounded assignment fixes the four source icon-resolution gaps. At this stage alpha remained blocked pending native bodies; the later capture and final assessment below supersede that limitation. Only icon helpers, icon staging/resolution call sites and character-icon map construction in `converters/codename_to_afn.py`, the new `tests/test_icon_metadata_parity.py` and this report were edited in this follow-up.

The original `mods/characters/verb.json:195` has one root `healthicon: "cryp"`; nested animation objects duplicate `indices` at lines 20/41, 49/70, 78/99, 107/128 and 136/157. Global `_read_json` and `_unique_keys` remain strict. `_psych_healthicon` first attempts the strict reader. Only the exact SHA-256 `64110dd5551a7bb1b657c5fc28d0b20f7a71f1810f545906401e6aed98aeb639` permits a second parse that preserves object pairs and extracts the single reviewed root scalar `cryp`. This does not construct a usable character definition or import its animations. Changed bytes, other malformed definitions and duplicate root fields receive no exception. Source containment and stable-byte checks precede recovery.

The recovery emits `recovered-character-healthicon` with source path, SHA-256 and the original strict-parser error. Unreviewed malformed character metadata emits `invalid-character-healthicon`. Resolvable metadata whose image is absent emits `missing-character-icon` in the difficulty report. Recovery warnings appear in both the affected difficulty and pack report; identical repeated lookup warnings are deduplicated within each warning list.

`_stage_psych_icons` retains the existing icon processing and takes explicitly requested shared names. Yerman requests only `face` from its supplied `assets/shared/images/icons` directory, in addition to its mod icons. Mod entries take precedence by normalized key, case-insensitively. Existing explicit shared-icon lists for other single releases remain supported; other collections acquire no new shared fallback. The output is the normal 150-by-150 neutral-frame crop of the real source art, using the existing icon renderer. No substitute art is generated.

The existing song/difficulty resolution and `characterIcons` map now use the same healthicon recovery. Verbalase resolves `verb -> cryp -> Assets/Icons/cryp.png`. Aura/Neeb/Yuno resolve `oliv/junoo/yuno -> face -> Assets/Icons/face.png` when no mod `face` exists. A supplied mod `ICON-Face.png` wins over the shared fallback. Missing source art remains unresolved with diagnostics.

Verified original files under the Yerman root cited above:

| Original | SHA-256 |
| --- | --- |
| `mods/characters/verb.json` | `64110dd5551a7bb1b657c5fc28d0b20f7a71f1810f545906401e6aed98aeb639` |
| `mods/characters/oliv.json` | `cea5080033329039cdfe06e0ee4135cac7096d8691c3a703d1c87d163858ad8e` |
| `mods/characters/junoo.json` | `ed8ae0088225197c3f8b271ee3aaf5a08d6d7cb659887d5696ffdad7ca333a45` |
| `mods/characters/yuno.json` | `1fad3e3d85c1732caa30423316a919d8148b179cb908bd8661a88251a8609cb8` |
| `mods/images/icons/icon-cryp.png` | `5a8cbd2c76eeaa3f4b6381552033223ac39394a188203aacd541dc225880509c` |
| `assets/shared/images/icons/icon-face.png` | `e9ac8814eb17d4a03e6d2fa72a7d77550a8a99ed894cac9a70a8a4438a3689f7` |

The new fixture also verifies the four original source chart hashes before reading their opponent identities. For the temporary import it constructs minimal charts around those original identities and uses explicit dummy audio bytes; it tests metadata and icon staging, not source note parity or audio playback. Original character/icon bytes are copied unchanged to a temporary source tree. The real converter writes only a temporary output. Tests assert song and difficulty icon paths/dimensions, nontransparent decoded pixels, byte equality with the existing source-art renderer, exact source provenance hashes, Verb's manifest character mapping, strict-parser rejection after recovery, changed-hash rejection, mod precedence and missing/unrequested fallback behavior.

Focused verification: `python -B -m unittest discover -s tests -p test_icon_metadata_parity.py -v`, seven tests passed. External-original-dependent tests skip explicitly if that source tree is unavailable. No existing tests, central documents, build outputs, avatars, runtime code, live tools, deployments or git operations were changed. Full-suite integration and fresh selector/play icon observations remain with the parent; regeneration must occur before these corrected paths reach installed packs.

## Follow-up: captured native offsets and Yuh player alpha

The second-wave capture resolves the sprite blocker. Its index is `evidence/parity-wave2/pfn-v1028-20261217/capture-index-b3be590622b5c53ca4128db8e915b30320737d325cc73ebfb6bdef125726667a.json`; place version 1028. The new fixtures hash-check and execute the actual full Sprite offset implementation (`sprite-4d81faeefb1226322285574cb32af0938e1ee62be50198933f23c76f17dbde84.lua:725-928`) and ScriptPack map/add/remove bodies (`ScriptPack-4d3683aca513e07385a0859f950840baf11adf9db3a5a71d1fe8deb30836420c.lua:78-179`). They also run the raw-alpha inheritance fragment from captured `client-c60756c6d557221574f689ab5659b0ee95181cd2bb40def3c09ed92566e1665a.lua:7754`. These are controlled offline executions, not native gameplay observations.

Yuh's reviewed fadeHUD block now emits local `PFN Player Alpha` cues: alpha zero at 0 ms and alpha one at 8333.333 ms over 0.88889 song seconds, sineOut, carrying the exact fuegobg hash. The source Game Fade surrogate is removed only for this source-gated route. The compiler moves this explicitly named adapter effect into pfnEvents rather than sending an unknown native event. The existing zoomIn completion and video/media blocks are untouched.

Runtime helpers `prepareSourcePlayerAlpha`, `syncSourcePlayerAlpha`, `sourcePlayerAlphaValue` and `restoreSourcePlayerAlpha` own a unique named multiplicative Sprite alpha offset. They never assign raw alpha/multAlpha, invoke HideHUD/ShowHUD or change native tween state. A factor is attached separately to every current receptor and active note, so shareAlpha=false notes also receive it. The factor checks each sprite's strumLine against native `globals.currentStrumline` (Client:3470-3472), leaving the opposite bank unchanged regardless of L/R. Native `onUpdate` runs after note spawning and before note inheritance; Sprite renders later at Last+1000. Newly spawned heads/bodies/endcaps receive the factor before rendering. Values use song milliseconds with analytical sineOut interpolation, including supersession from evaluated current alpha; no native completion/cancellation assumption is required.

Cleanup disables the channel, removes only its own ScriptPack table, and removes offsets only if their current value is the exact owned function. Independent native offsets, raw hidden/dim values and later replacements remain intact. Partial setup failure uses this cleanup path. Dispatch recognizes the new local event and reports setup errors. The adapter is deliberately inactive until preparation or dispatch and does not alter unrelated songs.

**Parent lifecycle integration, completed by the parent:** `prepareSourcePlayerAlpha(ctx)` runs after successful native load and before Start/pre-roll, with startup abort and stale-owner protection. `restoreSourcePlayerAlpha(ctx)` is a required retryable teardown step before native abort. The parent reports caller and cleanup-failure tests passing. This preparation is necessary to hide Yuh's player lanes before the first native frame; relying only on the 0 ms scheduler branch is insufficient. The helper is idempotent for absent state and repeated cleanup. Worker 2 did not edit those lifecycle regions or source versions/build outputs.

The initial full camHUD assessment at this stage lacked the active HUD skin and GUI topology. The HUD supplement below resolves that evidence gap. BaseHUD's root replacement, native widget transparency writers and world-space rating movement remain concrete composition constraints. The existing HUD bye bye conversion remains explicitly partial, including Verbalase's unresolved 66.8 s receptor restore. A notes-only repair would still fail the requested single consistent source target set.

An isolated CanvasGroup could provide true postcomposition for widget Instances, but current official documentation states it always clips descendants, flattens only under sibling ZIndexBehavior and can render blank on texture-memory exhaustion. Reparenting native HUD roots without their active skin/hierarchy contract risks direct-parent lookup, positioning, z-order and clipping changes. That route was investigated, not implemented. Documentation checked via Context7 `/roblox/creator-docs` and the full official CanvasGroup reference at `https://raw.githubusercontent.com/Roblox/creator-docs/main/content/en-us/reference/engine/classes/CanvasGroup.yaml`.

The original request for selected HUD skin bodies, idle parent identities and ancestor ZIndexBehavior is satisfied by the supplement below. No additional Note/Strum capture is required for the implemented player sprite channel. The remaining work is a composition design and its dynamic/rendered verification, rather than recapturing the now available active Default body.

Expanded focused suite: `python -B -m unittest discover -s tests -p test_alpha_event_parity.py -v`. Eleven tests cover original Yuh conversion through captured offset and pack code; opening/midpoint/completion; heads, sustains and shareAlpha=false; native dim factors; raw/per-note changes during the fade; song-clock rates 0.5/1/2; new notes; replay/backward sampling; Stop cleanup; later offset owners; invalid source gate and partial setup failure. Existing source-backed Bop/reverse-flash checks remain in that same focused file. No full suite or live verification is claimed.

## Final assessment after the HUD supplement

Read-only assessment, followed by this report-only update. The supplement index `hud-supplement-index-e6d35078fbb7ff9285a66a7f02134903a3568387746347c9596fe0d1b7f18d40.json` and all 14 referenced files match their recorded SHA-256 values and byte counts. The index and files are under `evidence/parity-wave2/pfn-v1028-20261217/`. Worker 2 read the extended native report, index, active Default source, relevant FunkyFriday source and selected rating-style transparency writers. No code, tests, source versions or build artifacts were edited for this final assessment, and no tests were rerun.

The active detached Default body matches stored RoFNF.Default, hash `9445e643efa92b82b45c01c85af069efb862c82a2b3707f583a0b9c7a767c11c`. Its complete 50-line body has Setup/SetHealth/SetHealthbarColor/SetAccuracy/SetTimeColor; there are no missing active Update/PostSetup/GetModchart bodies to capture. The supplement also retains FunkyFriday, rating factory/styles, IconV2 and AccuracyBops. The successful typed inspector covers 206 runtime and 104 template rows. Main uses sibling ZIndexBehavior; HUD/Game/Overlay/Underlay are distinct unclipped roots. No CanvasGroup exists in these gameplay branches. The 27 groups elsewhere under Main belong to unrelated interfaces.

The precise remaining limitation is **absence of an implemented and verified widget composition channel compatible with native root identity, geometry, ordering and dynamic membership**. The supplied source establishes independent transparency writers and root/container moves:

- Client HUD switching destroys/replaces the HUD root, refreshes globals, recreates icons, runs the skin setup/modchart and emits onHUDSwitch. A wrapper must preserve replacement-parent behavior and reacquire current identities.
- Client updates Game/HUD transforms independently; HUD's scale constraint and parent geometry feed native calculations. An introduced clipped or differently sized parent can change placement and visible bounds.
- RatingsContainer moves among Game, Overlay and a stage BillboardGui according to existing settings. RatingManager creates/replaces transient widgets, and the selected osu!mania/fallback styles animate their own transparency. Initial-baseline multiplication cannot preserve these ongoing writes.
- BaseHUD Children/ExtraInstances and shared.iconSprites are empty only in the observed idle state. Their playback membership, switch/replacement sequence and imported-run extras were not observed. Sprite semantics for icons are captured; populated dynamic icon topology is not.

These observations support retaining the blocker; they do not prove a safe solution is impossible. A concrete future bounded prototype could restrict itself to the captured Default skin, attach full-size owned composition containers for each confirmed screen-space branch, keep all native transparency values untouched, apply the same analytical quadIn source factor, and use native switch/creation events to follow replaced roots and new widgets. Receptors/notes/icons would use separately owned Sprite factors. It must explicitly handle existing ratings placement without forcing a preference, reject or correctly support world-space ratings and unsupported skins, and restore only owned reparenting. However, there is no demonstrated existing group to reuse, and introducing CanvasGroups requires proving clipping bounds, transforms, sibling ordering and output at the actual quality level through playback and HUD-switch cases. This is a prototype proposal, not a safe drop-in correction or a completed parity route. No such prototype was implemented while the parent candidate/build verification was closing.

Next verification, if this route is selected: observe dynamic Default HUD/ratings/icon membership in an imported run, switch HUD during a nonunit alpha interval, test both ratings layers and world-space placement, compare native versus grouped bounds/order/rotation/scale, and confirm source alpha does not overwrite independent hidden/dim/fading values. Verify repeated hide/interruption and Verbalase's 64.0 s target 0.3 through the 66.8 s restore and 67.2 s completion, then Stop/replay/failure restoration. Collect dynamic cases or constrain supported cases explicitly before calling this full camHUD parity. The remaining 81 dormant skin bodies need no blanket capture for a deliberately Default-scoped prototype.

The [Studio samples](../../evidence/parity-wave2/studio-playtest.json) show Yuh's player receptors at opacity 0, 0.7061 and 1 at 8, 8.777 and 9.5 seconds. Verbalase's rehearsal receptors recovered to 1 by 67.2 seconds. The live loader still needs the full `HUD bye bye` restore.
