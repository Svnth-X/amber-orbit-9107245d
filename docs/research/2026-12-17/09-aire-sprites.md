# Aire Muerto sprite fidelity audit

Worker09/15. Read-only audit of commit `ff46c7b1b6ee3674ee8372ef5c197ed8dc6c12c0`, loader 1.6.0 / converter 1.8.10, 2026-12-17. Only this report was written. No imported Lua, Haxe, HScript, executable, live client, Frost, or Studio was run. Offline checks parsed JSON/XML and compared image pixels and audio bytes; no project test files were changed or tests run.

The four Normal charts retain all source note rows and every declared character animation. Confirmed remaining presentation gaps include Reflejo's ending fade, title-card choreography, source placement/filter metadata, and source HUD/receptor presentation. Source-engine animation lifetime and callback ordering remain partly unverified. The corrected `Play Animation` route, directional hit callbacks, and small preload samples are already present; they are not reported as missing fixes. Keep original character sprites exclusive to Aire Muerto.

## Evidence paths and hashes

`S` means `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/airemuertohotfix/AIREMUERTOHOTFIX/mods/AIRE MUERTO/`. `B` means `build/rehearsal-packs/AireMuertoImport/`. All references below are workspace-relative unless prefixed `S` or `B`. Hashes are SHA-256 of the files read. A reference to an alias inherits its full hash from these tables, including each finding's source and runtime references.

| Alias / file | SHA-256 |
| --- | --- |
| R: `runtime/fnfmodtest_loader.luau` | `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` |
| `build/deployed-fnfmodtest_loader-1.6.0.luau` | `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` |
| C: `converters/codename_to_afn.py` | `d1d9b181bd4a5f2dba6397f9378cd544fc5a703ff014dcac118a8c5c1e9b9ce8` |
| F: `converters/sprite_frames.py` | `455b6df1798241a41fa93b8cfda9ae2583424da5752bdf07bcecfb71831fae33` |
| G: `converters/stage_scenes.py` | `40016647e314de7be43cbfba61b19fdf71137bbbc21fbf68e8c65c1ad3271878` |
| P: `converters/psych_shortpacks.py` | `1742a8c8681ef51f31f6f3e6d4022e71d46592a6eea5936d52a8c08e32e026f6` |
| M: `B/manifest.json` | `207eaa867ace92ee7aed9ae49f11f02b717c18d139786aa37a124fae1fe9eced` |
| SD: `S/characters/detras.json` | `1a89d3dd8b916ae270ffd172b320e09232977958ce2c4c65c4a549e6cd5a6308` |
| SL: `S/characters/lagrimas.json` | `5f900ba858497699bb78dff08da42f705506b000061806b9abf7a8c0cdf46dc1` |
| SR: `S/characters/girl.json` | `04073be5ae2836f4b53ab3824f0cd0931cc4baa5fb9090e30c4956496c5b07fe` |
| SS: `S/characters/selene.json` | `d83afb21670ed108e512924a94674bd180b4c642a3dbcc3e1f552d596d4928d2` |
| XD: `S/images/characters/lacreatura.xml` | `756880cec634ccf84d6f6a0a30dfa627f82d163ce127c016528301f70e36c6dc` |
| XL: `S/images/characters/Lagrimas.xml` | `9a39334fff009e6934bb051127ae19042c56beb124b20768edbc9bc00ae0bd8b` |
| XR: `S/images/characters/girl.xml` | `0aa8fca16c586bca95cfe5b76531b4f7b84d7137da1aa39dd9084d487a0670a9` |
| XS: `S/images/characters/Selene.xml` | `0478ad4a3807933d4806285fedffe9636e5ed5181f3228b8c5a457c85461cf2b` |
| `S/images/characters/lacreatura.png` | `230bcdf0d25fcdcf22e8eff5154f76bdb7c7b5cd8f2ec3ab90658006a8a41c4b` |
| `S/images/characters/Lagrimas.png` | `410f139085d25d8ed5a981c75547ad7afc1b153e7bada8518fded2c9b32bb4b6` |
| `S/images/characters/girl.png` | `dc5e8403758e8a60524060f58e6e0434f402a8b6af520767337beb7cddd3c209` |
| `S/images/characters/Selene.png` | `6e8773df9884dacbf502e80e0f012dae55013a1431f20125d240bfd805989743` |
| W: `S/scripts/camGameWhite.lua` | `8640319d00affd9ec73780aed56caa1db97d6c3611fad42a8827ac7b4df65e5c` |
| TD: `S/stages/palo.lua` | `4754060f1e99c0e94b709ed44945881a0d118e96cb93f3740185334986d3e97b` |
| TL: `S/stages/florecita.lua` | `2802a9b307a3d38fa981756ae5e860a3b548625714828d90966922af29c564ed` |
| TR: `S/stages/reflejo.lua` | `9d6b2d1877cd0a08315a92c12f003338e90faf4671240b0724627998ebf7e63e` |
| TS: `S/stages/delgado.lua` | `3d5a7015f1e2ba1050078b0fd19f06d044aa8c3284169a29afcb547e2a61c454` |
| V: `S/scripts/VideoSpriteScript.hx` | `b723a2d77454d9489170f0a324d4783a586418f60911c5d9a1353eef22d2183f` |
| Each `S/stages/{palo,florecita,reflejo,delgado}.json` | `d53f3555f249fb594be0bf6c0534a17c3dc52c8987f00375d7215ec86610c504` |

