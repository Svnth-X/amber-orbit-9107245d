# Yerman audit, worker 05/15

Baseline: `ff46c7b1b6ee3674ee8372ef5c197ed8dc6c12c0`, loader 1.6.0, converter 1.8.10. Research date: 2026-12-17.

This is a static comparison against the actual supplied originals. No imported Lua, HScript, Haxe or binary was executed. No live client, Frost or Studio was used. Only this report was written. Test and live plans below are proposed work, not passing results.

## Evidence and scope

Path abbreviations in this report:

- `O/`: `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/yerman/`. Most source references start at `O/mods/`.
- `B/`: `build/rehearsal-packs/YermanImport/`.
- `Y`: `converters/yerman_effects.py`.
- `C`: `converters/codename_to_afn.py`.
- `S`: `converters/stage_scenes.py`.
- `R`: `runtime/fnfmodtest_loader.luau`.
- `I`: `build/StageMaps/index.json` and its exported copy `build/map-upgrade-1.6.0/StageMaps/index.json`.

References use `file:line`; a following description can cover a longer function. Compact built charts each occupy line 1, so their JSON paths and cue times identify the relevant data. The manifest and import report provide readable source-event inventories. Original scripts are evidence, never executable import instructions.

Read `HANDOFF.md` and `TODO.md`, including the 1.5.8 Yuh completion fix and 1.6.0 map changes. The working loader and archived deployed 1.6.0 loader both hash to `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0`.

Read-only data checks performed with standard Python JSON/hash handling, without importing converter modules:

- 33 songs, each with one Normal difficulty. All 33 original chart hashes and 33 built chart hashes match their manifest entries.
- All source and built note rows compare exactly, including optional note-type strings and sustains.
- All 65 built song-audio entries match both their manifest hashes and the corresponding original song files. There is no demonstrated missing instrumental/vocal stem in this pack.
- All 91 inventoried scripts match their originals and have `imported=false`. All 412 manifest provenance-file hashes match the supplied originals.
- The manifest explicitly reports six source chart folders without matching song audio: backwoods, boyard, faster, mamacita, pour and punkett-song. The shipped audit population remains the 33 songs below. These skips are reported limitations, not evidence that audio was deleted during conversion.

The native Afternight event implementation is outside the reviewed loader source. Assertions about native handler internals are limited to retained project evidence and the completion wrapper's observable assumptions. Findings that depend on native cancellation, easing or equal-time ordering are marked as risks or verification obligations rather than newly observed playback failures.

## Findings

### YERMAN-01, High, known partial port: HUD endpoints leave the note camera visible

**Source:** `O/mods/custom_events/HUD bye bye.lua:1` tweens `camHUD.alpha` to the numeric first argument over the second argument using `quadIn`. This camera includes notes/receptors, not just health/score widgets.

**Implementation:** `Y:404` sends alpha 0/1 to `Afternight HUD Fade`; fractional alpha goes to `Afternight Game Alpha`. `R:2287` delegates native events; `R:2160` only schedules `pfnEvents` locally, so it supplies no second receptor-alpha operation for these native chart cues. `HANDOFF.md:28` and `TODO.md:38` already identify the target mismatch. Do not label it a regression introduced in 1.6.0.

**Affected:** 26 `HUD bye bye` cues across 12am, adspace, chromokopia, contrast, crypwalk, devilkid, dogshi, kidnplay, mono, nova, verbalase and yuno, all Normal. There are 25 endpoint cues and Verbalase's fractional cue at 64000 ms. Examples: 12am 0 -> 0 then 19591.837 -> 1 over 2 s; Crypwalk 78805.970 -> 0 and 87761.194 -> 1 over 1 s; Verbalase 27600 -> 0, 28400 -> 1, 64000 -> .3, 66800 -> 1.

**Semantics/fix:** Introduce one reviewed camera-alpha operation that consistently affects native HUD plus both note/receptor banks, preserving fractional alpha, duration, easing and cancellation ownership. Do not hide the 3D stage or avatars. Keep camera-wide alpha independent of initial opponent-only lane hiding. Restore prior alpha on Stop and song switch.

**Test/live plan:** Model 0, .3 and 1, interruption and replay, with distinct pre-existing left/right receptor alpha. Sample each bank, note bodies and native HUD at cue start/mid/end. Reuse the retained passing Verbalase .3 result as regression evidence, while checking the later 66800 ms restore actually restores receptors. No new live result was obtained here.

### YERMAN-02, High, known partial port: Yuh lacks its initial player-only hide and reveals too many targets

**Source:** `O/mods/stages/fuegobg.lua:26` sets only `game.playerStrums` alpha to 0 before song start. At `:66`, `fadeHUD` reveals only those strums with `sineOut`, duration two current beats. It does not reveal the native HUD or all note banks. The muted video starts at song zero (`:46`, `:55`).

**Implementation:** `Y:501` exports `Afternight Game Fade(true, two beats)` without the initial player-only hide. `B/Charts/yuh.normal.json:1`, `song.events` at 8333.333 ms, contains duration .88889 s. `R:2160`/`:2287` provide no reviewed player-only preparation or reveal adapter. `TODO.md:38` already tracks this.

**Fix:** Add explicit initial player-receptor alpha and a side-scoped tween, separate from `HUD bye bye` camera alpha and `hideOpponent`. Use the actual current beat duration; preserve native HUD visibility.

**Test/live plan:** At 0, 8.333, 8.778 and 9.222 s verify player receptors 0 -> intermediate -> 1, unchanged HUD, and independently hidden opponent lanes. Stop during reveal, replay and switch to a normal song. Preserve the 1.5.8 camera completion reset.

