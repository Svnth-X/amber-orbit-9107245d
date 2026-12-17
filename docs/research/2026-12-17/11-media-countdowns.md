# Worker 11: media, countdowns and presentation clocks

Audit date: 2026-12-17. Requested baseline: ff46c7b, loader 1.6.0 / converter 1.8.10. This is a static/data audit of the working files; no checkout or Git mutation was performed. The working loader and `build/deployed-fnfmodtest_loader-1.6.0.luau` both hash to `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0`. All 14 manifests identify converter 1.8.10. Only this report was written. No imported scripts, imported binaries, converter entry points, test suites, Frost or Studio were executed. Inline Python used standard-library file/JSON/hash/PNG/Ogg parsing, with stdout-only results.

Paths below are repository-relative unless prefixed `EX/` or `ENG/`. `EX/` means `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`; `ENG/` means `C:/Users/Administrator/Desktop/Referencesandmods/Source Code Engines/`. References to supplied source text describe behavior encoded in that text, not an observed execution of the original game. The supplied engine source is supporting evidence, not proof of the binary version bundled with Yen.

## Coverage and method

All 14 manifests, 97 songs and 113 chart JSON files were parsed. The inventory is:

| Pack directory | Songs / charts | Video cue entries | Pack countdown | Song skip overrides |
|---|---:|---:|---|---:|
| AireMuertoImport | 4 / 4 | 2 | yes | 4 |
| BwesweesImport | 1 / 1 | 0 | no | 0 |
| FrenemyImport | 14 / 20 | 6 | yes | 4 |
| GameoverseImport | 1 / 1 | 1 | yes | 1 |
| ImportedMod | 8 / 8 | 0 | yes | 0 |
| KoraImport | 4 / 4 | 0 | yes | 0 |
| MesmerizedImport | 1 / 1 | 0 | no | 0 |
| MikuImport | 1 / 1 | 1 | no | 1 |
| NocturnalImport | 1 / 1 | 0 | no | 0 |
| OtherfloorImport | 6 / 6 | 1 | yes | 1 |
| PibbyImport | 1 / 3 | 3 | yes | 1 |
| SimpgirlImport | 5 / 5 | 0 | yes | 0 |
| YenImport | 17 / 25 | 6 | yes | 6 |
| YermanImport | 33 / 33 | 9 | yes | 11 |

The 29 video entries resolve to 24 distinct converted clips: 10 pre-roll entries / seven distinct pre-roll clips, and 19 song-time entries / 17 distinct song-time clips. The same pass counted 242 image cues and six sound cues. There are 235 difficulty audio bindings. Effective countdown selection is 74 custom, 36 skipped and three native chart routes; 29 is the song-level skip count, not the chart count.

Source paths were resolved using each manifest's `provenance.sourcePack` and `files[].path`; ImportedMod uses the local supplied `FNFModTest (Uses Codename Engine)` folder, and Kora's provenance root is `EX/Vs Kora/assets`. SHA-256 comparisons matched **24/24 inventoried source MP4 files and 256/256 inventoried source audio files** against manifest provenance. This confirms those source bytes; it does not independently verify every converted audio sample or every omitted/unreferenced source asset. All 29 skip overrides resolved to a unique inventoried original script containing the literal countdown skip, with zero unresolved cases. Examples: Aire `AIREMUERTOHOTFIX/mods/AIRE MUERTO/scripts/camGameWhite.lua:9`; Gameoverse `bin/mods/GameOverse/data/game-guardians/countdown.lua:2`; Yerman `mods/stages/cgbg.hx:14`; converter mapping `converters/codename_to_afn.py:1737` and application `:1867`.

All 24 cutscene JSONs, 991 referenced PNG pages and 24 Ogg files exist. Every PNG has valid checked chunk CRCs and a decompressible IDAT stream of the expected RGB scanline length. Every page is 1024×864, matching the declared 2×3 grid of 512×288 cells; no page exceeds 1024 in either dimension. All 24 clips use 15 FPS, totaling 5,893 declared frames. These checks establish container/data consistency, not successful client decoding or pixel parity with original video frames.

