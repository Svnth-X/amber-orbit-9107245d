# Worker 07: Frenemy and Simpgirl fidelity

Baseline: commit `ff46c7b1b6ee3674ee8372ef5c197ed8dc6c12c0`, converter 1.8.10, loader 1.6.0. Research date: 2026-12-17. Only this document is written. No imported Lua, Haxe, HScript, `.stahen` or binary was executed. No live client, Frost, Studio, configuration, source, test or git mutation was used.

## Evidence and scope

Path abbreviations:

- `F/`: `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/frenemy update possibly/`.
- `S/`: `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/simpgirl/SIMPGIRL STAHEN REDMIX V1/assets/`.
- `B/F/`: `build/rehearsal-packs/FrenemyImport/`.
- `B/S/`: `build/rehearsal-packs/SimpgirlImport/`.
- `R`: `runtime/fnfmodtest_loader.luau`.
- `C`: `converters/codename_to_afn.py`.
- `T`: `converters/stahen_effects.py`.
- `G`: `converters/stage_scenes.py`.

Line numbers refer to these inspected files. Chart JSON is cited by path and object/key because generated files contain long serialized lines. Full hashes below bind the adapters, runtime and manifests; each manifest records full source/chart hashes under `provenance.files` and `songs[].difficulties[]`. Short hashes in the chart inventory are explicitly SHA-256 prefixes, not complete digests.

| Evidence | SHA-256 |
| --- | --- |
| R, also the deployed 1.6.0 snapshot | `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` |
| C | `d1d9b181bd4a5f2dba6397f9378cd544fc5a703ff014dcac118a8c5c1e9b9ce8` |
| T | `879e91b2d8f9fce4a7c4b5ca40e6587dfc5c96a261ccfd05107e5d681c07f4ed` |
| G | `40016647e314de7be43cbfba61b19fdf71137bbbc21fbf68e8c65c1ad3271878` |
| B/F/manifest.json | `3f52b1592f6f0ad19d1d6a962ee2d78caa2e9290e7da0d5f21fee35e0aa42aed` |
| B/F/import-report.json | `a2848b7daf0d66f2455159cfcaefa5db365895bf5d13433438b9ac3d551b3aad` |
| B/S/manifest.json | `a348469ef49408095e2954b98e30867eb5d971a1c94b4b07824ddf0ad565e786` |
| B/S/import-report.json | `47bfdfda6203cda2f0d6ca0f8f3cd0dc9cc663ef31efb3100f886d0e93ad3ebc` |

Methods: read `HANDOFF.md` and `TODO.md`, inspect source callbacks as text, inspect converter routing and loader consumers, parse source/generated JSON without importing project modules, compare multisets of `(time,lane,sustain,type)`, section counts and `mustHitSection`, and recompute SHA-256. All 128 Frenemy and four Simpgirl inventoried script hashes match the supplied files. Inventory membership does not prove that the original engine loads every file; resource resolution is a separate question.

The 20 Frenemy difficulties preserve 12,843 source note rows; the five Simpgirl difficulties preserve 7,448. No section-count or `mustHitSection` mismatch was found. All 54 Frenemy and ten Simpgirl built audio entries match their manifest SHA-256. This verifies built audio integrity against recorded hashes, not acoustic playback or mixing parity. No rebuild, automated test suite or live check was run by this worker.

Severity: High means a substantial authored sequence or gameplay behavior differs; Medium means visible motion, presentation or targeting differs; Low means typography, optional decoration or reporting differs. A verified static omission is distinct from a verified live rendering failure.

## Source script hash anchors