### YERMAN-03, Medium, confirmed semantic mismatch: testZoom persists defaults that the source never changes

**Source:** `O/mods/stages/fuegobg.lua:98` cancels rendered camera-zoom tweens, disables `camZooming`, tweens rendered game zoom to .6525 over one quarter beat with `cubeOut`, then re-enables `camZooming`. The HUD target is **current rendered** HUD zoom + .6525/50. Neither camera default is assigned. `killTest` at `:115` cancels those rendered tweens.

**Implementation:** `Y:513` emits native `Codename Camera Zoom` with tween/default-changing mode true for both cameras and precomputes HUD targets from a fixed 1.0 accumulator. `Y:519` consumes `killTest` without cancellation. `R:2431` explicitly wraps native `.defaultZoom` tween creation, corroborating the distinction between default and rendered zoom. `HANDOFF.md:69` records game/HUD **defaults** 1.0875/1.4437 after the later cues; that observation verifies delivery, not the source's transient semantics.

**Affected:** Yuh Normal, 34 testZoom cues from 56888.889 to 68777.778 ms, then killTest at 69333.333 ms. The source game default should retain the prior .625 unless another source rule changes it. In stage-relative units this is 1.041667, not 1.0875. The prior zoomIn reset itself is resolved and must remain.

**Fix:** Implement a reviewed rendered-zoom tween distinct from default-zoom changes. Read HUD rendered zoom at delivery, cancel owned overlapping rendered tweens, and reproduce the temporary `camZooming` state with completion/teardown ownership. Treat killTest as cancellation, even though its chart placement is after the last nominal quarter-beat tween has completed.

**Test/live plan:** Start with default .625 and rendered zoom offset by a bop; assert unchanged default through all 34 cues, dynamic HUD start values, quarter-beat duration, overlap cancellation, enable restoration and killTest. Record both camera fields at 1x/2x, including between cues and after 69.333 s. Do not replace these assertions with final-target-only checks.

### YERMAN-04, Medium, verification risk plus confirmed approximation: 12am's chained zoom is encoded as independent native events

**Source:** `O/mods/stages/12am.hx:30` prepares black and rendered zoom .15 before song start. `:34` starts a 10 s cubeInOut tween to default + .1, and creates the return tween from its completion callback. Default remains .3. It also forces the camera and interpolates its vertical position for 10 s.

**Implementation:** `Y:285` exports reveal, immediate `Set Camera Zoom(.5)` and a default-changing native tween at exactly 0 ms, then schedules the return at exactly 10000 ms. At 98 BPM, `steps_for` (`Y:142`) rounds 10 s to 65 steps, equivalent to 9.94898 song seconds. The 0 ms group and native delivery expose ordering sensitivity; no source-equivalent completion chain joins these two cues. The vertical motion/forced-camera setup is absent. `B/Charts/12am.normal.json:1` contains those exact groups. `R:2431` supplies completion handling only when optional parameter 9 exists; the 12am cues have no such parameter. `HANDOFF.md:104` verifies the opening target/return through 23.031 s, not every frame or the source camera path.

**Affected later relative deltas:** 78367.347 ms add .1 -> default .4 (ratio 1.333333), 97959.184 ms sub .1 -> .3 (ratio 1). These targets are correct after the opening settles. They are not the Contrast transient case.

**Fix:** Preserve native delivery where safe, but encode start state before a chained rendered-only zoom or use one owned source timeline. Keep seconds without integer-step rounding for absolute-duration source tweens. Apply default changes only for the later relative events. Add the 400 source-pixel vertical intro movement using the existing 3D camera-unit policy if required.

**Test/live plan:** Exercise reversed equal-time delivery of instant zoom and tween, natural completion, replay and Stop at 9.99/10/10.01 s; compare curves, defaults and timing at 1x/2x. Then cover 78.367/97.959 s with an active bop. This is an ordering candidate, not a newly observed stuck-zoom failure.

### YERMAN-05, Medium, confirmed incomplete adaptation: Bl3h's jump loses animation-driven timing and motion

**Source:** `O/mods/stages/josee.hx:101` zooms to default + .1 over .5 s, forces camera position, stuns Dad and plays crouch. `:77` starts jump/doThing when the crouch animation finishes. `:120` returns zoom over .2 s, moves Dad over .35 s, changes camera offsets, applies `-alt` idle/sing animations, and releases stun/forced camera on motion completion. `O/mods/characters/joseeSpr.json:20` declares the crouch at 15 fps and `:42` declares idle-alt.

**Implementation:** `Y:524` schedules the return at fixed +500 ms and releases camera at +850 ms. It does not port crouch, jump, displacement, offsets, stun or alternate suffix. At 103 BPM its .5/.2 s durations round to 3/1 steps, approximately .436893/.145631 s. `B/Charts/bl3h.normal.json:1` has the jump at 67718.447 and return at 68218.447 ms. `R:4534` has a generic alternate-idle mechanism but this cue does not invoke it; `R:4428` has no Josee jump callback.

**Fix:** Keep 3D avatars under the accepted policy. Implement a source-reviewed 3D movement/animation adaptation if compatible tracks exist; otherwise explicitly report those omitted subeffects. Derive the return trigger from a reviewed animation duration/completion contract rather than assuming the first zoom's duration is the crouch duration. Preserve seconds.

**Test/live plan:** Around 67.718 s record pose/position/offset/zoom/stun and suffix, stop during crouch and displacement, and replay. Existing circular zoom endpoint evidence (`HANDOFF.md:106`) remains valid but does not establish jump choreography.

### YERMAN-06, Medium, confirmed coverage gap: source per-frame zoom/default ownership is only sampled at section boundaries