All four Aire presentations were checked for page/rect/index bounds: 41 RGBA pages, 189 packed frames, 21 animation definitions, zero out-of-page crops or out-of-range animation indices. Breakdown: Detrás 17/98/6, Lágrimas 4/16/5, Reflejo 18/69/8, Se Busca 2/6/2 (pages/frames/animations). Alpha presence is confirmed by PNG color type 6; pixel-by-pixel alpha reconstruction was not performed. `sprite_frames.py:48` creates transparent RGBA canvases, `:53` retains source alpha, `:57` restores trim offsets, `:60` copies without a second alpha mask. `stage_scenes.py:160` validates crops and `:174` restores frame canvases. This avoids claiming the opaque RGB video path and transparent sprite path are equivalent.

Parsed chart events include 18 Frenemy credit triggers across 18 chart routes and 57 subtitle operations (42 nonempty / 15 clear), grouped into 56 event timestamps. Native subtitle rendering was not executed. There are 14 song credit records and 15 staged Frenemy paper PNGs in the previously recorded conversion evidence (`HANDOFF.md:178`).

## Clock contract observed in code

`runtime/fnfmodtest_loader.luau:2250` prefers native `songPlayer.timePosition + Conductor.Offset` after the clock starts, falling back to conductor/song elapsed values. `:2994` translates fallback pre-roll cues into negative song time; ordinary song cues use `[start,end)` and stay inactive before song zero. Converted media samples `floor(elapsedMs*fps/1000)` and clamps to the final frame (`:3028`). Song-time sound/video audio respects native pause, uses cue rate × requested song rate, and seeks if drift exceeds 160 ms (`:3005`, `:3055`). Frame progression follows the supplied song clock; audio is an independently synchronized player.

The selected converted pre-roll instead runs **before** native Start (`:7348`, `:7373`, `:7414`). It uses an `AudioPlayer.TimePosition` clock (`:4024`), fixed volume 0.48 (`:3634`), and exits on audio Ended, declared clip/frame end, Skip, Stop, or duration+5 seconds wall time (`:4030`). It does not use the song-rate/pause handler. Current pre-roll cues have no explicit rate/mute/volume override, so ignoring such overrides is presently a latent schema limitation, not ten demonstrated bad cues. Do not impose song-rate scaling on pre-roll without deciding that product contract explicitly.

Song-time interval sampling naturally handles seek into/out of a cue; one-shot local event dispatch does not reconstruct history on backward seek (`:5627`). Stop teardown marks the context dead (`:5708`), restores registry countdown selection (`:5839`), destroys owned countdown assets (`:5857`) and clears pilot media (`:3605`). Those source paths and old observations do not prove every failure/replay combination on this snapshot.

## Findings

### MEDIA-01, High: Morado preserves the slow duration but drops the 0.9× media rate

**Affected:** one cue / one clip / one chart, Yerman `morado/normal`.

**Original:** `EX/yerman/mods/stages/idiobg.hx:38` sets `video.bitmap.rate = 0.9` on format; `:58` loads `morado_cutscene.mp4`; `:80` plays on song start. Its end callback reveals notes/UI at `:47`.

**Conversion/runtime:** `converters/yerman_effects.py:343` emits a 9,213 ms cue with a comment acknowledging 0.9×, but no `rate`. The helper at `:188` only copies explicit extras. `build/rehearsal-packs/YermanImport/manifest.json:4639` consequently references the clip without a rate. Runtime defaults rate to 1 (`runtime/fnfmodtest_loader.luau:841`) and advances frames/audio by that value (`:3028`, `:3059`).

**Semantics/evidence:** the converted clip duration is 8,291.534 ms; its Ogg endpoint is 8,291.542 ms. At 0.9× the duration is approximately 9,212.816 ms, agreeing with the 9,213 ms cue. Current code reaches the last frame about 921 ms early and holds it while the end-related reveal remains scheduled for 9,213 ms. This is a static, numeric mismatch, not a live observation.