| Alias | Original path | SHA-256 |
| --- | --- | --- |
| SHATAN | F/data/Shatan/shatanScript.lua; identical F/data/Shatanr/shatanScript.lua | `dcef85b6e992225fc190627791656967ca117594528a48fb88039d0b1cc48575` |
| FLIP | F/data/Shatan/fliparrows.lua; identical Shatanr copy | `eccc1aa9be8b27cdd404f6745dff04340140a7af0b7e18b26f4a6d90aca94c04` |
| CREDIT | F/custom_events/Frenemy Song Credit.lua | `d10e4d796c56e08287f442f2a1d0df3c6ee9fbf115f025db93ae1d2fe6bf1f00` |
| MIDDLE | F/data/Shh/Middlescroll.lua; identical Shhr copy | `545ff0435871e84e19a7d964416a9f99182a66db0bcf82e71f4c59380eddf7dd` |
| MOVE | F/data/Shungover/movecam.lua; identical shlanshlan and sholyfuckimgonnashum copies | `e242a8416c1d073c5ad7356cfb67ccdc7622c207330e857362a7ed2b3e4810a0` |
| JJ | F/data/sholyfuckimgonnashum/JJ.lua | `b0f1ef9cd07596efa85c0316c4ffc0e4ddafade421b7c80021096229c99a6777` |
| LIGI | F/data/sholyfuckimgonnashum/schmovingChar.lua; identical remix copy | `538efa69fc211f497d87d60a02d6596bbbfa4c1922b5ab4503a896828a63e932` |
| BALL | F/data/sholyfuckimgonnashum/cat.lua; identical remix copy | `401e18ca2e32b21fa8b51ddb73224589a7514bc155b496e2fa2cb7d5dc827b08` |
| DASH | F/data/Shungoverr/goldenraffi.lua | `c6cece8306588c67eac34b3cd31c858d11feed83ace64643b166614688975855` |
| RANDOM | F/scripts/goldenraffi.lua | `42e30ecdd3ef731e539c099bf09c33202dd60cf2eb6c5ef7ea01e4f320adc6dd` |
| SHADE | F/data/Shh/shadermaybe.lua; identical Shhr/shlasher copies | `68255c92e9c21923ad3df69accb22ccf9c5e292261de8f4f34d80e5f75717f70` |
| PURE | F/stages/pure.lua | `b0eb088f9862d23d964d7b28c9a23ab1dd29114b0ce0bbfd078152fd29c70149` |
| RULE | S/stahenenginegames/sundaynightredemption/scripts/stahenrule.stahen | `4aab373d9d66d2d3eb5726532aa9adeb597fb3fb25f6c23764c1f7d613e641d5` |
| SEX | S/stahenenginegames/sundaynightredemption/stages/sex.stahen | `075dd06fb87dda5d1927d944a3e3ae98558b0a004a034a11d581ac9b29ca2b3e` |
| ALT | S/stahenenginegames/sundaynightredemption/stages/sexALT.stahen | `47ab453326f7663f07794da16dac9b519d829fcdb9efa278e4f4bfcc99d75570` |
| GLOBALCAM | S/data/script.lua | `3aad75ec8a853f35b7cc8b02eaf74850295c16ce98b995aab5bf87e1bf8e4695` |

## Verified Frenemy deviations

### FREN-01: Shatan intro and blackout sequence changes (High, partial adaptation)

Affected: `shatan/normal`, `shatan/raffi`, `shatanr/raffi`, one sequence each. SHATAN:20-40 creates the intro and scales both axes from 1 to 2 over 30 seconds. SHATAN:89-109 removes it at step 256, blacks out through step 272, then restores HUD; :111-118 adds separate blackouts at steps 384-399 and 1020-1023. The main stage background/opponent are separately hidden until step 400 (:120-128, :166-174).

C:2093-2099 instead exports a black underlay continuously from zero to step 400, with no step-272 reveal and no separate step-384 onset. G:412-413 exports the image until step 256 with `fadeIn=20000, zoomMs=30000`. R:824-846 discards `zoomMs`; R:3098-3115 applies opacity and sprite frames but no image scale animation. All three built charts contain seven scripted actions and one intro image cue. Thus the image zoom is statically absent, and the original separate visibility intervals are collapsed into a single broad blackout. Exact compositing with the 3D set requires observation; do not infer that the whole source screen should stay black until step 400.