**Source:** `O/mods/data/contrast/contrast.lua:7` overwrites default zoom every update (.75 player/.55 opponent). Similar direct assignments occur in `data/devilkid/devilkid.lua:7`, `stages/secter0.lua:32`, `stages/wingzbg.lua:37`, `stages/izzybg.lua:140`. Slitherman (`stages/slitherbg.hx:142`) instead tweens **defaultCamZoom only** over .7 s on target changes.

**Implementation:** `Y:56`, `:248`, `:257`, `:275` generate section-edge `Set Camera Zoom`/`Codename Camera Zoom`, not a continuing default-only rule. `Y:300` additionally ports Dogshi rendered zoom tweens using default-changing cues while its source stage keeps overwriting default .6/.75 every frame. `R:2287` delegates those cues and has no Yerman per-frame zoom rule. Thus source ownership during a tween/other write is not faithfully represented; rendered snap consequences require native verification.

**Affected imported songs:** contrast, devilkid, dogshi, interesting, wingz, adspace, chromokopia, izzy-song and slitherman. Other hashes in SECTION_ZOOM_SET refer to stages not used by this shipped song set and do not create additional affected songs by themselves.

**Contrast disposition:** The .25 subtraction at 78818.182 ms is overwritten by the next source update. The empty add amount at 95590.909 ms is invalid source arithmetic. `Y:414` correctly refuses to persist either; `C:2837` explains why. Do not implement a sustained subtraction or invent a value for the empty amount.

**Fix:** Separate default zoom, rendered zoom and automatic beat-zoom enablement. Attach reviewed default-only rules for the active interval and let native smoothing use that default. Preserve source precedence when stage and song callbacks overlap; keep unsupported transient/invalid events explicit.

**Test/live plan:** Pure timeline/state fixtures need intervening writes inside a section, including Dogshi's 96.774 ms intro tween, Contrast's step-1 tween and Slitherman's .7 s default transition. Live samples must record rendered/default zoom and camera ownership before/inside/after section changes. Existing endpoint tests are insufficient for this distinction.

**Related beat-enable obligation:** Source 12am (`data/12am/12am.lua:7`), Contrast (`data/contrast/contrast.lua:15`), Devilkid (`data/devilkid/devilkid.lua:19`), Yuno (`data/yuno/yuno.lua:7`) and chromabg (`stages/chromabg.lua:16`, also Mono) set beatsPerZoom to an effectively disabling value in creation callbacks. `C:921` initializes beat properties as enabled/every four beats, and `C:1009` only changes them for explicit chart property events. `Y` does not emit those creation-time disable settings. Verify native automatic bops against the source before declaring the explicit Add Camera Zoom event sequence equivalent. Port reviewed initial beat settings as data rather than guessing from chart cue density.

### YERMAN-07, High for Bl3h/Chromokopia, Low latent for two silent clips: source video mute is lost

**Source:** Muted loads are explicit at `O/mods/stages/josee.hx:20`, `data/chromokopia/script.hx:124`, `stages/crypbg3.hx:17`, `stages/novabg.hx:204` and `stages/fuegobg.lua:46`.

**Implementation:** `Y:340`, `:344`, `:348`, `:352` emit Crypwalk, Bl3h, Nova and Chromokopia cues without `muted=True`; only Yuh at `Y:346` carries it. `R:842` defaults missing mute to false; `R:3057` and `:3238` set unmuted song-time cutscene audio volume to 1. All four clips have staged audio files.

**Affected intervals:** Bl3h 0-9300 ms; Chromokopia 13241.379-98128.379 ms; Crypwalk 0-28629 ms; Nova 72156.362-81531.362 ms. `build/video-audio-audit.json` records audible Bl3h (peak -8 dB) and Chromokopia (peak 0 dB), silent Crypwalk, and no source audio stream for Nova. Therefore two are demonstrable audible routing defects and two are mute-metadata defects without demonstrated audible harm.

**Fix:** Carry the source mute per cue, including both converted-sheet and raw-video routes. Retain audio assets for reuse; do not delete tracks or mute the main instrumental/vocals. Yuh's correct mute must remain.

**Test/live plan:** Audit all nine Yerman video-cue entries (eight distinct clips). Assert the five muted entries above and leave Hope/Faith, Salesday and Morado at their own source settings. Live verify cutscene sound Volume=0, song audio unchanged, seeks/replay/Stop. Earlier positive Bl3h loudness (`HANDOFF.md:106`, `:175`) demonstrates audible playback but is contrary to this source-muted handler, not a fidelity success.

### YERMAN-08, Medium, confirmed rate mismatch: Morado is stretched by cue duration but still plays at 1x

**Source:** `O/mods/stages/idiobg.hx:38` sets video rate .9. Video duration is 8291.534 ms; source playback lasts approximately 9212.816 ms.

**Implementation:** `Y:342` extends the cue to 9213 ms but emits no `rate=.9`. `R:841` defaults rate to 1; `R:3028` clamps at the original clip duration. The built video reaches its last frame around 8.292 s then holds for about .921 s. End-triggered HUD/zoom effects still occur at the rounded 9.213 s (`Y:330`).

**Fix:** Export rate .9, preserving the longer cue and source-end callback effects. Do not resample or rewrite original song audio. The existing runtime already uses cue rate for converted frames/audio.

**Test/live plan:** At song 4 s expect clip 3.6 s, at 8.5 s expect 7.65 s rather than the final frame. Cover source-end callback, pause, seek and replay. Morado's source has no audio stream; do not demand nonzero loudness as a pass condition.

### YERMAN-09, High, confirmed missing stage variants: Nova never leaves the space map