**Fix and verification:** emit `rate=0.9` with the cue and retain the independently reviewed reveal time. Automated: assert the manifest rate, sample quarter/mid/end frames and sound target positions at song rates 0.5/1/2, then backward seek and pause/resume. Live: record moving frames and audio at approximately 4.6/8.3/9.21 seconds, verify no early final-frame hold, then replay and Stop during the clip. Do not treat an already-silent source track as audio loss.

### MEDIA-02, High: Mens Finale fire starts at the reveal and loses source looping and opacity

**Affected:** one fire cue / one clip on `mens-finale/buck`; the alternate Buck-2 chart contains no fire cue.

**Original:** `EX/yen/assets/shared/data/mens-finale/script.hx:278` constructs and plays `new VideoSprite(Paths.video('fire'), true, false, true)` at `amakunai`, initially alpha zero (`:285`). `yen` later tweens the already-running video to 0.5 over ten seconds (`:318`); `oo` hides it (`:320`). The supplied `ENG/P-Slice-master/source/objects/VideoSprite.hx:36` names the fourth parameter `shouldLoop` and `:85` sets input repeat. That source supports the loop interpretation but is not a binary-version match certificate.

**Conversion/runtime:** `converters/yen_effects.py:280` creates the fire cue at `yen`, with neither loop nor opacity/fade metadata. Its emitted interval is 88,491.620–155,530.726 ms (`build/rehearsal-packs/YenImport/manifest.json:2518`). Runtime `:3029` wraps only when `cue.loop` is true and otherwise clamps at clip end; the converted-video branch at `:3025` also does not apply cue opacity/fade metadata to its page labels.

**Semantics/evidence:** fire is 15,103.129 ms long, while its cue lasts 67,039.106 ms. It therefore advances once, then holds a frame for approximately **51,935.977 ms**. It also restarts the media phase at the reveal instead of exposing the source's already-running loop, and displays opaque footage rather than the source's fade to half opacity. Pause handling exists in original `script.hx:254` and runtime `:3061`; that does not repair loop phase or alpha.

**Fix and verification:** represent source playback origin separately from visible interval, loop phase from the original `amakunai` time, and apply alpha/fades to converted page labels. Merely setting `loop=true` at the current start fixes freezing but leaves source phase wrong. Automated: sample before reveal, during the ten-second reveal, beyond two loop periods, at `oo`, and after backward seek; assert page alpha and modulo position. Live: observe two actual loop wraps, half-opacity composition and pause/resume before/after `oo`; replay and Stop with no retained Sound/GUI. Validate the exact bundled engine constructor before claiming perfect original-loop parity.

### MEDIA-03, Medium: Mens Finale is truncated at a note-reveal event rather than the clip's end

**Affected:** two cues sharing `mens.mp4`, `mens-finale/buck` and `/buck-2`.

**Original:** `EX/yen/assets/shared/data/mens-finale/script.hx:339` starts `mens`; `:350` handles `notedetekita` by restoring notes and other objects, without stopping or destroying the video. `:346`–`:348` deliberately inserts video behind the note group.

**Conversion/runtime:** `converters/yen_effects.py:293` shortens `mens_cue['end']` at `notedetekita`. Both emitted intervals are 111,620.112–131,396.648 ms (`YenImport/manifest.json:2243`, `:2525`). Runtime `:2997` hides at that boundary and `:3072` stops its sound.

**Semantics/evidence:** the clip is 22,649.984 ms / 340 frames, but each cue lasts 19,776.536 ms: **2,873.448 ms is excluded per cue**. The data should permit the video to continue behind the revealed notes unless a different original callback establishes a stop. The source handler reviewed here does not establish one. This is not evidence of missing source audio: the historical audio audit labels this source soundtrack silent.

**Fix and verification:** keep note visibility and clip lifetime independent; end at the real video completion or an explicit reviewed source stop. Automated: check frames/audio-active state immediately before/at/after 131,396.648 ms and through 134,270.096 ms on both routes, including seek. Live: view the final three seconds behind the notes on both difficulties, then verify natural completion, replay and cleanup.