Regression proposal: assert distinct intro/blackout/stage/opponent visibility timelines at steps 255/256/271/272/383/384/399/400/1019/1020/1023/1024 and image scale at 0/15/27 seconds. Later live check: each difficulty at 1x, including Stop during intro and replay. Preserve 3D avatars and apply character visibility to their own targets.

### FREN-02: Shatan health and receptor rules are incomplete (High, metadata without full consumers)

SHATAN:47-50 randomizes health to 0.5-1.5 on beats strictly inside steps 1292-1530. :73-79 subtracts 0.0003 every source update inside steps 515-1531, separately from opponent-hit drain (:53-70). G:48-51 exports hit-drain/reset rows and `laneShake`, but exports neither the continuous drain nor random-health beats. R:4378-4396 consumes resetHealth, and :4492-4500 applies hit drain only. R contains no `laneShake` consumer. FLIP:1-10 places player receptors on the left and opponent receptors on the right; no corresponding layout rule is exported for these charts.

Affected: the same three Shatan difficulties; four exported laneShake boundary rows per difficulty remain inert. Source receptor jitter in SHATAN:195-232 is random, player-only and frame-dependent, so the four-row metadata is already an approximation even before its absent consumer. Preserve source note times and ownership when adapting layout. Do not silently convert the update drain into a second per-note drain.

Regression proposal: separate hit drain, update drain, random beat health, left/right bank position and player-only jitter assertions. Specify a time-based adaptation for source frame-dependent behavior. Live check must cover steps 515, 1292-1532, sustain ticks, replay and health-setting restoration. This report establishes omissions, not a claim that an unexecuted source callback always runs without error.

### FREN-03: Directional camera adapter is gated away from Frenemy (Medium, omission)

MOVE:4 requests 20-pixel movement, :42-74 sets directional offsets, and :95 starts the update callback. `converters/psych_shortpacks.py:13,18-57` recognizes this exact hash and implements direction-based camera cues. C:2316-2317 invokes that helper only for `otherfloor` and `bweswees`, so matching Frenemy song scripts do not receive its directional route.

Verified source copies: shlanshlan, Shungover and sholyfuckimgonnashum; the matching scripts define note-triggered motion rather than additional literal chart events. At least their normal difficulties are affected. Declared-song resource selection in C:2622-2651 must be used when enumerating variants; a folder name alone does not establish that its script is loaded for every difficulty.

Regression proposal: fixture the matched Frenemy hashes, singing/idle reset, simultaneous notes, turn changes and pauses; check offsets on a 3D camera at 1x. Count note-derived cues after compilation rather than claiming a fixed literal-event count.

### FREN-04: Character changes remain icon-only, with five unresolved visible icon cues (High for sequence, explicit partial port)

Original events are in each source chart's `song.events` or direct `events` plus the resolved events.json. B/F/import-report.json retains raw `sourceEvents`. C:2713-2729 builds icon metadata; R:5564-5621 changes a health icon and skips GF. It does not replace or morph the 3D performer.

| Built difficulty | Change Character cues | Concrete sequence / limitation |
| --- | --- | --- |
| shelixir/normal | 2 | Both at 65,600 ms, Dad `balgimad` and BF `sheldonsmrik`; both declare `dadq`, with no staged iconPath. |
| sholyfuckimgonnashum/raffi | 4 | Dad `mriodance` 52,500; `mrio` 69,000; `death` and GF `invisible` 76,500 ms. Death maps to unresolved `dadq`; GF is intentionally skipped. |
| sholyfuckimgonnashumr/raffi | 4 | Same four-cue sequence and limitations. |
| shungover/normal | 1 | Dad `raffismallfrenemy` 45,500 ms; icon exists, performer identity remains unchanged. |
| shungover/raffi | 2 | Dad `daffidead` 40,089.286 and BF `raffismallfrenemyPLAY` 70,966.518 ms; icons exist. |
| shungoverr/normal | 3 | The preceding pair plus BF `raffismallfrenemyPLAYER` 71,517.857 ms. PLAYER is absent from resolved swapIcons and has no matching icon entry. |
| shungoverr/raffi | 2 | Same resolved pair as shungover/raffi. |