**Source:** `O/mods/stages/novabg.hx:329` switches space -> weather at step 260 (44486.459 ms), news at 292 (49146.653), gameshow at 324 (53806.847), field at 388 (63127.236), video at 450 (72156.362), space at 516 (81768.012). Weather enables rain and .7 character alpha; the return restores alpha 1. Earlier steps 258/290/322/386/448/514 show a .3 s static animation (`:321`).

**Implementation:** `S:353` has no Nova stage-change branch; `S:140` contains only space/ground layers. `Y:310` replaces static texture flips with black flashes. `I` maps Nova to Novabg with `changes=[]`. `R:2959` can only switch the supplied index changes. Polished 1.6.0 geometry does not add the missing source timing states.

**Fix:** Author 3D variants for the four missing rooms plus the video interval/return and encode their source step times in the converter/map contract. Use an owned static-image animation rather than a black flash if source parity is required. Preserve avatars; review weather alpha as a temporary 3D effect, not imported character overlays.

**Test/live plan:** Verify each boundary before/at/after with the source BPM change (76 -> 103), backward seek, repeat entry, reduced motion and Stop. Distinguish map change timing from rain/static visual parity. Test 0-21 s separately for source intro fades, camera movement and temporary avatar fade-in (`novabg.hx:244`).

### YERMAN-10, High, confirmed presentation mismatch: Chromokopia's background video becomes an opaque screen overlay

**Source:** `O/mods/data/chromokopia/script.hx:114` sizes/positions the video to its background, scroll factor .05, alpha 0 -> .4 over 5 s, inserted at scene depth 5. It starts at step 128 (`:167`). A cutout, rising peak/eyes, disc and hue shader accompany it (`:128`, `:146`, `:169`). The stage declared in the chart is still izzybg, so its stage callbacks coexist; that declaration alone does not prove the original discards the Izzy scene.

**Implementation:** `Y:352` emits a plain video cue without placement/opacity/fade. `B/manifest.json:1594` shows the cue at 13241.379 ms with no such fields. `R:3192` creates a full-size GUI container and `R:3215` opaque page labels; cutscene playback at `R:3025` does not apply `cue.opacity`, `fadeIn` or `fadeOut` at all. Even simply adding those fields would not fix converted cutscene rendering. `I` also switches Chromokopia -> Izzyday at 13241.379 ms, inherited from the declared stage. This route is proven data, but its desired 3D composition needs source-room comparison.

**Fix:** Add supported cutscene opacity/fade/placement and an explicit composition contract: video as background art behind retained 3D characters/notes, not a blanket screen cover. Port permitted environmental props separately or report them omitted. Review the combined stage/song layer ownership before changing the existing Izzyday route.

**Test/live plan:** Converted-video fixture must assert alpha at 0/2.5/5 s and non-default rect; verify avatars/notes remain visible over the video, mute remains set, and simultaneous map/video boundary ordering is deterministic. Compare original composition manually in a later authorized session; do not execute this HScript to implement it.

### YERMAN-11, High for layout parity, confirmed unused rule: hideOpponent is exported but unread

**Source:** Many song `onCreatePost` functions move opponent strums 0-3 to x=-330; examples `O/mods/data/12am/12am.lua:1`, `data/yuh/yuh.lua:1`, `data/contrast/contrast.lua:1`. Verbalase uses recurring alpha 0 (`stages/verbbg.lua:11`).

**Implementation:** `S:26` recognizes a small hash set; `S:36` emits hideOpponent. It is present in 24 of 33 built difficulties. The loader stores gameplay (`R:6916`) but has no `hideOpponent` consumer anywhere. `R:4380` only syncs health resets/endings; `R:4412` handles health/animation callbacks. No reviewed lane-layout application exists. Nine charts additionally lack the exported rule despite source hiding: 12am, contrast, deluxe, devilkid, dogshi, faith, hope, paint and untitled. Untitled's own stage `jaybg.lua` does not itself hide opponent lanes, so it must be treated separately from the other eight; do not invent a song-script hide for it. The nine charts without a rule are an inventory, not nine proven missing hides.

**Fix:** Hash-gate lane-layout extraction for the actual source scripts, then consume it using the native receptor/note rendering API. Hide only opponent lanes; do not disable opponent hit callbacks, audio or the opponent avatar. Separate offscreen/hidden opponent lanes from HUD-camera alpha, which still affects the player.

**Test/live plan:** Check 24 exported rules plus the eight directly sourced missing exports, control untitled according to its own source, and switch between hidden and visible layouts. Verify all notes/receptors, both input sides, scroll directions, replay and Stop. `TODO.md:32` already marks this family pending; this audit identifies its concrete loader absence.

### YERMAN-12, Medium, confirmed omitted selective HUD behavior and receptor intro

**Source:** `O/mods/data/deluxe/deluxe.lua:7`, `data/yuno/yuno.lua:7`, `stages/speedz.lua:72` (Faith/Hope), `stages/jaybg.lua:26` (Untitled), `stages/verbbg.lua:16`, `stages/izzybg.lua:148` hide selected health/icon/score/time/combo elements independently of notes. Paint replaces health presentation in `data/paint/ui.hx:24`, `:77`. Croc64 builds its own UI and hides the native health bar (`stages/64.hx:135`). Slitherman hides receptors initially then reveals them over 1.2 s at step 66, 7615.385 ms (`stages/slitherbg.hx:72`, `:116`). Bl3h hides uiGroup and noteGroup until video end (`stages/josee.hx:70`); Morado does likewise (`stages/idiobg.hx:73`).