### MEDIA-04, Medium: two explicit subtitle clears are omitted on each Mens Finale difficulty

**Affected:** four missing clear operations across two charts; two subtitle passages per chart.

**Original:** `EX/yen/assets/shared/data/mens-finale/script.hx:300` clears the caption on `amakunaicancel`; `:349` clears it on `start mens video`. Source charts place these at 1,340.782 ms and 111,620.112 ms. They follow text at 335.196 ms and 110,279.330 ms respectively. `:317` supplies a third clear (`katenaittecancel`), which the converter does retain.

**Conversion/runtime:** `converters/yen_effects.py:266` emits only fades for `amakunaicancel`; `:289` emits only the video for `start mens video`. The parsed built charts each contain just four subtitle operations: text/text/clear/text. The native subtitle route is serialized through `song.events`, not the loader's `showCenterText`; the latter must not be cited as proof of native subtitle behavior.

**Semantics:** source-defined text lifetimes are lost at these two exact boundaries. Whether this manifests as stale text or a different automatic timeout depends on the native subtitle handler; that handler was not executed here, so an indefinite on-screen caption is not claimed. English text is selected by the converter while original `script.hx:279`, `:315`, `:337` has a language branch; locale parity remains unverified.

**Fix and verification:** emit explicit empty `Afternight Subtitles` operations at both source clears. Automated: assert all six ordered operations per chart, including exact-time ordering with the video event and seek-state reconstruction. Live: capture text disappearance at 1.341 s and 111.620 s, pause across each clear, then retry/Stop and start a song without captions. Separately compare supported locale selection.

### MEDIA-05, Medium: decode/readiness failure does not activate custom-countdown fallback

**Affected:** the shared custom-countdown installer, reachable on **74 chart routes** from ten pack defaults. Actual failed loads were not injected in this audit.

**Original/default context:** the copied source countdown sounds and art define required steps. Static Psych mapping correctly preserves sound-only beat three followed by Ready/Set/Go (`converters/codename_to_afn.py:1771`, `:1845`); source skips are grounded in all 29 scripts above. The local Codename source explicitly calls four sound files at `FNFModTest (Uses Codename Engine)/songs/countdownStuff.hx:39`–`:48`.

**Runtime:** `runtime/fnfmodtest_loader.luau:6593` ignores a `PreloadAsync` exception, `:6597` starts a three-second readiness poll, `:6627` reports loaded counts, then `:6633` installs and returns true even when zero or only some required images/sounds loaded. Native fallback at `:7196` executes only when installation returned false. Thus path-resolution errors fall back, while decode/timeouts can install a partial countdown despite native assets already being prepared.

**Fix and verification:** require all expected images and four sounds to be ready, return a specific decode/timeout/cancel error, destroy owned partial resources, then use the prepared native entry or abort if native is unavailable. Automated: distinguish missing file, getcustomasset failure, preload exception, delayed decode, timeout and cancellation; assert registry restoration and native-cache preservation on replay. Live: corrupt one temporary countdown image and one sound in isolated copied assets, verify native fallback rather than blank beats, and restore those copies; switch Kora → Mesmerized → Kora and Stop during preparation. This audit did not alter assets or run that experiment.

### MEDIA-06, Medium: converted cue readiness can silently degrade, and the stated timeout excludes the blocking preload call

**Affected:** all 29 cue instances / 24 clips; the stage readiness mechanism also handles the 242 image and six sound cue entries. This is a shared failure-path defect, not 277 observed failures.

**Original/conversion:** original video references such as `EX/yerman/mods/stages/idiobg.hx:58` and `EX/yen/assets/shared/data/mens-finale/script.hx:344` are staged by `converters/codename_to_afn.py:1684` into page+audio manifests; conversion failures abort at `:1719`. Artifact presence therefore says nothing about live decode readiness.