Total: 18 character cues, two GF skips and five unresolved visible icon cues (four `dadq`, one `raffismallfrenemyPLAYER`). These are not 18 missing health icons. Another 27 `Play Animation` cues remain native: one in each Sholy Raffi chart and 3/7/8/7 in the four Shungover difficulties. Their success depends on clips present on the selected 3D avatars; routing is not proof that `teashoots`, `dies`, `cloud`, `disgust` or `scary-ass` played.

Regression proposal: resolve aliases and missing icons separately from avatar identity/animation support; assert source order around the two Shungoverr BF changes. Live check at 40-46, 52.5-76.5 and 138.8 seconds, then Stop/replay. Preserve the required 3D avatars; avoid replacing them with imported character sprites.

### FREN-05: Special-note performer choreography is omitted (Medium, intentional character-art boundary with remaining motion gap)

Sholy normal has 109 `GF Sing`, 16 `No Animation` and 17 `Alt Animation` note heads; its Raffi and the separate Sholy remix have 74 GF Sing and six Alt Animation heads each. JJ:48-60 selects an extra JJ singer for `No Animation`; :75-100 creates it; :131-148 makes those notes drive its singing. LIGI:20-27 and :30-68 move GF/`ligi` on directional GF Sing callbacks, then return it after frame-count delays. G has no Frenemy-specific choreography export; C:2305-2309 selects the generic shortpack adapter; R:4428-4441 operates imported sprite actors, not a 3D JJ/Ligi choreography port.

Rows/types remain intact. That does not reproduce the extra performer or displacement. A 3D adaptation should map the role to an existing compatible rig and use song time for frame-based movement; imported JJ/GF sprite overlays are outside the stated avatar policy. Regression proposal: distinguish ordinary animation suppression from extra-singer selection, sustain callbacks, 45-frame outbound and 150-frame return delays. Live check should establish actual native GF handling before claiming every GF Sing note is broken.

### FREN-06: Credit font and flipped-text placement differ (Low, typography substitution and source-bug correction)

CREDIT:100-103 uses 24-point `typewriter.ttf`; R:5083-5085 uses RobotoMono. CREDIT:113-124 moves flipped paper to x=830, and :151-153 adds the flip offset again to text X and Y. With value1=true, source text is paper.x+882 and paper.y+1026; R:5099-5104 always uses +72/+216. The sole true-valued credit cue is shatan/normal at 42,857.143 ms. Its text therefore intentionally remains on the paper instead of reproducing the source's additional 810-pixel displacement.

The 18 scheduled credit cues otherwise preserve per-song table values, paper selection, event times, -10-to-0 rotation and y=750-to-415 entrance over one second, exit starting at seven seconds. This is six seconds at the settled position after the entrance, not seven additional seconds of hold. `shelixirr` has no table entries in CREDIT:1-78; N/A fallback is an adapter safeguard, not missing source credit text. No credit cue exists in either Shatan Raffi chart, so their lack of a card is source-authored.

Regression proposal: explicitly document the corrected flipped placement, retain exact credit strings/casing, inspect long coder lines at small viewports, and compare typography if font import becomes available. Prior Shelixir live evidence validates that card only; it does not validate all 18 renders.

### FREN-07: Ambient interactive/character extras and optional shaders are source skips (Low, intentional omissions)

BALL:21-40 creates a red ball; :57-103 handles dragging and space/arrow impulses; :175-179 plays bounce sounds. Both Sholy source folders include it; no scene cue/callback exports it. DASH:13-18 defines one dash pass at beat 113 for Shungoverr (both filed difficulties). RANDOM:13-18 defines a 1-in-200 per-beat golden-character pass globally. These sprites are not replayed by G:394-454 or the runtime stage callback routes. Character extras remain subject to the 3D-avatar policy; the ball is an independent optional interaction.