**Implementation:** `Y:330` only maps Morado's initial/native HUD fade and reveal, not the explicit note-group state. Bl3h has no initial hide/reveal events beyond the video and end flash. Slitherman exports bars at steps 1/66 but no receptor alpha reveal (`Y:322`). There is no source-specific selective HUD contract in `S:36` or `R:4380`; native HUD remains the fallback. `R:5564` changes icons only on Change Character and is not a selective visibility adapter.

**Fix:** Export separate health/score/time/combo/receptor visibility tracks, preserving source layers and input usability. Keep original UI art as an optional reviewed overlay or explicitly list it as omitted. Do not implement these as whole-screen blackouts or broad Game Fade, which would repeat the category of the resolved Bullshit error.

**Test/live plan:** Named element assertions for every affected song, especially Bl3h 0/9.3 s, Morado 0/9.213 s and Slitherman 0/7.615/8.815 s. Include downscroll and Stop during a hide. Other source HUD positions are presentation obligations, not evidence of missing chart/audio.

### YERMAN-13, Medium, confirmed icon resolution gaps, with a specific Verbalase root cause

**Source:** `O/mods/characters/verb.json:195` declares healthicon `cryp`, whose mod icon exists. That JSON contains duplicate nested `indices` keys (examples `:20`/`:41`, `:49`/`:70`). Oliv (`characters/oliv.json:66`), Junoo (`characters/junoo.json:90`) and Yuno (`characters/yuno.json:65`) declare `face`; the supplied fallback asset exists at `O/assets/shared/images/icons/icon-face.png`.

**Implementation:** Strict JSON duplicate rejection at `C:277`/`:291` causes `_psych_healthicon` (`C:2452`) to catch the whole error and return empty for Verb. `C:2695` then falls back to character name `verb`, yielding no iconPath. `B` lacks iconPath for aura, neeb, verbalase and yuno; the first/second/fourth retain `face` without staging the shared fallback. `R:1133`/`:1141` use a generic fallback if no path. This is distinct from Change Character's missing-swap count in TODO.

**Fix:** Keep strict global JSON validation. Add a narrowly reviewed/hash-gated scalar healthicon extraction for malformed character definitions, with an explicit diagnostic; do not silently relax duplicate-key handling for arbitrary JSON. Resolve mod then supplied shared icon fallback and stage the real face asset. Add diagnostics when declared icon resolution fails.

**Test/live plan:** Assert Verbalase -> staged cryp, Aura/Neeb/Yuno -> shared face, with no generated substitute. Corrupt/unreviewed character JSON must stay rejected. Verify selector/play icon preloads and runtime display for all four songs. Source rigs remain intentionally unimported.

### YERMAN-14, Medium, confirmed event subeffects omitted: Dame Tu Cosita and Cam Boom Speed

**Dame source:** `O/mods/custom_events/Dame Tu Cosita.lua:6` plays the requested animation and bounces the target up 60 source pixels (.1 s circOut), down (.1 s circIn), up 6 pixels (.05 s circOut), down (.05 s bounceOut). `Y:445` exports only Play Animation. Six cues: Izzy Song and Neeb, each 8181.818, 12545.455 and 16909.091 ms. `R:2287` delegates animations; no Dame movement adapter exists. Compatible animation tracks are not guaranteed on retained avatars.

**Boom source:** `O/mods/custom_events/Cam_Boom_Speed.lua:1` initializes every-four-beat pulses at intensity 1. At `:14` a qualifying beat sends Add Camera Zoom, then adds extra rendered game/HUD zoom if game zoom >=1.35. `Y:357` generates pulses only inside explicit settings intervals and omits the threshold-dependent direct increments. Crypwalk has six Cam Boom Speed chart cues. Other charts do not automatically acquire this handler merely because it exists in the folder; do not assume all 33 songs need its default pulses. Exact source event-script activation/default interval remains to be verified against source loading behavior.

**Fix:** Port the reviewed bounce to 3D displacement under the existing pixel/stud policy; restore root positions on interruption. Add threshold-dependent boom logic based on live rendered zoom if this behavior is supported, or report it as omitted. Determine handler activation before adding pre-first-event default pulses.

**Test/live plan:** Bounce curve/overlap/Stop fixtures; Crypwalk samples below/at/above 1.35, beat divisors, disable/invalid parameters and replay. Never equate a native animation event being accepted with the requested source animation existing.

### YERMAN-15, Medium, confirmed image timing mismatch: Izzy's blast is cut off and moments are reduced to flashes

**Source:** `O/mods/stages/izzybg.lua:159` makes speakerblast visible at step 444, starting from alpha .7, raises it to 1 over .2 s, then fades it to 0 over **20 s** (`:211`). Speakerblast2 starts at .9 and fades for 3 s. Step 448 hides only speakerflash (`:169`). At 664/696 white alpha rises to .6 over .2 s and stays until 672/704; the animated error art is visible during those windows (`:185`).

**Implementation:** `S:436` ends speakerblast at step 448, starts it effectively from 0 with opacity .6, and speakerblast2 uses .5 rather than .9. For Adspace/Chromokopia that truncates blast at 46344.828 ms, about .414 s after start, instead of a 20 s exit after the initial tween. Izzy Song truncates at 61090.909 ms, about .545 s after start. `Y:266` replaces the held white effect with a .2 s underlay flash. `S:441` emits one fixed frame per error interval instead of the source's looping named animation. `R:3098` linearly applies generic fade fields, with no source-specific hold/callback extension.

**Affected:** Adspace, Chromokopia, Izzy Song Normal. Moment windows are 68689.655-69517.241 and 72000-72827.586 ms for Adspace/Chromokopia; 90545.455-91636.364 and 94909.091-96000 ms for Izzy Song.