| Song / source chart alias | Source chart SHA-256 | Built `B/Charts/<song>.normal.json` SHA-256 |
| --- | --- | --- |
| D: `S/data/detras-del-palo/detras-del-palo.json` | `e5c0d9761e3cbfda2371d75c2318f69caa8563a255c3b281fe49982010f738f2` | `e09200f9d046f08b1685b233df67ea32646cd3a9fc9ce0574383e428da342f9d` |
| L: `S/data/lagrimas-de-sangre/lagrimas-de-sangre.json` | `c236188362478bc7ca1c99c25912bb89f785ca1d923b8147e42e45d6dfa2008c` | `62049bcb9dc9987f34ea61b77b629465aba0534144f2c5e13acc0cbb04706fd7` |
| J: `S/data/reflejo/reflejo.json` | `8e17c1f8b715a8a46ae9de531ebe04a084dd19dfb74609301b52c9aa1ea49865` | `69a67b706df1a24c12bcb6e520a0c8c42a158170e27bb093b4aec4cc5f22c976` |
| Q: `S/data/se-busca/se-busca.json` | `3f25117ba2c81dba2fa948323917d62afefb2f9a678404e2b7eb23ca96f4f879` | `bec75681097d4fda9ed50a74041ba5c9a6205deb79246c6afc84f7e6e9b54f48` |
| `S/data/reflejo/events.json` | `1305b3a13e93609d2b116d1755bc4d6a84bccf389d36904b82b6ca6816d26156` | External source events, 1816 lines |
| `S/data/se-busca/events.json` | `c8012d37cbba56bad653c85b97d19cc696e9015cf44b9a7d59a60f793a250d72` | External source events, 1801 lines |

## Complete animation and frame inventory

Every row below was checked against its source prefix, natural frame ordering, explicit zero-based `indices` selection, FPS, loop flag, offsets, built sequence indices, and pixels. All 21 declared animations have identical exported frame selection/FPS/loop/offset metadata. All offsets are `[0,0]`; no supplied character declares miss or dance-left/dance-right clips. No supplied atlas uses rotated frames. Lagrimas and Selene's trim offsets were reconstructed before comparison. Animated frames were compared after the converter's common-canvas reconstruction and LANCZOS resize, not against raw unscaled source pixels.