SHADE:2-12 applies `lowquality` filters only when the original `fnmy_SHADE` setting is enabled. Omitting this conditional shader is an intentional compatibility boundary, not a missing unconditional chart cue. Source-only game-over scripts and pause/menu changes similarly do not imply normal-play cues. MIDDLE:2-11 hides the opponent bank and centers the player bank only when the original middleScroll option is false; the loader does not consume these layout callbacks. Keep that conditional layout omission explicit for Shh/Shhr rather than disguising it as avatar artwork removal.

Regression/live proposal: decide optional interactions and conditional layouts explicitly; test them independently of song events and never force optional source shaders or source-only easter eggs into normal play. No imported code execution is required to specify these behaviors.

### FREN-08: Pure scenery and Philly Glow remain adaptations (Medium, declared partial port)

PURE:3-29 requests five layers including an additive foreground filter at alpha 0.45. The five missing `1shni` assets are reported by G:295-296; B/F uses a 3D field for shelixir/normal, shelixir/raffi and shelixirr/raffi. Their eight-second intro fade is exported by C:2088-2089 and is not an outstanding missing-fade finding.

Shelixir/normal contains one Philly Glow enable at 37,600 ms, mapped through C's event map to Blammed Lights. R:2349-2375 creates a map Highlight and avatar Highlights, rather than a literal source 2D scene. HANDOFF:147-155 records repeated-play cleanup and user-observed glow on loader 1.5.3. That evidence supports the port's functioning, not pixel or original-engine shader parity. Loader 1.6.0 maps were changed afterward; compare the new scene separately. Regression proposal: check intro fade, map light, avatar-only tint, on/off/replay and restoration while retaining the 3D field.

## Verified Simpgirl deviations

### SIMP-01: Bullshit silhouettes, backdrop, bloom and ending fades are absent (High, explicitly unported)

RULE:235-302 changes characters and scenery, not note-camera opacity. Sections 40/56/72/88 toggle dad/BF/GF color, shader zoom and bloom; `WHATTHESEX` alpha becomes 1/0/1, and its section-88 fade-to-zero is commented out. Sections 90/92/94 separately fade dad/GF/BF to zero over four seconds; section 94 darkens both `WHATTHESEX` and `onlyfuck` over five seconds. SEX:72-77 defines a grey stage backdrop with initial alpha zero.

| Source section | Tempo-aware chart time (ms) | Authored target |
| --- | --- | --- |
| 40 | 51,891.892 | black character tint, backdrop alpha 1, bloom 5 |
| 56 | 72,648.649 | white character tint, backdrop alpha 0, bloom 0 |
| 72 | 93,405.405 | repeat black tint/backdrop/bloom |
| 88 | 114,162.162 | white tint/bloom reset; backdrop remains |
| 90 | 116,756.757 | dad alpha -> 0 over 4 s |
| 92 | 119,351.351 | GF alpha -> 0 over 4 s |
| 94 | 121,945.946 | BF alpha -> 0 over 4 s; two scenery colors -> black over 5 s |

T:66-80 exports only Painless section-angle callbacks. C:2366-2368 warns `stage-silhouette-unported` for Bullshit. B/S/Charts/bullshit.stx.json has no local cues and zero Game Fade/Game Alpha/Strums Alpha events. That is the correct 1.8.10 visibility correction; none should be reintroduced as substitutes for character effects. The warning currently names four sections but omits the additional three ending sections. The source chart has 125 sections, so those ending callbacks lie within its declared timeline even though the last note ends around 114 seconds. Whether audio/runtime duration allows each late callback must be checked explicitly.

Regression proposal: assert all seven callback boundaries, BF-dead condition, overlapping tweens and backdrop persistence after section 88. Live proposal: normal play and CPU mode separately; sample native notes/HUD independently from avatars/backdrop, run through the audio ending and replay/Stop. Prior 1.5.10 observations recorded visible notes through reviewed intervals, not complete silhouette fidelity.