**Fix:** Export multi-segment alpha envelopes, additive blending and source-prefix animation ranges. Retain the complete blast fade rather than ending it with the unrelated speakerflash. Verify whether source overlapping alpha/visibility affects a cue before combining it with the map-lighting system.

**Test/live plan:** Compare alpha at step444, +.1/.2/.5/3/10/20.2 s and moment start/middle/end; verify image page readiness, compositing and Stop cleanup. Existing 1.5.8 Izzy lighting evidence is not proof of these effect timings or 1.6.0 source-room fidelity.

### YERMAN-16, Low/Medium, explicit omissions rather than permission to import scripts: character/stage callbacks remain partial

The generic `scripts-not-executed`/`stage-adaptation` warnings are truthful but do not enumerate these visible losses. `R:2555` and `:4661` implement selected map/Firebrand behavior, not Yerman's arbitrary callbacks. `S:128` is a layer inventory, not callback execution.

| Source | Affected Normal songs | Unported semantics / disposition |
| --- | --- | --- |
| `O/mods/stages/12am.hx:25`, `:50`, `:107` | 12am | Source hides Dad and creates up to ten tinted randomized sticker poses on non-sustain hits. Retain the 3D actor policy; report missing visual treatment or design a 3D equivalent. Do not hide the actor without its replacement. |
| `O/mods/stages/64.hx:109`, `:196`, `:201` | croc64 | Synchronized left/right background/foreground animation drives character coordinates. Static map geometry does not establish this choreography. |
| `O/mods/stages/fidybg.hx:122`, `:134` | 50cents, fuhgeddaboudit | 27 s cloud travel/reselection and continuous song-progress tint of world/characters/signs/sky. No Yerman Fidy progress-tint route exists. |
| `O/mods/stages/yeahplaza.lua:86`, `:103`, `:150` | kidnplay | Titlecard enters/exits, vertical 20 s camera descent, crowd every two beats and camera-target paint animation. Current adapter exports center target/zoom only. |
| `O/mods/stages/idiobg.hx:85` | morado | Random bopper after beat70, even beats, 10% chance, one at a time, excludes previous. Define deterministic replay policy before porting randomness. |
| `O/mods/data/devilkid/devilkid.lua:7` | devilkid | Per-section backdrop alpha tween 1/.5, duration .4/.6 s, reissued each update. Section zoom alone does not port this. |
| `O/mods/stages/ckbg.lua:34`, `data/paint/ui.hx:100` | pizza-time, paint | Custom death substates/audio/UI are omitted; do not claim native gameover is source parity. Port only reviewed data/behavior if requested. |
| `O/mods/scripts/ratings.hx:1`, `scripts/camera.lua:31` | Pack-wide global-script candidates | Combo group follows player in game camera; note-hit camera offsets and rotation depend on actual successful notes. Chart-time forced rotation emitted only for chromabg (`Y:532`) is not equivalent. Source activation and native equivalents need verification; inventory membership alone proves neither. |

**Fix/test plan:** Keep all imported scripts inert. Add explicit per-song omitted-effect diagnostics and implement only reviewed declarative callbacks. Verify note-hit effects using hits, misses and sustains, not chart timestamps alone. For adopted 3D equivalents, test replay/Stop and reduced motion. Treat original sprite rigs/shaders as accepted omissions unless the parent task explicitly expands support; this finding does not authorize reversing the avatar policy.

### YERMAN-17, Unknown support, validation obligation: special note strings are preserved but behavior is unproven

**Source/data:** Adspace has one `No Animation` note at 68689.655 ms (`O/mods/data/adspace/adspace.json:3023`); Devilkid has 57 `GF Sing` notes from 79354.839 to 100451.613 ms (`data/devilkid/devilkid.json:3492`); Verbalase has 11 `Alt Animation` notes from 64000 to 70200 ms. The original `mods/custom_notetypes` contains only a readme, not custom handlers for these built-in types.

**Implementation:** `C:2271` preserves the fourth field exactly, confirmed by all-note row equality. `R:4093` uses native note fields for sprite animation and `R:4412` registers actual hit callbacks; it does not translate these three strings itself. Yerman uses 3D avatars and has no imported GF character definition from these charts. `C:2746` records L/R characters but not the source `gfVersion` as an active third actor contract. The native parser/selected rig's built-in type support was not inspected here.

**Disposition:** Do not report lost note data or invent missing custom Lua obligations. Record native behavioral support as unknown, especially GF routing and alternate animations on retained rigs.

**Test/live plan:** Native-parser fixtures must inspect `playAnim`, character side, forced/suffixed animation and hit/miss behavior for one note of each type; live hit and miss representative notes. If unsupported, add a narrow adapter or an explicit partial-support diagnostic. Retain GF character art omission under the avatar policy.

### YERMAN-18, Informational/Unknown, no invented support obligation: missing, empty and intentionally omitted events