| Song / source definition lines | Animation | Source prefix | Selection / frame count | FPS | Loop | Built manifest anchor |
| --- | --- | --- | --- | --- | --- | --- |
| Detrás / SD:3-13 | idle | lacreatura idle | all / 1 | 24 | false | M:1068 |
| SD:14-28 | singLEFT | lacreatura left | indices 1,2,3 / 3 | 16 | false | M:1068 |
| SD:29-45 | singRIGHT | lacreatura right | indices 1,2,3,4,5 / 5 | 16 | false | M:1068 |
| SD:46-56 | singUP | lacreatura up | all / 8 | 16 | false | M:1068 |
| SD:57-72 | singDOWN | lacreatura down | indices 1,2,3,4 / 4 | 16 | false | M:1068 |
| SD:73-83 | intro | lacreatura intro | all / 77 | 9 | false | M:1068 |
| Lágrimas / SL:3-13 | idle | idle | all / 1 | 24 | false | M:1534 |
| SL:14-24 | singLEFT | left | all / 8 | 24 | false | M:1534 |
| SL:25-35 | singRIGHT | right | all / 1 | 24 | false | M:1534 |
| SL:36-46 | singDOWN | down | all / 1 | 24 | false | M:1534 |
| SL:47-57 | singUP | up | all / 5 | 24 | false | M:1534 |
| Reflejo / SR:3-13 | idle | left | all / 8, shared with singLEFT | 0 | false | M:2409 |
| SR:14-24 | singDOWN | down | all / 8 | 30 | false | M:2409 |
| SR:25-35 | singLEFT | left | all / 8 | 30 | false | M:2409 |
| SR:36-46 | singRIGHT | right | all / 8 | 30 | false | M:2409 |
| SR:47-57 | singUP | up | all / 8 | 30 | true | M:2409 |
| SR:58-68 | jumpscare | jumpscare | all / 21 | 36 | false | M:2409 |
| SR:69-79 | reflection | reflection | all / 12 | 24 | true | M:2409 |
| SR:80-90 | wave | wave | all / 4 | 26 | true | M:2409 |
| Se Busca / SS:3-13 | idle | alt-idle | all / 3 | 24 | true | M:2832 |
| SS:14-24 | idle-alt | idle | all / 3 | 24 | true | M:2832 |

| Song | Atlas entries | Selected unique frames | Pages | Original canvas / packed cell | Pixel comparison |
| --- | --- | --- | --- | --- | --- |
| Detrás | 114, XD:3-116 | 98 | 17 | 569×320 / 512×288 | 98/98 equal |
| Lágrimas | 16, XL:5-20 | 16 | 4 | 720×720 / 512×512 | 16/16 equal |
| Reflejo | 69, XR:5-73 | 69 | 18 | 640×480 / 512×384 | 69/69 equal |
| Se Busca | 6, XS atlas entries | 6 | 2 | 768×768 / 512×512 | 6/6 equal |

The 16 intentionally unused Detrás frames are left0000/0004-0008, down0000/0005-0009, and right0000/0006-0008. These omissions follow source `indices`, not lost frames. Reflejo's 77 animation references share eight idle/left frames, leaving 69 unique frames. Across all songs: 189 selected unique frames, 41 pages, zero sequence/metadata mismatches and zero pixel mismatches against F:9-66's output algorithm. This establishes packing fidelity at the chosen reduced resolution, not original-resolution rendering.

## Chart, events, and media coverage

All 1,861 rows compare exactly in source order as `(timestamp, lane, sustain, note type or empty, mustHitSection)`. No timing/lane/type/sustain rewrite was found. There are 1,858 player notes and three opponent notes. A preserved opponent row is not evidence that the source-hidden opponent receptors are hidden in the target.

| Normal chart | Player/opponent rows | Holds | Source events, including external events | Local sprite/idle events |
| --- | --- | --- | --- | --- |
| Detrás | 352 / 1 | 17 | 151 Add Camera Zoom, 2 Play Animation, 2 Set Property | 2 |
| Lágrimas | 567 / 0 | 4 | 1 Change Scroll Speed | 0 |
| Reflejo | 600 / 1 | 2 | 181 Add Camera Zoom, 5 Play Animation | 5 |
| Se Busca | 339 / 1 | 0 | 179 Add Camera Zoom, 15 Alt Idle Animation, 1 Play Animation, 1 Screen Shake | 16 |

