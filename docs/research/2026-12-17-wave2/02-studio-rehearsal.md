# Wave 2: Studio rehearsal and source fidelity

Inspection date: 2026-12-17. Assigned Studio: `3cdbaac9-31c5-49d5-a85d-26e58e69a149`, `StageRehearsalFull.rbxlx`, confirmed **Edit**. Only this report was written. Studio inspection used read-only enumeration, Source reads and JSON decoding. No script was required or run from the place, no play session was started/stopped, no input/device setting was changed, no Frost tool was used, and no original imported script was executed. Python readers used standard-library XML/JSON/hash/condition operations with stdout only.

The user-owned finished maps remain authoritative. None of the recommendations below requires rebuilding or replacing them. Severity describes rehearsal correctness: High means a materially misleading comparison or audible/event omission; Medium means reproducible judging/state inconsistency; Low means a restricted input affordance. These are static findings, with proposed engine tests clearly separated from executed checks.

## Identity and coverage

`P` below means the saved/open node `StarterPlayer.StarterPlayerScripts.PFNStagePlayer`. `P:<line>` refers to decoded embedded Source, not the XML file line. `L:<line>` means its `StageLook` ModuleScript. Repository paths are relative to `C:/Users/Administrator/Desktop/PFN Custom FNF songs`.

| Artifact | SHA-256 / identity |
| --- | --- |
| `build/StageRehearsalFull.rbxlx` | `3518cbc0322391958fe26d15f169ebf0fbc7301b711168747f0107b1c81010c3` |
| Saved `P.Source`, UTF-8 | `4f9ffaf23cc1462d3d44d65da19f459ef07a56fd0c5bf39c363252d04c2974a0` |
| Saved `P.StageLook.Source`, UTF-8 | `a18447ce53abf21bf02430a0ba86a362a795e5ea9241bfc9ea8bbac02fc25156` |
| Disk `runtime/StageRehearsal.client.luau` | `a9574b33d8f3f2a67a34ac07906d4fd7638ea6cfbefb414aba1606e4fd68446d` |
| `tools/stage_rehearsal.py`, initial read | `95ba59b3519a69e45d10cac15d6d73b948b56ed16c7da4e1239a9a6292da1abe` |
| Same builder after concurrent parent guard edits | `1f47d9e3148f5f7c32f1e5c230450b63fc4a2a63aaa593dcd6bbf266117848c0` |
| Working loader at first hash read | `2a9ccd07b274fc8d26ec25a4295f2f9bc038443f3167f7338ed7a6829a8cc90c` |
| `converters/codename_to_afn.py` at comparison read | `7167af9f32554f0ca231f9435daff3afcce3298aec3c09f436a599bc0b42f2ac` |
| `build/video-audio-audit.json`, historical loudness evidence | `24ad67cd5b65cbd361d3512d84fcd37d9e1eaee3d5654aa25c5c4d70aab3ec6e` |

The live Source returned 42,345 bytes, byte sum modulo 1,000,000,007 of 3,413,715 and position-weighted byte sum of 738,499,802. All three equal the saved Source. These are corroborating fingerprints, not a cryptographic hash of live Source. Focused live reads also confirmed Track32/33/67/110/112 cue payloads and the centered-pad correction. The saved Source hash above is cryptographic.

Bounded complete inventories:

- Live Studio enumeration found 17 LuaSourceContainers: `P`, `P.StageLook`, and 15 ModuleScripts under `ServerStorage.StageWorkshop`: Kit, Catalog, Generator, Playhouse, ProofSheet, Woodlands, BuildSets, Coast, City, Shopfronts, Passages, Domestic, Details, Transmission, Soundstage. Only P is a LocalScript. No workshop module was executed or required.
- Live `P.StageMaps` enumeration found 93 Model templates, all with PrimaryPart `Origin`. The corresponding saved subtree contains 26,805 Parts, 136 PointLights, 190 Folders and 93 Models. Live examples: Backrooms 908 Parts/16 PointLights, Fracture4 922 Parts, Ena 628 Parts/5 PointLights, GuardianRed 346 Parts/5 PointLights, Firebrand 246 Parts/8 PointLights. These are inventory counts, not draw-call or performance measurements.
- Live and saved `P.Rehearsal` contain 113 tracks. Saved data has 87,606 rows, including 45,520 player rows and 38,602 player taps. There are 6,079 player holds longer than the player's 95 ms release grace, across 109 charts. Saved scene data has 235 image cues, 29 raw-video cues and zero sound cues. StartChart is `gameoverse/game-guardians/normal`.
- All 113 saved note arrays were compared to reconstructed rows from current `build/rehearsal-packs/*/Charts` using the exporter's side/lane/type convention. **Zero note-array differences**. Events differ on 20 chart routes; Firebrand's gameplay table also differs because the builder derives beatLights. This latter derived-field difference alone is not a stale-data finding.