- **Aura `zoom out`:** source chart `O/mods/data/aura/aura.json:4792` contains .7 at 69565.217, 1.1 at 73043.478 and .9 at 86847.826 ms. No matching handler was found in the supplied text scripts/custom_events inventory. Built `pfnEvents` preserve all three; `C:2839` gives the correct reason and `R:5623` counts unsupported. The name/values do not establish additive, absolute, tween or no-op semantics. Keep unknown pending an authoritative source or original runtime observation. Do not map it speculatively to Zoom Camera.
- **Health Bar Transition:** `O/mods/custom_events/Health Bar Transition.lua` is zero bytes. All 29 occurrences across the built pack are correctly `source-noop` (`C:2802`, `:2829`). No handler must be invented.
- **izzybgcamera:** its custom-event file is empty, but the actual handler is `O/mods/stages/izzybg.lua:134`. Fifty cues across Adspace/Chromokopia are supported through that stage source. Do not call these no-ops merely from the empty event file.
- **Angela/unangela:** Crypwalk's two character-art events are intentionally removed from playback and reported ignored at `C:2795`/`:2825`; `HANDOFF.md:144` is the policy authority. Angela/Sofia overlays remain omitted and 3D avatars remain visible. This is accepted, not a new defect.
- **ahha lettering:** Hope's seven source events remain eligible; `O/mods/custom_events/ahha.lua:1`, `stages/speedz.lua:66`, and `S:449` establish the allowed environmental lettering route. The built manifest contains seven persistent-to-song-end image cues. `R:3098` samples non-looping frames and picks the most recent visible cue for a shared path. Verify repeated same-time triggers/animation restarts live before claiming full parity; this art is not prohibited character overlay art.
- **Unused handlers:** supplied Cam Both, camera bounce, Flash White, playVideo and zCameraFix files do not by themselves oblige all songs to play their callbacks. Determine event references and source loading before enabling them. The built event census below shows no explicit Cam Both/camera bounce/playVideo invocation in these 33 charts; stage/song videos are separate reviewed routes.

**Plan:** Preserve diagnostics and source references, add handler activation/absence fixtures where useful, and ask for source evidence only when the parent session chooses to resolve an unknown. No missing-handler behavior was guessed during this audit.

## Complete 33-song coverage ledger

All rows refer to Normal. `hidden` means the manifest exports `gameplay.hideOpponent`, whose runtime absence is YERMAN-11. `source hide omitted` means a reviewed source hides opponent lanes but the manifest lacks the rule. Each row's exact source is `B/manifest.json` difficulty.source, rooted at `O/`; the source and build hashes were verified. No row is a full-song playback pass.

| Song | Declared stage / built map | Audited coverage and remaining obligations |
| --- | --- | --- |
| 12am | 12am / 12Am | HUD endpoints; source hide omitted; opening/chained zoom and two later relative deltas; stickers/camera path (01,04,11,16). |
| 1k | jcybg / Jcybg | 55 Add Camera Zoom cues; hidden; note/audio rows verified (11). |
| 50cents | fidybg / Fidybg | No explicit events; hidden; GF hide and Fidy continuous tint/cloud callbacks omitted (11,16). |
| adspace | izzybg / Izzybg -> Izzyday at 13241.379 ms | 25 izzybgcamera, HUD/flash/animation/shake, No Animation note, moments/blast (01,06,11,12,15,17). |
| aura | olivbg / Olivbg | Hidden; three unresolved zoom out cues, shared face icon fallback, source perspective script itself contains invalid-looking `"test" -120` expression at olivbg.lua:17; do not emulate speculative broken behavior (11,13,18). |
| biz4rr3 | spookybg / Spookybg | No explicit events; hidden; source additive light/tomb alpha approximated by authored map, shader/rig parity unproven (11,16). |
| bl3h | josee / Josee | Hidden; source-muted song-time intro, missing initial notes/HUD hide, jump choreography (05,07,12). |
| chromokopia | izzybg / Chromokopia -> Izzyday at 13241.379 ms | Hidden; combined Izzy callbacks and song HScript; opaque/unmuted background video, prop/shader omissions (01,06,07,10,12,15). |
| contrast | chromabg / Chromabg | Source hide omitted; recurring section zoom, transient/invalid relative events, step1 overlapping song/stage intro tween, end hide (01,06,11,18). |
| croc64 | 64 / 64 | Hidden; initial reviewed 1.2 zoom, source UI/turn animation and actor-coordinate animation omitted (11,12,16). |
| crypwalk | crypbg3 / Crypbg3 | Hidden; Cam Boom Speed, relative defaults .25 pair, HUD endpoints, two icon-only character changes; source-muted silent video; accepted Angela/Sofia omission (01,07,11,14,18). |
| deluxe | olivbg / Olivbg | Source hide omitted; health/icon/score hide omitted, no explicit events (11,12). |
| devilkid | dareibg / Dareibg | Source hide omitted; section zoom/backdrop alpha, HUD endpoints, 57 GF Sing notes (01,06,11,16,17). |
| dogshi | secter0 / Secter0 | Source hide omitted; conflicting default/rendered zoom ownership; HUD-camera black overlays/character alpha differ from underlay substitution (01,06,11,12). |
| faith | speedz / Shore | Source hide omitted after pre-roll; Hopeintro audio eligible; custom health/icon hiding/GF cadence and 10 s source HUD overlay differ from generic underlay (11,12,16). |
| fuhgeddaboudit | fidybg / Fidybg | Hidden; same progress tint/cloud family as 50cents, distinct original audio preserved (11,16). |
| hope | speedz / Shore | Source hide omitted after pre-roll; seven retained ahha cues, numerous animation/GF speed callbacks, ending weener hide (11,12,16,18). |
| interesting | wingzbg / NightTrain | Hidden; .7/.65 section zoom; shares wingz stage despite different character identity (06,11). |
| izzy-song | izzybg / Izzybg -> Izzyday at 17454.545 ms | Hidden; three Dame events; recurring zoom, selective HUD, blast/moments (06,11,12,14,15). |
| kidnplay | yeahplaza / Yeahplaza | Hidden; HUD endpoints, center/zoom intro is partial; title/crowd/paint/camera callbacks (01,11,16). |
| mono | chromabg / Chromabg | Hidden; HUD endpoints; source step736 notes hide and stage fade mapped incompletely; callback camera rotation is chart-time approximation (01,11,12,16). |
| morado | idiobg / NotebookCity | Hidden; source .9 video rate, initial notes/HUD hide, random boppers, no source video audio (08,11,12,16). |
| neeb | junobg / Junobg | Hidden; three Dame bounces, shared face icon fallback (11,13,14). |
| nova | novabg / Novabg | Hidden; 21 relative zoom cues, source-muted silent clip; missing room variants/static animation and source intro ownership (01,07,09,11). |
| paint | white / White | Source hide omitted; setQ/combakc and property cues, HUD black sprite mapped to underlay; custom health/death UI omitted (11,12,16). |
| pizza-time | ckbg / PizzaTime | Hidden; 51 Zoom Camera cues preserved as reviewed absolute defaults; speaker/gameover callbacks unported (11,16). |
| salesday | cgbg / Cgbg | Hidden; source audible pre-roll, source waits 1 s after video end before starting song; current clip-only pre-roll lacks that explicit wait (11; timing obligation below). |
| slitherman | slitherbg / Slitherbg | Hidden; bars ported, default-only camera easing and initial receptor reveal/custom health UI differ (06,11,12). |
| untitled | jaybg / Jaybg | No explicit events/rules; source continuously hides GF/health/icons; no demonstrated opponent-hide requirement from jaybg alone (12). |
| verbalase | verbbg / Verbbg | Hidden; 13 relative zooms, .3 alpha cue correctly retained; endpoint receptor restore still pending; 11 Alt Animation notes; malformed character JSON loses cryp icon (01,11,12,13,17). |
| wingz | wingzbg / NightTrain | Hidden; .7/.65 section zoom, additive light/GF hide source callbacks (06,11,16). |
| yuh | fuegobg / Yuh | Hidden; correct muted storyboard and resolved zoomIn completion reset retained; player-only reveal and transient testZoom still partial (02,03,11). |
| yuno | yunopark / Yunopark | Hidden; .25 relative pair, HUD endpoints, selective HUD hide, shared face icon and bopper callback (01,11,12,13). |