Source `Play Animation` records: D:10 intro at 0, D:1365 idle at 48001.712601 ms; J:10/20/30/40/50 jumpscare 9404.145078, reflection 9948.186528, wave 48497.409326, jumpscare 49196.891192, reflection 49740.932642 ms; Q:10 idle-alt 11484.375 ms. Q:20-160 contains all 15 idle suffix cues, at 12000, 24000, 28137.931034, 29517.241379, 34344.827586, 36258.972555, 37483.462350, 38707.952146, 39932.441942, 41156.931738, 42381.421534, 43605.911330, 44218.156228, 44830.401126, 50830.401126 ms, alternating `-alt` and empty, beginning/ending `-alt`.

C:1036-1042 routes the eight Play Animation cues once to local `pfnEvents`. R:5397-5407 targets the sprite and counts missing side/name as unsupported. R:4521-4525 maps BF/boyfriend/0 to R, dad/opponent/1 to L, GF/girlfriend/2 to GF. All actual Aire cues target BF. No chart has Change Character; W:44-48's Change Character callback only resets healthbar colors if one occurs. Do not invent missing character swaps. SS has no singing clips, so its 339 player hits leave idle animations unchanged when R:4081 cannot find a directional clip.

Reflejo preserves 445 `No Animation` rows and 156 ordinary rows, of which 155 ordinary rows are player-owned. Four sprite event timestamps coincide with No Animation notes: 9404.145078, 9948.186528, 48497.409326, 49740.932642 ms. R:4093-4106 suppresses animation when native `note.playAnim == false`; the original type is retained. The target engine's note-type-to-flag assignment was not revalidated here, though prior 1.5.6 observations show long reflection intervals surviving notes. This is a focused evidence limitation, not a newly proven routing regression.

All five built song-audio files are byte-identical to the originals, including Se Busca Inst and Voices. Source-only Inst recordings for Detrás and Reflejo remain source limitations despite `needsVoices=true`; do not manufacture a missing vocals track. Built audio hashes: Detrás Inst `060c012e910191916be5a27ab157ce19437e967b77a3ba03df7bcfeae2198490`; Lágrimas Inst `25aa0e554e6ceb22a9ab44bdd5536d73362243e04fc4cd4eb2603c09d711e442`; Reflejo Inst `3fd1d177ffbc3c0cf9a6d7f4b14e2bd86e890c8fe3cc80bd5343a683d20efd8d`; Se Busca Inst `ae4cfa766c6fa6855d36ec23c11a43d383b4b1457a09f80d8fa892d565f8c3c3`; Voices `db065e315ab428b05e286973323ee747d00b6366b5650ae61b09e7ec0ee6d58c`.

## Findings

### AIRE-01: Reflejo ending character fade is absent

**Severity: medium. Status: confirmed missing port, not observed live in this audit.** Affects Reflejo Normal, all active girl animations during one stage callback. Source TR:15-20 sets boyfriend visible at step 121, then tweens `boyfriend.alpha` to zero over 12 seconds at step 900. At constant 193 BPM, step 900 is 69948.186528 ms, so completion is 81948.186528 ms. P:60-96 exports the intro video but no Reflejo alpha cue. M:1635 onward's Reflejo scene contains only that video. R:4126-4139 changes page/rect, never actor opacity; R:4314 forces all animated pages to opacity 1 after preload. No sprite alpha timeline consumes this source callback.

**Fix:** add a hash-gated character opacity cue on the Aire sprite actor, preserving notes and HUD; apply opacity to every page consistently and restore it on replay/seek. Do not use Game Fade as a surrogate. **Tests/proving:** verify at step 900, +6 s, +12 s, backward seek and replay that actor opacity is 1, approximately 0.5, 0 while native notes remain visible; capture the complete ending at 1x. Determine source tween default easing from the matching engine before claiming exact intermediate curve parity.

### AIRE-02: Placement, filtering and full-resolution character metadata are reduced to a centered approximation

**Severity: medium. Status: confirmed metadata omission; exact visible displacement/orientation remains unverified.** Affects all four sprite actors and all 21 declared animations. Source SD:86-104, SL:60-78, SR:93-111 and SS:27-45 provide the metadata below. C:1960-1983 exports scale only through `heightFraction = idleHeight × scale × 0.6 / 720`, fixes x/y to 0.5, and omits position, camera position, flip_x and no_antialiasing. R:4210-4247 centers and sizes the common frame rectangle without consuming those source fields. F:39-58 reduces every canvas to at most 512 pixels using LANCZOS, including source pixel-art characters.