For reproducible saved-data identity, SHA-256 of compact, key-sorted JSON of the sorted `(track.id, field)` pairs is: notes `5f913997b3665a1ca3f5e2d42ffefdb537034ffa525d42b8088ea98c06f5c105`; events `22050c8ffaa77de4b5e4caecd188828f2845b4be4947086a75ac1b657b917ca0`; gameplay `c5fe38b5897f735a17aedd4379a237cc3cccafdd53bfd25d9f5cfa99cad020cd`; scene `1efacb89e4c689247cfbec0474ae6ef8e09f2cd5562ad7ba660006867615f688`.

Read prior reports 03/12 plus 11/13 to exclude known lane, scenery and live-loader lifecycle issues. Roblox skills loaded first: rbx-docs-search and rbx-scene-analysis, plus current best practices. The scene-analysis skill requires runtime for its metrics; the explicit Edit-only task boundary takes precedence, so those metrics remain unknown.

## Additional findings

### REH-01 | High | The authoritative player and disk player are different implementations

**Trigger / before:** use the disk rehearsal source, pilot refresh or standalone emitter to reproduce the saved Studio experience. P requires `StageLook` at line 14, builds transition descriptors at 179-185, mounts per-room profiles at 351-390, and draws authored lighting/motion at 806-838. Disk source has no StageLook integration, uses fixed viewport lighting, and lacks the saved lamp/rift behavior. Conversely disk supports sound cues, while saved P does not. This is a two-way divergence, not simply an older Source file missing one import.

**Evidence / scope:** source hashes and live fingerprint above; initial `tools/stage_rehearsal.py:488` replaced P.Source from disk on refresh. Initial `room_data:322` serializes only immediate Part children of Scenery/Anchors with a small fixed property list; initial `emit_luau:445` emits that reconstruction and the disk Source, without StageLook. Authored attributes and nested scenery are therefore outside that emitter's representation. This extends prior STAGE-07's legacy-map warning to the actual player/source refresh and standalone representation.

**Current mitigation:** the parent added `check_player_destination` at current builder line 297 and `check_legacy_rooms` at 316; `make_place:326` invokes both. The former refuses authored destinations containing StageLook/serialized attributes, and the latter rejects attributes/nested folders. These guards were read, not executed here. They prevent unsafe paths; they do not reconcile the two implementations. Parent owns these edits.

**After / fix:** preserve the current authored player and models, establish a faithful source representation for P and StageLook, and refresh only explicitly reviewed code/data subtrees. Keep full model attributes, nesting and internal references intact. Sound support must be merged into the authoritative implementation rather than gained by replacing its lighting code.

**Meaningful test:** in a disposable export target, round-trip P/StageLook plus all model subtrees, checking source hashes, full attributes, nested folders and references. Compare Forest fog, Ena motion, GuardianRed rifts and Firebrand lamps while preserving note/media behavior. Confirm unsafe refreshes fail before any writes. No round-trip or visual pass was run here.

### REH-02 | High | Saved event data still reproduces behavior already removed from current exports

**Exact trigger:** select `P.Rehearsal.Track16`, `simpgirl/bullshit/stx`, and reach 51,891.892 ms. Saved events contain `Afternight Game Fade false,1` there, `true,1` at 72,648.649 and `false,1` at 93,405.405. All three are absent from the current exported chart. Saved timeline maps Game Fade to stageFade; its shade overlay obscures the accepted 3D scene. This is an obsolete event sequence in the rehearsal, even if the native loader fix is correct.

**Evidence:** `build/rehearsal-packs/SimpgirlImport/Charts/bullshit.stx.json` hash `fd26eb9b91c8dcd4ec29663c261ed2a962f30b7190b203a67b7e833a11c52988`; Counter comparison of saved/current timestamp+event pairs; P's Game Fade branch and shade draw. This is distinct from prior MOD-05's missing white stage pulse.