Additional pre-roll timing obligation: `O/mods/stages/cgbg.hx:56` and `stages/speedz.hx:40` schedule a 1 s timer after the Salesday/Hopeintro clip ends before starting countdown/song. `Y:336`/`:338` export only clip duration, and `R:847`, `:993`, `:7373` run a clip pre-roll without an exported post-roll wait. Faith, Hope and Salesday should explicitly record this one-second timing approximation, then add a post-roll duration if parity is required. It does not change the note/audio rows or justify shifting the entire chart manually.

## Event census and evidence limits

The 33 built event reports contain: Add Camera Zoom 1174; CamZoom Change 42; HUD bye bye 26; Health Bar Transition 29; Set Property 17; Camera Flash 8; Play Animation 215; Screen Shake 4; izzybgcamera 50; blank-name events 48; zoom out 3; Cam Boom Speed 6; Change Character 2; angela 1; unangela 1; ahha 7; Dame Tu Cosita 6; Zoom Camera 51; Change Scroll Speed 2. These are source-event inventory counts, not counts of successful runtime effects. Blank-name cues include legitimate reviewed Yuh/Bl3h/Paint/Hope handlers and genuinely blank/unknown entries; do not discard them all by name.

No missing original song audio was demonstrated. The new audio finding concerns cue mute semantics. The original raw MP4 fallback's native load errors remain known; converted image-sheet playback evidence does not prove raw MP4 support. Media pixel/frame cadence is adapted to 15 fps/512x288 sheets in this build, which is an explicit fidelity limit rather than a source-file corruption claim.

Yuh's actual native tween-completion reset (`R:2431`, installation `:7340`, restoration `:5742`) remains resolved by 1.5.8 and has retained playback/replay evidence (`HANDOFF.md:63`). Do not replace it with a scheduled timestamp reset. Source-relative camera units and circular/cubic native easing aliases were already corrected in 1.8.6-1.8.8; findings above concern target ownership, duration/completion dependencies and omitted subeffects, not those fixed aliases.

The 1.6.0 map import verified authored model loading, routing and selected transitions. It did not prove source-room, per-callback or full-song fidelity for these 33 songs. In particular, `HANDOFF.md:17`/`TODO.md:14` already warn that authored Izzybg is a daytime coastal profile and older night-preset evidence cannot validate it. Preserve the polished model library while reviewing source requirements; do not silently roll it back.

## Suggested implementation and verification order

1. Fix explicit source mute flags (07), Morado rate (08) and icon metadata/fallback diagnostics (13). These have concrete source values and bounded data/runtime surfaces.
2. Add scoped camera-alpha and lane visibility operations (01,02,11,12), with independent HUD, note-bank and avatar ownership. Cover restore/replay before deploying broad hide behavior.
3. Split default/rendered zoom and encode second-based/chained tweens (03-06). Retain Yuh's working completion-reset mechanism and Contrast's unsupported transient/empty-amount diagnostic.
4. Add reviewed stage variants/effect envelopes and converted-video composition (09,10,15), then optional 3D choreography/subeffects (05,14,16) without importing character overlays or evaluating source scripts.
5. Validate native special-note behavior (17), all 33 full-song Normal runs, natural ending, replay and interrupted Stop. Unknown handlers (18) require evidence before support is added.

For every later live record include loader/hash, converter/chart hash, song/difficulty/rate, per-camera default/rendered values, both receptor banks and note-body opacity, map variant, cue/audio state, actual readiness, and cleanup. Fetch camera tables anew after song changes, as required by `HANDOFF.md:92`. Separate data assertions, runtime state observations, screenshots and audible-output observations. A successful endpoint or eventsFired count does not establish source parity.