**Runtime:** `runtime/fnfmodtest_loader.luau:3336` suppresses preload exceptions; only afterward does `:3340` start a six-second readiness deadline. Timeouts only reduce reported loaded counts (`:3389`); they do not increase `cuesFailed`, show the pilot-style failure notice, or suppress an unready cue. A failed `loadPilotAsset` for clip audio at `:3229` can leave `audio=nil` while the cue is still accepted at `:3248` and omitted entirely from expected sound counts. An audible clip can consequently play silently without a cue failure. Separately, the pre-roll (`:3862`) and countdown (`:6593`) readiness timers also begin after synchronous preload returns: their five-/three-second polls do not bound the complete operation.

**Fix and verification:** distinguish expected, resolved and decoded audio/page counts; require declared audio even for a silent clock track or report explicit visual-only degradation. Put a cancellable whole-operation budget around preloading, report individual failures, and choose a defined skip/fallback behavior. Automated: stalled preload, thrown preload, missing audio URI, partial page readiness, Stop during wait and replay after failure must all terminate with truthful counts and no retained resources. Live: inject one missing page and one missing audible track into temporary copies, confirm clear error/fallback and bounded time to song or selector. Existing Game Guardians failed-page evidence (`HANDOFF.md:193`) covers the pilot route in memory only and does not close this stage-cue path.

### MEDIA-07, Medium: Codename's six-phase animated countdown is reduced to four static steps

**Affected:** ImportedMod's one countdown presentation across eight charts.

**Original:** local `FNFModTest (Uses Codename Engine)/songs/countdownStuff.hx:2` sets `introLength=6`; `:26` cancels stock countdown presentation and handles counters 0–5: entrance at 0, animated three/two/one/go at 1–4, and background/performer exit at 5 (`:35`–`:51`). It also inserts a menu background at `:19`–`:23`.

**Conversion/runtime:** `converters/codename_to_afn.py:3235` copies atlas/sounds, remaps prefixes and builds static steps. `:3248` deliberately selects later `go0005` to avoid displaying the preceding “1” pose. The emitted note at `build/rehearsal-packs/ImportedMod/manifest.json:2809` correctly calls this a presentation through Afternight's steps. Runtime static-step installation is at `runtime/fnfmodtest_loader.luau:6534`.

**Semantics:** audio/art staging is present, but the source six-phase duration, per-step animation and entrance/exit/background choreography are not preserved by four static snapshots. This is a known approximation, not missing countdown media or proof that notes start at the wrong beat.

**Fix and verification:** either retain this explicit approximation in fidelity status or add a declarative six-phase countdown before native song zero with independent animated source frames. Automated: source counters 0–5, durations in beat units, all frame indices, sound offsets and exact song-zero handoff. Live: compare source/converted countdown side by side at 1× and 2×, including a slow machine's preload and Stop/replay. Existing Kora Ready/Set/Go evidence does not verify this different countdown.

### MEDIA-08, Medium: Frenemy credit lifetime is wall-clock based and cannot reconstruct seek state

**Affected:** 18 triggers on 18 chart routes; 14 song metadata records. One trigger (`shatan/normal`) is flipped. No `creditsMC` trigger was found in the parsed current charts; its wall-clock helper is reachable code, not an additional affected cue count.

**Original/conversion:** `EX/frenemy update possibly/custom_events/Frenemy Song Credit.lua:123` starts entrance tweens and `:125` a seven-second source timer; `:138` starts the exit. `converters/codename_to_afn.py:1666` reads credit tables as data and `:2876` attaches per-song paper/lines. The source does not justify changing a seven-second timer into seven song seconds at all playback rates; rate scaling requires an explicit contract decision.

**Runtime:** `runtime/fnfmodtest_loader.luau:5111` uses a one-second TweenService entrance, `:5117` wall-time delay seven, and `:5126` another wall-time destruction. These are not bound to native paused state or song-clock seek. `schedulerLoop` at `:5628` advances a monotonic local event index, so rewinding across a credit trigger does not dispatch it again, and seeking forward late can start a full fresh card rather than reconstructing elapsed card state.