| Character | Position | Camera position | Scale | flip_x | no_antialiasing | Built display height at 1280×720 |
| --- | --- | --- | --- | --- | --- | --- |
| detras | -40,230 | 330,-190 | 2.5 | true | true | 480.024 px |
| lagrimas | -120,0 | -100,100 | 1 | true | false | 432 px |
| girl | -90,120 | 80,-50 | 1.6 | true | false | 460.8 px |
| selene | -120,-70 | -100,100 | 1 | true | true | 460.8 px |

All stage JSON files:3,6-14 specify zoom 0.6, zero character anchors and camera offsets, and fast camera movement. Animation offsets are all zero and trim reconstruction passes, so missing nonzero animation offsets are not a current-asset defect. A fixed centered renderer still cannot establish source camera/origin parity. All four characters are player definitions with flip_x=true; an engine may invert player flip, so **do not report all four as visibly mirrored merely because the export omits flip_x**. The final orientation needs the matching engine's player initialization rule or reference footage.

**Fix:** resolve the original player transform, camera target, stage zoom, sprite origin and filtering first, then export their effective screen transform. Preserve zero offsets and per-frame trim already working. Choose source-appropriate sampling and a documented resolution budget. **Tests/proving:** compare every animation's first/last frame bounds and an asymmetric left/right landmark against a source reference at 1280×720; check square/portrait resize independently. Cover 21 clips, both Selene idles, zero-FPS girl idle and all 77 intro entries.

### AIRE-03: Title cards use one generic fade instead of three source choreographies

**Severity: medium. Status: confirmed approximation.** Affects Detrás, Lágrimas and Se Busca Normal, three image cues. Source TD:5-20,36-68; TL:7-22,35-49; TS:5-21,28-51. P:71-78 creates only a `titleCard` boolean with duration. R:3276-3293 creates a centered full-container Fit image; R:3112-3114 multiplies a one-second linear fade-in/out and has no title-card translation/rotation/scale/easing track.

Detrás starts card alpha at zero, fades in over one second at step 1 (105.633803 ms), then at +5 seconds rotates to 50 degrees and moves to y=1800 or -1800 depending on downscroll over 1.2 seconds with circInOut. Built card instead fades out in place over its last second through 6305.634 ms. Lágrimas begins at scale 1.5, fades in at 147.058824 ms, grows toward scale 2 over 15 seconds with cubeOut, then at +5 seconds fades card and blackSpr over 1.2 seconds with circIn. Built card has neither growth nor circIn fade. Se Busca scale 1.5 fades in at 93.75 ms, then starts its one-second card fade at +5 seconds (5093.75 ms); its built end is 6093.75 ms, so the card alpha envelope is consistent with the written timing, but source scale is absent.

**Fix:** export card-specific scale, rotation, position, fade start/duration/easing and downscroll branch as data. **Tests/proving:** boundary and midpoint checks for all three cards, both Detrás scroll modes, interrupted Stop and replay; compare source/target frames at step 1, +1, +5, +5.6 and +6.2 seconds. Preserve the existing actual-image preload path.

### AIRE-04: Source HUD/receptor visibility, note skins and receptor motion remain partial

**Severity: medium. Status: confirmed omitted data/routes; target native appearance not measured here.** Affects all four Normal charts. Source W:1-29 hides time UI, ratings/combo numbers, note splashes, opponent receptors, dad and both icons; shifts player receptor x by -315 and formats score as `Puntaje:` at W:50-52. D:3944-3948, L:3486-3488, J:4155-4157, Q:2373-2378 disable note RGB and select ddpnotes, lagrimasnotes, reflejonotes and sebuscanotes. These skins/flags are absent from the exported presentation and no corresponding loader sprite-note-skin route consumes them. The source PNG/XML note atlases exist. Exported chart row equality does not establish these presentation rules.