### SIMP-02: Stahen0 substitutes native camera zoom and loses the white stage pulse (Medium, partial adaptation)

RULE:208-211 subtracts 0.02 from `salmanZoom` and sets the stage-layer `popomsssss` alpha to `isikalfasi`, then fades it linearly over 0.2 seconds. The layer is created in RULE:19-25 and placed relative to GF at :464-469. It is separate from `camGame.zoom`. T:57-61 instead emits `Add Camera Zoom,0.02,0`; G:54-56 emits `lightPulse=true`, but R has no `lightPulse` reference or consumer.

| Difficulty | Stahen0 source cues | Built Add Camera Zoom actions |
| --- | ---: | ---: |
| bullshit/stx | 199 | 199 |
| deathstruck/stx | 150 | 150 |
| iwannahangmyslf/stx | 500 | 500 |
| painless/stx | 270 | 270 |
| shrimpfatuated/stx | 428 | 376 |

Shrimpfatuated stacked events restart the same source tween; T deduplicates simultaneous pulse timestamps. The difference of 52 actions is not evidence of 52 lost note rows. All notes are preserved. The missing pulse and the substitution of camera zoom for a shader property are the verified visual deviations.

Regression proposal: drive a separate stage overlay and zoom parameter, test base alpha 0.05 versus active-gaz alpha 0.1, stacked timestamps and decay, and confirm no receptor/HUD hide. Live check at ordinary and stacked pulses, reduced motion, replay and Stop.

### SIMP-03: Gaz loses lighting/bloom/mirror semantics and changes flash layer (Medium, partial adaptation)

RULE:129-202 handles value1 and value2 independently: value1 toggles two lights and pulse strength; after the first call it sets bloom to 6 and requests a white `other`-camera flash (:105-111, :492-495, alpha 0.5 fading over one second). Value2 controls black HUD darkthing alpha 0.5/0 and deffDarkValue. Blank/blank also randomly changes mirror X/Y. T:52-56 emits a grey `#AAAAAA` Underlay flash after the first timestamp and only the value2 dark fade. It omits the value1 lights, bloom and random mirror changes. G's stage art is static scenery, not these light callbacks.

Gaz counts by song: Bullshit 8, Deathstruck 28, IWANNAHANGMYSLF 16, Painless 10, Shrimpfatuated 11. Built flash counts are respectively 7/27/15/9/10. Underlay targeting and opaque grey are not equivalent to the source's white alpha-0.5 top-camera flash. This is not a request to add whole-game blackouts.

Regression proposal: verify first-call suppression, both independent parameters, the mutable pulse alpha and each effect's owned layer. Check simultaneous cues without assuming native equal-time sorting is stable. Live check should separately measure scenery light, avatar light, notes and HUD brightness.

### SIMP-04: Section and note-hit mirror/zoom choreography is mostly absent (Medium, partial adaptation)

RULE:304-373 defines Deathstruck section mirror changes and rotation windows, including the section 70-74 shader-zoom series 2/3/4/10/1. SEX:150-200 defines Shrimpfatuated section mirror changes and Painless's angle/zoom series. RULE:379-440 adds singing-direction tilt except IWANNAHANGMYSLF; :458-460 continuously changes mirror Y/tilt while enabled. T:77-79 preserves only Painless's three section angle values (56/60/64), duplicated onto game and HUD for six Set Property actions. Painless's shader-zoom changes at 86,400/87,600/88,800 ms remain absent. Original shader property `deffsalmanValue2` is not independently reproduced by the two camera angles.

The adapter does preserve ortasikis toggles and reviewed cameraZoomIn tweens (T:37-51), plus ALT turn-dependent zooms (T:74-76). It does not preserve the stage scripts' 35-pixel note-direction focus offsets (SEX:236-351; ALT:242-357). Source literal event counts therefore overstate callback coverage if treated as a fidelity score.