**Semantics:** song-time video pause/seek support must not be generalized to credits. Stop checks and one ordinary Shelixir card observation establish neither paused-card lifetime nor backward-seek replay. A cleanup ownership hazard also exists within one context: an old card's delayed callback accesses current `ctx.creditConnection` (`:5130`), so a replacement card created before that callback runs could lose its newer connection. Current charts have one credit event each; replacement requires a repeated dispatch or other caller and is not counted as 18 observed failures.

**Fix and verification:** decide whether source-time or song-time timers are required, suspend consistently on pause, reconstruct state on seek, and have delayed callbacks disconnect only their captured connection with a generation check. Automated: pause for more than eight wall seconds during entrance/hold/exit; seek backward and forward around a trigger; replace the card before the old deadline and run old callbacks; verify the new card remains connected. Live: pause/replay Shelixir and Stop with paper mid-motion; start a no-credit song and verify no late text/card. Preserve `shelixirr` N/A as missing original table entries (`HANDOFF.md:180`), not failed table import.

### MEDIA-09, Low: pre-roll duration can end on the shorter audio stream

**Affected:** measurable on retry's three pre-roll entries and ahuro's one entry; the same boundary policy is shared by ten pre-roll entries. Large current audiovisual loss was not established.

**Original/conversion:** `converters/cutscene_convert.py:79` chooses the maximum video/audio/container duration, `:149` extends the last frame to that duration, but `:156` extracts an existing audio stream without padding it to the chosen duration. Only no-audio clips get generated full-length silence (`:182`). Source file bytes for these clips matched provenance; `stage_scenes.py:384` fixes retry to 3,200 ms and `yen_effects.py:505` fixes ahuro to 2,883 ms.

**Runtime/data:** `runtime/fnfmodtest_loader.luau:3662` sets ended on audio Ended, and `:4030` accepts that independently of duration. Ogg page endpoint parsing (last valid granule / Vorbis sample rate) gives retry **3,157.000 ms vs clip 3,200.000 ms**, ahuro **2,879.979 vs 2,883.317 ms**. The next final-frame update jumps to declared duration and immediately clears the intro, so it does not hold the missing tail. Decoder behavior may affect exact observed Ended timing; that was not measured live.

**Fix and verification:** pad the clock audio to declared duration, or use a monotonic fallback clock for the final video tail. Define how early genuine audio failure differs from natural end. Automated: source audio 43 ms and 1 second shorter than video, audio longer than video, no audio, Skip and Stop; verify declared video duration and no hang. Live: measure Pibby pre-roll elapsed time and last-frame dwell before native song zero, then skip and replay. Treat the current 43 ms gap as a small boundary mismatch, not proof of lost audible content.

### MEDIA-10, Informational: converted media is present; silent source and intended mute must stay separate from failures

**Affected inventory:** all 24 clips / 29 entries; video conversion deliberately samples at 15 FPS / 512×288, while sprite animation definitions preserve individual source FPS (including Reflejo idle at 0 FPS). `converters/cutscene_convert.py:112` scales with preserved aspect ratio and black padding, `:115` forces RGB, and `:247` makes opaque sheets. `runtime/fnfmodtest_loader.luau:3222` crops cells and `:3223` fits them unless stretch is explicit. `sprite_frames.py:34` retains animation FPS and `:41` caps sprite-cell size at 512. These are different fidelity contracts; no transparent video was established in the supplied MP4s.

**Audio evidence:** `build/video-audio-audit.json:2` contains 24 earlier source/converted volume comparisons. `HANDOFF.md:173` summarizes seven audible tracks, twelve silent source audio streams and five sources without audio; it records no lost audible source tracks. This audit rechecked source hashes and Ogg structure/endpoints, not loudness or listening. Yuh's explicit mute is original `EX/yerman/mods/stages/fuegobg.lua:46`, retained by the manifest (`YermanImport/manifest.json:6285`) and runtime `:3057`. Its audible source bytes must not be treated as a bug when the cue intentionally sets volume zero. Conversely, MEDIA-06 describes a possible missing runtime Sound for an audible source and must not be excused using silent-source counts.