**Scope:** saved/current event arrays differ on Detrás, Reflejo, Se Busca, Bullshit, Deadair70l, Friedrice Buck, Raevejagt Buck, Real Gold Buck, Sebone Conditioning Buck, Sweet Business Buck, 12am, Bl3h, Morado, Paint, Pizza Time, Verbalase, Yuh, Shelixir normal/raffi and Shelixirr. A difference is not automatically an error: some property names now target the native renderer and need rehearsal adaptation (REH-03). Bullshit's three removed fades are a concrete stale-behavior example.

**After / fix:** refresh reviewed event data without replacing authored models/player semantics; retain a build manifest recording chart source hashes and schema versions. The safe path must accommodate REH-03 rather than copying incompatible events blindly.

**Meaningful test:** compare event sequences for all 113 routes, explicitly classify intentional rehearsal adaptations, then observe Bullshit before/during/after all three intervals. Assert the obsolete fade no longer runs and the selected map/notes remain present. Capture both the data change and rendered state; a loader version label is insufficient.

### REH-03 | High for a future refresh | Current native property contracts would silently lose rotation in rehearsal

**Trigger / before:** copy current Friedrice Buck events into P and sample a nonzero `Set Property camGame.offset.rotation.z` event. Timeline accepts arbitrary Set Property names, but P reads only `camGame.angle` for stage roll and never consumes `camGame.offset.rotation.z`. Disk renderer has the same gap. The key is stored successfully, yet produces no stage rotation.

**Evidence / scope:** current exported charts contain 394 writes to that property across five routes: Friedrice Buck, Raevejagt Buck, Real Gold Buck, Sebone Conditioning Buck and Sweet Business Buck. Saved P still has 1,676 `camGame.angle` writes and zero offset-rotation writes. Friedrice current chart hash is `f5c5a44aa26ce7b513152a22c80039f7a0fc8f33b37168a6aa8b7e97443b0705`; P:805 reads the legacy key. This is a demonstrated producer/consumer mismatch conditional on refresh, not a claim that those five current saved charts already lost all roll.

**After / fix:** translate native target names into explicit rehearsal camera semantics, or support the reviewed canonical key with defined precedence if both appear. Do not apply world-camera offsets blindly to note/HUD rotation. Also review canonical easing aliases during that translation: current Friedrice uses `cube`, whereas the rehearsal's Enum-name table recognizes `cubic` and otherwise falls back to Linear.

**Meaningful test:** feed one timestamped nonzero rotation to the actual rehearsal timeline, sample before/at/after it, and assert camera roll. Include legacy/new-name precedence, cube Out midpoint/end values, paused seek and native-player comparison at the same source time. A test that merely asserts the event string survives export would miss the failure.

### REH-04 | High | Rehearsal's blanket video mute suppresses source-unmuted Shelixir audio

**Exact trigger:** play `P.Rehearsal.Track91` Shelixir normal at 0-12,866.667 ms. Saved P:549 assigns **every non-preroll VideoFrame Volume=0**, without consulting source mute/volume. Disk source has the same blanket rule. No companion AudioPlayer is created for this source-unmuted video soundtrack. Shelixir is the one concrete lost-audio route established in this finding.

**Evidence:** live Track91 payload confirms an ordinary video cue without a mute flag. Historical `build/video-audio-audit.json` identifies its media file as audible; Shelixir source mean/max volume is -28.5/-15.8 dB. This audit did not listen or remeasure loudness. Zero volume and no companion route establish intended inaudibility from code, conditional on the clip otherwise loading. Saved video load success is not claimed. File audibility alone does not establish intended source playback volume.

**Scope / distinction:** 19 song-time video entries share the blanket rule; the confirmed audibility-defect count here is **one route, Shelixir normal**, not 19 entries or three audible files. Bl3h and Chromokopia are intentionally source-muted despite their audible media files: original Yerman `josee.hx:20` and `chromokopia/script.hx:124` explicitly set VideoSprite.muted, as confirmed by parent research YERMAN-07 and its implementation-3 converter fix. Their muted rehearsal output is correct. The inspected historical payloads lack the corresponding explicit mute flags; that is a separate source-contract metadata omission, not evidence that their audio should be enabled. Yuh is also intentionally source-muted, and many other original tracks are silent. Original pre-roll dialogue uses Volume .48, and Game Guardians has a separate pilot audio route. Prior MEDIA-01/02 concern converter timing and looping; this finding concerns the separate Studio renderer's unconditional mute.