Detrás TD:23-33 moves only player receptors offscreen (-150 upscroll / 750 downscroll), and TD:41-51 brings each back at step 67 with 0.7,0.8,0.9,1 second backinout tweens to 50 or 570. P:86-91 instead sends both game and HUD camera y from -200 to 0 using nine cubic samples over one second, without a downscroll branch. Se Busca TS:54-63 defines a per-lane cosine phase `i×0.25` only during steps 384-512; P:79-85 drives both cameras with a shared sampled cosine. G:61-62 also exports `laneWave` [35034.483,44830.401,10,0.25], but that metadata does not by itself prove the native lane phase or eliminate the separate camera motion. R:5633 calls gameplay sync; it does not make camera translations equivalent to individual receptor tweens.

**Fix:** add an Aire-scoped presentation adapter for skins, source-hidden HUD elements, receptor bank visibility/centering and individual receptor motion. Keep playable notes/HUD visible according to the source; do not reuse a global Game Fade. Remove any old camera surrogate only after the proper lane port is verified. **Tests/proving:** all four skins and opponent-bank state, Detrás pre-step67 and per-lane endpoints in both scroll modes, Se Busca all lane phases at steps 384/448/512, replay and Stop restoration. Source screen shader at W:31-40 is another unported conditional effect (camGame and camHUD); verify only with shadersEnabled reference material, without executing imported scripts.

### AIRE-05: Singing lifetime, beat dance and special-animation completion need engine-specific semantics

**Severity: medium candidate. Status: runtime behavior proven statically; source-engine parity unverified.** Affects Detrás 352 player hits, Lágrimas 567, Reflejo 155 animation-eligible player hits (38 UP), and Se Busca's two idles/15 suffix cues. Sources SD:103, SL:77 specify sing_duration=999; SR:110 and SS:44 specify 4. R:4428-4441 applies a hold measured from the actual hit callback in song milliseconds, `singDuration × 15000 / current BPM`. R:4119-4125 returns to idle only when a non-looping clip has exhausted its frames and the hold has expired. Thus a held non-looping clip pins its final frame; a looped singUP has **no hold-expiry transition**, whereas looped reflection/wave are likewise persistent until replaced. A special Play Animation receives hold=0 at R:5401 and a non-looping special falls to idle at clip completion. R:4444-4446 sends beat hits only to StageCallbacks; no sprite dance/beat restart is called. R:4540-4542 immediately restarts the requested idle when an Alt Idle event arrives.

Source JSON gives FPS/loop/hold metadata but does not supply engine Character/PlayState implementations for specialAnim, note-miss fallback, player input-release dance, idle suffix change scheduling, animation restart suppression or sustain callbacks. There are no supplied miss clips, so the lack of explicit miss animation callback in R:4443-4503 is not sufficient evidence of a visible missing clip. Do not infer that a special should override all following notes or that looping singUP must remain forever from JSON alone. Matching source-engine rules are needed to classify these as confirmed bugs.

**Fix:** first document source rules for normal singing, input release, beat dance, specialAnim completion and sustain tick replays. Then separate clip loop from character state lifetime, retain zero-FPS idle, and implement only observed/source-confirmed transitions. **Tests/proving:** isolated tap then release, held sustain, intentional miss, looped UP followed by a rest, Detrás 999 hold/intro interruption, all five Reflejo specials, and all 15 suffix changes against source references. Include tempo changes in Detrás/Se Busca and 1x/2x playback. Existing tests at `tests/test_event_runtime_ports.py:436-479` assert looped-special persistence, not the whole source character state machine.

### AIRE-06: Cross-path callback order and animation start clocks are not source-exact

**Severity: low candidate. Status: confirmed scheduling approximation; exact visible mismatch unverified.** Affects all 23 local animation/idle cues; four Reflejo event times also contain No Animation notes; 12 Se Busca suffix times contain notes. C:1036-1042 preserves local event route/order. R:2160-2179 gives local events sequence numbers and the timeline sorts them; R:5627-5655 dispatches on a separate loop with `task.wait(0.05)`. R:4084 sets animation start from dispatch-time `nowMs`, not the event's scheduled timestamp. Note animation happens separately at R:4450-4454/4492-4494, not in a unified timestamp callback order. Native song.events camera cues also use their own path.