Regression proposal: enumerate section callbacks separately from chart events, distinguish shader zoom from camera zoom, test singing-direction changes and the two source scripts' shared-property interactions. Live check each song's section transition windows and reset between songs. GLOBALCAM:14-132 is inventoried but original engine load precedence versus `.stahen` scripts is unknown; do not merge its competing ortasikis behavior speculatively.

### SIMP-05: Space heal is promoted from message-gated input to every keypress (Medium, gameplay adaptation)

ALT:108-113 tests `keyJustPressed('space')` inside `onMessageStahen`, not an update/input callback. G:57-58 exports `spaceHeal=0.1`; R:4506-4515 heals on every unprocessed Space input during play, capped to max health. A Space press outside a message dispatch therefore heals in the adapter where the inspected source callback would not evaluate it. ALT:53-63 also draws a centered 50-point GTA-font instruction, holds ten seconds and fades for one second (:367-368). No B/S scene cue or R route displays that instruction.

Affected: iwannahangmyslf/stx only; 16 gaz and 500 Stahen0 source events supply possible source callback opportunities, plus source-generated camera messages. Source dispatch cadence is unverified, so a numeric count of source healing opportunities cannot be established statically. This may be an intentional usability correction, but it is not identical callback semantics.

Regression proposal: choose/document message-gated parity or continuous-input adaptation, assert repeat/key-down behavior and max-health cap, and show the original authored instruction through a safe data-driven text cue. Live check Space inside/outside message times, while typing, during countdown and after Stop.

### SIMP-06: Hit-drain floor and animation guard differ (Low, gameplay adaptation)

RULE:379-385 subtracts 0.01 whenever opponent health is above 0.10, without a note-animation check and without clamping the result. G:54-55 exports `[0,0.01,0.1]`; R:4495-4499 skips notes with playAnim=false and clamps health at the threshold. At 0.105 the source callback requests 0.095 while the adapter requests 0.1. All five songs inherit the rule; none is the source-exempt Fanfire. No special note types in these five charts establish a material playAnim=false case, so the guard difference is a semantic limit, not an observed missed drain.

Regression proposal: boundary health values and sustain callback count, then focused live drain measurement. Keep this separate from Shatan's missing per-update/random health behavior.

## Intentional skips, preserved routes and unresolved coverage

- RULE:507-542 hides all eight receptors only under CPU-controlled showcase mode. Omitting that state during normal local play is correct and required. Its commented score/health/time hides are not active source instructions. RULE:27-65 contains commented credit text, so Simpgirl's lack of those labels is not a missing active credit sequence.
- RULE:409-421 maps connorhurt/connorshoot/connordefence notes to Stahen1; none of the five supplied charts contains those types. SEX/ALT `dummy` handlers are present but the five source event sequences contain no dummy cues. Do not invent chart-time character changes for unused handlers. Deathstruck contains only two nonempty special heads, both `Hey!`; native clip fidelity remains unverified.
- Simpgirl duplicate initial Underlay actions exist in four charts because both the rule initialization and gaz-at-zero set the same alpha 0.5. The generated pairs share the same target/value, so their mere presence does not reproduce Friedrice's conflicting blackout/reveal race. Deathstruck's first gaz occurs later. Preserve this distinction from TODO's ordering candidates.
- Frenemy videos are selected using declared-song resources (C:2622-2651), not just chart-folder names. Examples: Shh normal has shintro, Shelixir normal has freespirit, Shungover normal has two at 138,800 ms, Sholy normal has sholyb at 73,169.231 ms, and the two Sholy Raffi variants have death at 75,750 ms. The differing video selection between difficulties is not itself a defect. G:383-411 binds reviewed script hashes and beat times. Full visual/audio review of each clip is outside this static pass.
- Frenemy Image Flash routes for Shungover Raffi, both Shungoverr difficulties and Shwardance preserve original images as scene cues. Do not infer that R:5514's generic white-flash fallback is used by those already-routed scene cues.
- Shh normal has 52 GF Sing heads, Shh/Shhr Raffi 156 each, Shlanshlan 47, and the three Shungover remix difficulties 37 each. These types survived conversion. Runtime targeting and avatar animation parity are still unobserved here; retained type strings do not prove imported 2D character callbacks are supported.
- No finding authorizes a source/test change, imported code execution, whole-game fade surrogate, note rewrite, audio rewrite or removal of the 3D avatars. All regression and live checks above are proposed follow-up work.