**After / fix:** use source-reviewed explicit cue mute/volume plus reviewed converted audio synchronization. Restore Shelixir's source-unmuted soundtrack while preserving intentional Bl3h, Chromokopia and Yuh mute and avoiding duplicated music. Carry the reviewed mute flags into refreshed rehearsal payloads independently of the audible-output correction; do not infer source intent from the historical absence of a flag. Preserve authored maps and the existing pilot path.

**Meaningful test:** Shelixir must produce audible event-track output with measured player position/volume, pause/resume and cue exit cleanup. Bl3h, Chromokopia and Yuh must remain silent; assert their explicit source-mute flags separately from the output-volume assertion so the old blanket mute cannot mask missing metadata. Compare against source playback intent as well as media-file audibility, and test a silent source separately from a failed decoder. No playback was performed here.

### REH-05 | Medium | Releasing a held lane while paused leaves an unearned active hold

**Exact trigger:** in Track3 `airemuerto/lagrimas-de-sangre/normal`, hit lane 0 at 110,000 ms for the 9,324 ms hold, pause, release the key/button, then resume without pressing it. P:425 returns for paused input **before** handling release. `holds[0]` remains 119,324; P:709 keeps the receptor lit until that endpoint. No later physical-input reconciliation or sustain tick checks correct it. Disk `listen:396` has the same structure.

**Before / after:** before, a release during playback earns an early-release miss, but the same release during pause is discarded and the hold remains credited visually. After, physical release state must be recorded during pause; the chosen pause judgment policy should be explicit and checked once on resume.

**Scope / evidence:** potentially 6,079 player holds longer than 95 ms across 109 saved charts. A basic Python condition model anchored to these branches confirmed the paused release retains the endpoint, produces zero misses and lights the receptor at 111,000 ms. This is not an actual input/engine reproduction or proof of native Afternight scoring behavior.

**Fix / meaningful test:** separate held-input state from scoring eligibility. Exercise hold -> pause -> release -> resume, hold continuously through pause, release within tail grace, and multiple key bindings for one lane. Assert physical state, miss count, health and receptor light together. Repeat for keyboard, UIButton and controller paths when desktop testing is authorized.

### REH-06 | Medium | Tap heads disappear before their accepted late-hit window ends

**Exact trigger:** Track1 `bweswees/scream/hard`, player lane 1 tap at 7,555.55555555556 ms. At +75 ms, P:730 sets head.Visible=false because delta is negative. P:436 still accepts the same note; P:669 has not declared its miss until the 145 ms threshold. The tap therefore remains hittable while its head is invisible. Disk uses the same three conditions.

**Before / after:** before, every unhit tap vanishes at nominal time despite a declared late window. After, retain a consistent readable miss/late state through judgment, or explicitly define a different visual rule without implying visibility proves the judgment window.

**Scope / evidence:** shared code affects 38,602 player taps and also sustain heads; this count is eligible rows, not observed missed inputs. The stdout-only condition model for +75 ms returned headVisible=false, canHit=true, missDue=false. Prior MOD-15 identifies the independent rehearsal judge; it does not document this internal visual/judgment disagreement.

**Fix / meaningful test:** align head lifetime with judgment lifetime and define whether late heads pass the receptor or clamp there. Sample -146/-145/0/+75/+144/+145/+146 ms, including late key hits, framerate stalls, hidden opponent state and sustain heads. Observe both rendered visibility and resulting hit/miss counts; row preservation alone cannot test this.

### REH-07 | Medium | A backward seek into the pilot intro cannot reconstruct destroyed media

**Exact trigger:** let Game Guardians leave its intro, or skip it; then use the documented-in-code `Control` BindableEvent with `Seek,-1000`. `preroll` remains the clip duration. P:473 previously called clearPilotIntro, which destroys pilot.intro/audio and clears pages while retaining pilot. P:455 permits negative positions, but P:466 cannot reactivate an absent audio object and calls clearPilotIntro again. The render loop then follows its silent negative-time dt branch instead of showing/playing the intro. Disk retains the same lifecycle.

**Scope / honesty:** this requires the explicit Seek bus; the visible Back button clamps to zero and does not enter it. Ordinary Replay calls loadTrack for a pilot and rebuilds media, so a successful Replay does not establish negative Seek works. This is separate from prior LIFE-07's native/local monotonic event cursors.

**Before / after:** before, an accepted negative seek after intro destruction yields negative time without the corresponding intro. After, either reconstruct the pilot media from track data or reject unsupported negative seeks with a clear supported range. Keep visible Skip immediate and cleanup safe.