**Method/follow-up:** 991 pages passed CRC/decompression/header checks, but original frame-rate metadata and every frame's perceptual crop/alpha were not compared; 15 FPS is a known resampling choice, not verified native FPS parity. Automated follow-up should compare exact selected original frame timestamps, letterboxing, first/last frames, transparent sprite crop placement and audio-channel content; preserve a separate status for audible, source-silent, no-stream, source-muted and decode-failed. Live follow-up must check actual visible page readiness and measured audio position/loudness, rather than file existence or IsLoaded alone. There is no basis here to reintroduce native MP4 playback: `HANDOFF.md:313` records the old custom-asset limitation and `:74` explicitly says converted-sheet observations do not establish native MP4 support. Current raw fallback remains at loader `:3262` and failure accounting at `:3075`; **zero current video cues lack a converted cutscene reference**.

## Verification boundary and remaining playback matrix

No new playback, screenshot, test-suite result or acoustic observation is claimed. Existing fixtures were read, not rerun: `tests/test_loader_runtime.py:21` countdown precedence; `:41` native recovery/cache; `:97` zero/pause/seek/end for converted audio; `:395` song clock. `tests/test_event_runtime_ports.py:534` checks warmed playback labels, and `:656` sound seek/pause/loop/cleanup. `tests/test_cutscene_convert.py:108` checks duration fallback/audio preservation and `:235` generated silence. Their existence is useful coverage evidence, not a fresh pass or proof they cover the defects above.

Historical named live evidence is bounded by version and interval:

- Loader 1.5.1: Pibby pre-roll, Shelixir and Bl3h video/audio boundaries, Kora custom countdown, Mesmerized fallback, and one Shelixir card (`HANDOFF.md:168`–`:176`).
- Loader 1.5.2: native cache recovery, Kora → Mesmerized switch and Stop (`HANDOFF.md:157`–`:164`).
- Loader 1.5.7: focused Aire media/animation observations, including sheets/readiness and four Stops (`HANDOFF.md:112`–`:124`, `TODO.md:15`). These are not full-song directional/media coverage for all Aire assets.
- Loader 1.4.1: Game Guardians pilot natural end and Stop, with 16 ready pages (`HANDOFF.md:207`); earlier Studio pilot Skip/replay/failure evidence is a different player (`:189`–`:194`).
- Loader 1.6.0: six focused map playback/Stops and other map checks (`HANDOFF.md:12`–`:16`) do not expand to all media clips or credit/subtitle pause/seek behavior. Old retained MP4 errors are not evidence that this snapshot's converted cues failed.

The remaining matrix must name **clip + chart + loader hash + time interval**. For each of the 24 clips, record first/last visible frame, all-page readiness, source-muted/silent/audible class, audible-track position/loudness where applicable, natural completion, replay and Stop. For ten pre-roll entries add Skip, early media failure, held/missing audio clock and clean song-zero handoff. For 19 song-time entries add negative countdown time, seek before/into/past cue, pause/resume, 0.5×/1×/2× and overlapping video layers. Prioritize Morado and both Mens Finale charts. For 18 credit triggers and 57 serialized subtitle operations add source clear boundaries, pause, backward seek and a subsequent song with no text. For countdowns cover all ten pack defaults, song override precedence, all 29 source skip bindings and the three native routes, plus MEDIA-05 failures. Verify cleanup after each case: no owned media GUI, Sound/AudioPlayer/Wire, countdown folder, stale registry value or late delayed callback. `TODO.md:18`, `:20`, `:23` correctly keep per-clip playback and failure coverage open.

Readiness conclusion: **artifact and provenance coverage is broad, but source-time fidelity is incomplete and all-playback readiness is not established**. MEDIA-01/02 are the clearest media corrections; MEDIA-03/04 require source event-boundary repairs; MEDIA-05/06 require truthful readiness/failure behavior before a blanket preload claim.