## Built chart inventory

All paths below are under their pack's `Charts/`; every row passed the static note multiset and section-side checks. Full source/build hashes remain available in the hash-bound manifests above.

| Frenemy chart | Notes | Built SHA-256 prefix |
| --- | ---: | --- |
| shatan.normal.json | 657 | `2ad55c30d5c24608` |
| shatan.raffi.json | 657 | `1ed9bfe2262998dd` |
| shatanr.raffi.json | 657 | `7170d6484738675b` |
| shaubergine.normal.json | 517 | `b4df6ad02a2b28ac` |
| shelixir.normal.json | 701 | `e4aa1b8c4b460410` |
| shelixir.raffi.json | 511 | `893749d5c93ab06e` |
| shelixirr.raffi.json | 511 | `613f563a2ad02866` |
| shh.normal.json | 536 | `e61ce4746666bf97` |
| shh.raffi.json | 970 | `545c63edc9996f6a` |
| shhr.raffi.json | 970 | `006719306bec7065` |
| shlanshlan.normal.json | 587 | `42e4a651a22dcbb6` |
| shlasher.normal.json | 720 | `ebd334bc475891e7` |
| sholyfuckimgonnashum.normal.json | 485 | `b04c1923465db64b` |
| sholyfuckimgonnashum.raffi.json | 402 | `b104020e85df76f8` |
| sholyfuckimgonnashumr.raffi.json | 402 | `50df34a9d0320e5d` |
| shungover.normal.json | 556 | `b5dd9e3c6910aa13` |
| shungover.raffi.json | 738 | `0155b7adac948940` |
| shungoverr.normal.json | 738 | `b13451e72083e1f0` |
| shungoverr.raffi.json | 738 | `aabe86453dc7773e` |
| shwardance.normal.json | 790 | `61a68b43caa04d75` |

| Simpgirl chart | Notes | Built SHA-256 prefix |
| --- | ---: | --- |
| bullshit.stx.json | 652 | `fd26eb9b91c8dcd4` |
| deathstruck.stx.json | 1,112 | `43373925d8d30099` |
| iwannahangmyslf.stx.json | 3,024 | `4989764bfabe6b3b` |
| painless.stx.json | 1,050 | `aaafe93a7f3f71ca` |
| shrimpfatuated.stx.json | 1,610 | `dceacdb1c65b2764` |

## Prior live evidence and delivery checks

Read as historical evidence, not rerun results: HANDOFF's 1.5.10 note-visibility section reports Bullshit normal-play receptor visibility through named 1x/2x intervals, with no saved screenshot; its 1.5.3 section reports Shelixir glow and cleanup; its credit section reports the Shelixir paper card. TODO explicitly leaves silhouettes, gameplay parity, other credits/layouts and full-song lighting open. Loader 1.6.0 stage-load/boundary tests demonstrate the imported map machinery, not source callback parity.

Scoped document checks: PASS for evidence-backed counts/hashes and explicit static/live limits (R-17/R-36/R-38); PASS for direct technical prose without invented claims, marketing copy or em dashes (R-02/R-15/R-16 and copywriting checklist); PASS for no new UI/assets or runtime changes (R-23/R-33); PASS for read-only inspection as the authorized verification method, with execution/live proposals clearly unrun (R-35). Untouched blocks: UI design, accessibility, layouts, source code, tests, charts, audio, maps and deployment.