Source callbacks are declared as onCreate, onCreatePost, onStepHit, onTimerCompleted, onUpdatePost and onEvent across W/TD/TL/TR/TS/V, but source callback order between engine note handling and chart event execution is unavailable in the supplied scripts. Preserve event-list order within a path; do not claim that guarantees source order across paths. At 2x, a nominal 50 ms wall-clock scheduler interval spans about 100 ms of song time, before additional scheduler delay. Prior records show real dispatch delay: Reflejo first jumpscare transition at 9534.358 ms for cue 9404.145 ms; first reflection transition at 9970.101 ms for cue 9948.187 ms. These samples are 1.5.6 observations and not a fresh 1.6.0 latency measurement.

**Fix:** use a defined song-clock dispatch phase, pass scheduled cue time into animation start, and specify same-time precedence relative to native hit callbacks after resolving source order. **Tests/proving:** timestamp/event/name traces around every local cue, simulate delayed polling and 1x/2x, verify restart frame index catches up, and check the coincident No Animation notes keep specials intact. Confirm Se Busca suffix changes do not drift across beat boundaries. No source-order defect is asserted solely from coincident timestamps because its character has no singing clips.

### AIRE-07: Intro video clock, compositing and source black-overlay placement remain only partially proven

**Severity: medium candidate. Status: converted media route exists; source compositing/clock parity unverified.** Affects Reflejo and Lágrimas' two videos, plus the three dimming overlays in Detrás/Lágrimas/Se Busca. Source V:27-63 creates and begins video during stage onCreatePost (TR:6-12, TL:25-32), before source song/countdown handling finishes; V:79-123 explicitly pauses/resumes, V:148-155 disposes. P:67-70 instead declares song-time zero cues, ending at 9387 and 25152 ms. R:3025-3074 advances converted frames/audio by song/cue time, pauses with songPlayer.paused, seeks audio beyond 160 ms drift, and stops audio at the cue boundary. This is a real implementation, not a missing MP4 port, but source wall-clock offset at song zero is not supplied by static data.

Reflejo converted manifest `B/Assets/Cutscenes/Reflejo_Intro/cutscene.json:1` hash `6b4fa3ece459b818d65796b451cfaeb0453fa7d47f04bb55ae5f5add83ecb41a` has 15 FPS, 141 frames, 24 pages, duration 9386.667 ms. Florecita equivalent manifest hash `8d1b6cf88a8f4aedae78f1d6e1f6f1a8dcfb01f540943acad25011e5b4bc9f0a` has 15 FPS, 378 frames, 63 pages, duration 25152 ms. Both use 512×288 cells and optional audio. Reflejo's first special at 9404.145 ms follows exported video end by 17.145 ms. Lágrimas' first note is 23970.588235 ms, **1181.411765 ms before** exported video end; this overlap exists in retained source note timing and must not be 'fixed' by moving notes without a source reference.

TD:13-20, TL:15-22 and TS:14-21 create a game-camera blackSpr alpha 0.5 above earlier game objects. TL:31 requests an object-order adjustment after video creation, although its `introVid_video` tag differs from V's exact `introVid` registration. That tag discrepancy is source uncertainty, not proof that the target should emulate a failure. P:75-76 substitutes native Fade Underlay. R:4163-4176 puts the opaque sprite backdrop in a ScreenGui DisplayOrder -1; R:2482-2495 puts event media in DisplayOrder 90. These are distinct GUI layers. Native underlay placement relative to those layers was not measured here, so the exported fade events do not prove that the sprite/video is dimmed like the original. Native note/HUD overlap also requires a measured layer order, not an assumption from the cue rectangle.

**Fix:** resolve source visible layering and actual intro start offset, then use an Aire game-surface composition with sprite/video/dim overlay under the intended native notes/HUD. Preserve global black edges, the fitted 16:9 canvas, converted-sheet audio synchronization and Stop cleanup. **Tests/proving:** capture pre-song through first playable notes, video end, pause/resume, seek and Stop at 1x; inspect actual visible receptor/media/dim layers for Lágrimas' final 1.18-second overlap. Prove blackSpr alpha 0.5 at opening and 0 at each source fade endpoint without darkening source-exempt HUD/title elements. Retain the documented silent source audio distinction.