**Meaningful test:** intro -> song -> Seek(-1000), intro -> Skip -> paused Seek(-1000), and seek to exact -preroll/0. Verify IntroActive, audio existence/time, visible page/frame and handoff to song zero. Compare with full Replay and Stop; no bus calls were fired during this audit.

### REH-08 | Low | Playback controls shrink below the minimum touch target on narrow viewports

**Exact trigger:** a 390 px safe-area width. P:963 gives each of nine playback buttons width `390/9-1 = 42.33` px and height 46 px. At 360 px width each is 39 px. This is distinct from the corrected centered-lane pad placement: even correctly positioned controls are small. R-03's 44 px target requirement applies; no mobile simulator or viewport setting was changed.

**Before / after / scope:** all nine playback actions share width fractions with no narrow-layout branch; the viewport/header do have responsive branches at P:126. After, preserve minimum target sizes with an appropriate wrapping/overflow/control-group treatment and keep the gameplay viewport usable.

**Meaningful test:** measure actual safe-area button rectangles at 360/390/700 px, verify every action remains reachable, and activate them on an authorized touch test. Check label legibility and accidental adjacent hits. This report establishes the arithmetic, not a measured rendered accessibility pass.

## Non-findings, boundaries and follow-up

- **Centered touch pads are already corrected in both inspected sources.** P:518-522 and disk:490-494 reposition pads using track.single. Prior MOD-12 should not be repeated as a current unchanged defect. Decorative jitter still moves receptors independently of pads; whether targets should follow that motion is a product decision, not established here as another defect.
- **No note-row drift:** all 113 arrays matched current exports including side, lane, length and retained type label. That does not establish native timing, per-type graphics or hold scoring fidelity. Prior MOD-09 already covers missing custom approach transforms; it is not recounted here.
- **No demonstrated generic performance defect:** the global maxHold scan does revisit expired rows, but the measured maximum source-time lookback window among current tracks contains only 78 rows (Lágrimas, maxHold 9,327 ms). That is a data count, not CPU cost. StageLook grades scenery once at mount and caches emitter step/color and lighting blend. No profiler, frame-time, memory, GPU or draw-call measurement was made. Do not invent an FPS regression from map part counts.
- **Downscroll and playback rate are not rehearsal parity evidence.** Both inspected players have fixed upscroll formulas and no Rate/Downscroll command in command(); base music plays on its own AudioPlayer clock. Prior MOD-14 already documents this limitation. Native user rate/downscroll results must be tested in the native player separately. Morado's saved cue does contain rate=.9 and fire loop=true, so current saved metadata must not be confused with the native manifest defects in prior MEDIA-01/02. Whether repeated VideoFrame drift correction produces acceptable .9 playback was not observed.
- **Viewport/world appearance remains unmeasured.** The authoritative saved player applies StageLook and room attributes, while the live loader uses a different workspace presentation. Prior STAGE-03/04/05/06 cover those differences. No fresh fog, void, camera occlusion or source-mood claim is added. The accepted 3D redesign remains the target.
- **No raw-video decoder success claim:** this saved player still uses raw VideoFrames for 29 cues, except its dedicated Game Guardians pilot path. Current native manifests use converted cutscenes. File existence and old loading errors cannot establish this Edit-only snapshot's playback outcome. Test readiness and actual moving pixels later without replacing the finished maps.
- **Concurrent-work limit:** loader/converter/builder files were being edited by other agents. Hashes identify snapshots actually read. Current manifest comparisons are per-file observations, not an atomic repository build receipt. Parent guard changes were read and credited; no build/test suite was run and no code change from another agent was reverted.

Proposed order: retain the parent's write guards; reconcile authoritative player source and data contracts; remove obsolete rehearsal event data through a reviewed refresh; verify audible song-time clips; then exercise hold/pause, late heads and pilot seek. Run native-player comparisons separately from rehearsal checks so a rehearsal pass cannot be reported as native gameplay proof.

Documentation verification: PASS for source-backed counts and explicit uncertainty (R-17/R-36/R-38); PASS for plain technical wording (R-02/R-15/R-16); R-35 scope is static inspection only, with no claim of a rendered or clicked-through UI pass. Interface/assets/code/build/git were not changed by this worker. Applicable interaction defects are reported for later implementation; the existing interface is not certified as passing the UI delivery gate.