### AIRE-08: Earlier focused evidence does not cover every original frame or whole-song lifecycle

**Severity: low. Status: evidence/wording correction, not a demonstrated packing failure.** Source XD:4-80 and SD:73-83 contain 77 intro frames, names intro0000 through intro0076. Current built M:1140-1227 exports all 77. Prior Detrás JSON at `build/aire-detras-del-palo-1.5.6-verification.json:1` records 74 distinct intro frame indices, 1-74, and an animation switch to singUP at 8226.379 ms. It also records only 4/5 singRIGHT and 7/8 singUP frames. Therefore HANDOFF:121's wording 'all 74 frames' means all 74 observed frame indices, not every source intro frame. At 9 FPS an uninterrupted 77-frame clip lasts 8555.556 ms, while the first player note is 8028.169014 ms. Missing observation of the final intro frames can follow interruption/sampling and does not prove missing assets.

Prior Reflejo JSON records 13/21 distinct jumpscare frame indices (not all clip frames), with all 8 directional frames seen for each direction, all 12 reflection and all four wave frames. Prior Lágrimas records only idle for its character during the opening check, so all four directional clips lack that live proof. All 567 notes and 16 packed frames passed static comparison here. Se Busca's two three-frame idles were observed, along with its one special/15 suffix cues. R:4077-4141's runtime frame/transition behavior needs frame-aware observation rather than equating event dispatch success to full animation coverage.

**Fix:** keep test receipts unchanged and qualify summary claims; distinguish exported frames, reachable frames before interruption, sampled visible frames, and required frames. **Tests/proving:** an isolated per-clip replay can verify frame coverage, while a source-faithful song replay must allow legitimate note/event interruptions. Add full-song 1x natural end/replay/Stop coverage for all four and capture source comparisons before closing TODO:15. This audit does not close it.

## Retained live evidence and limits

No live evidence was generated in this task. Existing records are JSON on a single physical line, all loader 1.5.6 at Normal/2x; current loader has the same inspected sprite implementation but a newer map adapter. They do not certify every 1.6.0 interaction.

| Evidence file (`build/`) | SHA-256 | Established scope |
| --- | --- | --- |
| `aire-detras-del-palo-1.5.6-verification.json:1` | `b1feebf7451f3dc0739bfc6d6df6976cb9dd71c83f5920577ec3e750ae5238d8` | Two specials, observed directions, 17 pages ready, Stop cleanup; intro frame coverage qualified in AIRE-08 |
| `aire-lagrimas-de-sangre-1.5.6-verification.json:1` | `e9d599961b6b379095942ad7b0407efdd8909dcfcbe8fc741f5d325530fffa1d` | Opening video/title/audio/readiness, four sprite pages, Stop; sprite directions outside observed interval |
| `aire-reflejo-1.5.6-verification.json:1` | `85e7461b22457c99413499d32b94c01f42e01a495a1a51ed1078790c74184fa4` | Five special names, directions, 18 pages, Stop; no ending fade proof |
| `aire-se-busca-1.5.6-verification.json:1` | `dbd7e50e688b229a8086c851271420735be9eb34046f73d7ced4cc07dfdc14d5` | One special plus 15 suffix changes, both idles, two pages, Stop |

HANDOFF:72-74 additionally documents 1.5.8 fitted-container/black-background resize checks for Lágrimas, with a desktop portrait capture and an unusable white Frost capture. HANDOFF:100 covers Reflejo's opening converted video on 1.5.7. These strengthen availability/layout evidence, not source camera/HUD/compositing fidelity. HANDOFF:114-124 explicitly limits its focused observations; TODO:12,15,18 retains unresolved layout, full-song sprite and media work.

Delivery check: all four charts, 21 declared animations, 205 atlas entries including intentionally unused entries, 189 selected unique frames, 41 sprite pages, 23 local animation/idle events, source callbacks and both video manifests were inspected. Confirmed omissions and candidate semantics are labeled separately. No imported source was executed; no source, test, config, key, git, deployment or live state was edited. The only output is this report.
